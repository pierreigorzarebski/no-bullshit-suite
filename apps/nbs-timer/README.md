# NBS Timer

Run countdowns, time laps and plan focus sessions. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.0/nbs-timer.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.0/nbs-timer.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.8.0)

![NBS Timer on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-timer`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Uses the standard library. No account is required.

```powershell
python main.py
```

Or run the downloadable archive with `python nbs-timer.pyz`. You can inspect its files with `python -m zipfile -l nbs-timer.pyz`.

## Three clocks in one window

- **Countdown** accepts MM:SS or HH:MM:SS. Pick a preset or enter your own duration, then press Enter. Reset unlocks the fields.
- **Stopwatch** records laps with a split and the total elapsed time. Pauses don't count toward either.
- **Focus** alternates work and rest. The defaults are four 25-minute rounds separated by five-minute breaks. Start each next phase explicitly, so a late return doesn't eat into it.

Switch modes without stopping other clocks. With the window focused, Space toggles the active clock. The optional sound uses the system bell. Finishing also updates the title and status message. Keep the app open to receive alerts. Closing discards the clocks and laps.

`timing.py` uses monotonic timestamps. The UI redraw rate has no effect on elapsed time. The centiseconds on the stopwatch display are sampled, so some values are skipped.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
