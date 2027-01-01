# NBS Monitor

A rolling view of CPU, memory, disk throughput and running processes.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-monitor.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-monitor.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Monitor on Windows](preview.png)

Filter by name or PID. Sort by memory, CPU, PID or name. Select a process to see peaks across the last 60 samples. Pause to read a changing list.

CPU usage is normalized across logical processors. Memory per process is the resident working set, which may include shared pages. Disk I/O combines reads and writes. CPU and throughput need two samples. History lives in memory and closes with the tool.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-monitor` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
