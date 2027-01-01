"""Per-process CPU expressed as a fraction of the whole computer."""

import time

import psutil

from metrics import rate


def measure():
    now = time.monotonic()
    cpu = psutil.cpu_times()
    memory = psutil.virtual_memory()
    disks = psutil.disk_io_counters()
    entries = {}
    for proc in psutil.process_iter(
        ["pid", "name", "create_time", "cpu_times", "memory_info"]
    ):
        data = proc.info
        times = data["cpu_times"]
        use = data["memory_info"]
        if not times or not use or not data["pid"]:
            continue
        key = f"{data['pid']}-{data['create_time']}"
        entries[key] = (
            data["name"] or "System",
            data["pid"],
            times.user + times.system,
            use.rss,
        )
    return (
        now,
        cpu.user + cpu.system,
        cpu.idle,
        memory.percent,
        disks.read_bytes + disks.write_bytes if disks else 0,
        entries,
    )


def compare(current, previous, cores):
    now, work, idle, memory, io, entries = current
    then, last, rest, _, old_io, before = previous or current
    busy = max(0, work - last)
    total = busy + max(0, idle - rest)
    cpu = 100 * busy / total if total else 0
    rows = {}
    for key, (name, pid, ticks, rss) in entries.items():
        first = before[key][2] if key in before else ticks
        percent = min(100, 100 * rate(ticks, first, now - then) / max(1, cores))
        rows[key] = (name, pid, percent, rss)
    return cpu, memory, rate(io, old_io, now - then), rows
