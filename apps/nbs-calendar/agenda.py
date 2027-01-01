"""Independent, one-off events and tasks. No credentials in local storage."""

import base64
import http.client
import re
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit
from uuid import uuid4
from xml.etree import ElementTree

LIMIT = 6 * 1024 * 1024


def make(title, when, kind, lead=10, uid=None):
    if not title.strip() or len(title) > 256 or not title.isprintable():
        raise ValueError("Enter a title of 1–256 characters on one line.")
    return {
        "uid": uid or uuid4().hex + "@nbs",
        "title": title.strip(),
        "when": when.isoformat(timespec="minutes"),
        "kind": kind,
        "lead": lead,
        "done": False,
        "alerted": False,
    }


def due(item, now):
    if item["done"] or item["alerted"] or item["lead"] is None:
        return False
    start = datetime.fromisoformat(item["when"])
    return start - timedelta(minutes=item["lead"]) <= now < start + timedelta(days=1)


def fold(line):
    parts = [""]
    for char in line:
        if len((parts[-1] + char).encode()) > 75:
            parts.append(" ")
        parts[-1] += char
    return "\r\n".join(parts)


def encode(items):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//NBS//Calendar//EN"]
    for item in items:
        task = item["kind"] == "Task"
        tag = "VTODO" if task else "VEVENT"
        when = datetime.fromisoformat(item["when"])
        title = re.sub(r"([\\,;])", r"\\\1", item["title"])
        lines.extend(
            [
                "BEGIN:" + tag,
                "UID:" + item["uid"],
                datetime.now(UTC).strftime("DTSTAMP:%Y%m%dT%H%M%SZ"),
                "SUMMARY:" + title,
                when.strftime(("DUE" if task else "DTSTART") + ":%Y%m%dT%H%M%S"),
            ]
        )
        if task and item["done"]:
            lines.append("STATUS:COMPLETED")
        if item["lead"] is not None:
            relation = ";RELATED=END" if task else ""
            lines.extend(
                [
                    "BEGIN:VALARM",
                    "ACTION:DISPLAY",
                    "DESCRIPTION:" + title,
                    f"TRIGGER{relation}:-PT{item['lead']}M",
                    "END:VALARM",
                ]
            )
        lines.append("END:" + tag)
    return "\r\n".join(map(fold, [*lines, "END:VCALENDAR", ""])).encode()


def decode(text):
    """Skip unsupported recurrence and named time zones rather than shifting times."""
    items = []
    skipped = 0
    text = re.sub(r"\r?\n[ \t]", "", text).replace("\r", "")
    for group, body in re.findall(r"(?ms)^BEGIN:(VEVENT|VTODO)\n(.*?)^END:\1$", text):
        fields = {}
        for line in body.split("\n"):
            key, _, value = line.partition(":")
            if key.startswith(("DTSTART;", "DUE;")) and "TZID=" in key:
                fields["UNSUPPORTED"] = True
            fields.setdefault(key.partition(";")[0], value)
        try:
            if (
                fields.keys() & {"UNSUPPORTED", "RRULE", "RECURRENCE-ID", "RDATE"}
                or fields.get("STATUS") == "CANCELLED"
            ):
                raise ValueError
            value = fields.get("DUE") or fields["DTSTART"]
            when = datetime.fromisoformat(value)
            if when.tzinfo:
                when = when.astimezone().replace(tzinfo=None)
            uid = fields["UID"]
            if not uid or not uid.isprintable() or len(uid) > 256:
                raise ValueError
            title = re.sub(r"\\([\\,;])", r"\1", fields["SUMMARY"])
            match = re.fullmatch(r"-PT([0-9]{1,4})M", fields.get("TRIGGER", ""))
            lead = int(match[1]) if match else None
            item = make(title, when, "Task" if group == "VTODO" else "Event", lead, uid)
            item["done"] = fields.get("STATUS") == "COMPLETED"
            items.append(item)
        except (KeyError, ValueError, OverflowError):
            skipped += 1
    return items, skipped


def dav(address, user, password, item=None):
    url = urlsplit(address)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username
        or url.query
        or url.fragment
    ):
        raise ValueError(
            "Use the full HTTPS calendar collection URL, without credentials or query."
        )
    headers = {
        "Authorization": "Basic "
        + base64.b64encode(f"{user}:{password}".encode()).decode()
    }
    path = url.path.rstrip("/") + "/"
    if item:
        method = "PUT"
        path += uuid4().hex + ".ics"
        data = encode([item])
        headers.update(
            {"If-None-Match": "*", "Content-Type": "text/calendar; charset=utf-8"}
        )
    else:
        method = "REPORT"
        headers.update({"Depth": "1", "Content-Type": "application/xml; charset=utf-8"})
        data = b"""<c:calendar-query xmlns:c="urn:ietf:params:xml:ns:caldav" xmlns:d="DAV:">
            <d:prop><c:calendar-data/></d:prop>
            <c:filter><c:comp-filter name="VCALENDAR"/></c:filter></c:calendar-query>"""
    client = http.client.HTTPSConnection(url.hostname, url.port, timeout=25)
    try:
        client.request(method, path, body=data, headers=headers)
        resp = client.getresponse()
        if resp.status not in ((200, 201, 204) if item else (207,)):
            raise ValueError(
                f"Calendar server returned HTTP {resp.status}. Check the collection URL and account."
            )
        if item:
            return None
        raw = resp.read(LIMIT + 1)
        if len(raw) > LIMIT or b"<!DOCTYPE" in raw.upper():
            raise ValueError("Unsupported calendar response or larger than 6 MiB.")
        tree = ElementTree.fromstring(raw)
        return decode(
            "\n".join(
                e.text or ""
                for e in tree.iter("{urn:ietf:params:xml:ns:caldav}calendar-data")
            )
        )
    finally:
        client.close()
