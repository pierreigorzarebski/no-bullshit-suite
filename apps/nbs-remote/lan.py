"""Use a selected local IPv4 interface. No broadcasts, relays or port mapping."""

import ipaddress
import socket

NETWORKS = tuple(
    ipaddress.IPv4Network(cidr)
    for cidr in (
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
        "169.254.0.0/16",
        "127.0.0.0/8",
    )
)


def local_ip(value):
    address = ipaddress.IPv4Address(value)
    if not any(address in net for net in NETWORKS):
        raise ValueError("Choose a private LAN IPv4 address.")
    return str(address)


def interfaces():
    found = set()
    try:
        for record in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            try:
                found.add(local_ip(record[4][0]))
            except ValueError:
                continue
    except OSError:
        pass
    return sorted(found - {"127.0.0.1"}) + ["127.0.0.1"]


def endpoint(value):
    host, _, number = value.strip().partition(":")
    if (
        not number.isascii()
        or not number.isdecimal()
        or not 1024 <= int(number) <= 65535
    ):
        raise ValueError(
            "Enter the other PC’s address and port, e.g. 192.168.1.8:54102."
        )
    return local_ip(host), int(number)
