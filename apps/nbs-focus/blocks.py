"""Each block is anchored to the date it started, including overnight blocks."""

from datetime import datetime, time, timedelta


def rule(start, duration, days):
    clock = time.fromisoformat(start)
    length = int(duration)
    if not 1 <= length <= 720 or not days or clock.tzinfo:
        raise ValueError("Choose weekdays and a duration between 1 and 720 minutes.")
    return {"start": clock.strftime("%H:%M"), "minutes": length, "days": list(days)}


def active(block, now):
    if block:
        for day in (now.date(), now.date() - timedelta(days=1)):
            start = datetime.combine(day, time.fromisoformat(block["start"]))
            stop = start + timedelta(minutes=block["minutes"])
            if day.weekday() in block["days"] and start <= now < stop:
                return start, stop
    return None
