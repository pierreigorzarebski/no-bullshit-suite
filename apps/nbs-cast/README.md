# NBS Cast

Mirror a window, region or primary display to one other PC on a private IPv4 network. The viewer can watch in the suite or full screen.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.0/nbs-cast.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.8.0/nbs-cast.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.8.0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="preview-dark.png">
  <img alt="Cast presenting a test window with the Nerdz sample" src="preview.png">
</picture>

The preview shows a loopback session with a test window displaying the Nerdz sample. The messages are fictional.

## Present

1. Open **Share screen** and choose **Select window or area**. Click inside a window or drag a rectangle. Esc cancels the selection. **Use primary display** selects the main monitor.
2. Check the still preview. Pick a quality setting and the local network interface reachable from the second PC. `127.0.0.1` is for testing on one PC.
3. Choose **Create invitation**. Give the other person the display address and port. One viewer can join within two minutes.
4. Compare all four code groups in person or over an independent channel you trust. Cancel on either device if they differ. Both people must approve. Only the presenter has **Start sharing**. Until then the preview stays local.
5. The floating bar keeps **Pause**, **Resume** and **Stop** within reach. Drag its label to move it. **Ctrl+Shift+F12** also stops the cast. Returning to the library leaves the session active. Click **Sharing screen** in the header to get back to it.

## Watch

Open **View screen**, enter the presenter’s address and port, and choose **Connect**. Compare and approve the code, then wait for the presenter. Use **F11** or double-click the picture for full screen. **Esc** returns to the panel. **Disconnect** ends the session. A new connection requires a new invitation.

| Setting | Maximum picture in landscape | Target frame rate |
| --- | --- | --- |
| Balanced | 1280 × 720 | 12 fps |
| Sharp text | 1920 × 1080 | 8 fps |
| Low bandwidth | 854 × 480 | 6 fps |

Portrait pictures use the same bounds rotated. Small sources keep their native resolution. Cast preserves proportions and sends a repeat marker for unchanged pictures. The rate in the header measures Cast data before TLS overhead. Actual frame rate depends on capture speed and the network.

## Scope and privacy

- **Window** asks the selected app to render its own window. It stops if the window closes, hides, minimizes or changes size. Some apps render blank or incomplete content. Inspect the preview. Cast never automatically switches a window to desktop capture.
- **Region and display** show visible pixels including the pointer, overlapping windows, notifications and potentially the sharing bar. The suite minimizes when sharing starts. Regions stay at fixed coordinates. Review the content before resuming.
- The connection uses the suite’s direct TLS 1.3 pairing. It has no relay, discovery service or auto-reconnect. Keep the unencrypted device key in `%LOCALAPPDATA%\NBS\data\Cast` private.
- Only images are shared. There is no sound, remote keyboard or mouse control, browser receiver or TV protocol. Cast does not record sessions. A viewer can independently capture what they see. Share only material you have permission to show.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-cast` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
