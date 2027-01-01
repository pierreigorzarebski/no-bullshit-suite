# NBS Nerdz Messenger

A two-panel messenger for direct conversations on a private network. The pinned **Send to Myself** thread works offline.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-nerdz.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.0/nbs-nerdz.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.0)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="preview-dark.png">
  <img alt="Nerdz Messenger on Windows with example conversations" src="preview.png">
</picture>

* Select **Pair** or press **Ctrl+N** on both PCs. Set your names. One person chooses a private IPv4 interface and creates a two-minute invite. The other enters the displayed address and port in **Connect**.
* Compare **all four groups** of the pairing code in person or over an independent channel you trust. Cancel on either side if they differ. Both people must approve before names or messages travel. Pair again to reconnect. The same device identity reopens its previous thread.
* **Enter** sends and **Shift+Enter** adds a line. Two ticks mean the other app confirmed saving the message. An unconfirmed message can have reached the peer if the connection broke before the receipt arrived. There is no automatic resend or offline delivery.
* Use **Ctrl+F** to search the current conversation. Right-click a message to copy, star or delete its local copy. Filter by star, or load older messages in batches of 100. Drafts are saved when switching chats or closing the panel.
* **More → Disconnect** ends the current session. **Forget conversation** removes its local history and draft. Neither action removes messages on the other PC.

## Calls

With both peers on this version, use **Call** in a connected thread. The other person can decline or answer. Both microphones start off. Select **Enable mic** to transmit from the default input. **Mute sound** controls playback independently.

**Camera** uses a local FFmpeg build with DirectShow. Choose a device and press **Start camera**. **Share** sends a window or selected area in place of camera video. The sharing strip offers pause and stop. **End call** returns to the conversation. Audio and images use the existing paired connection. NBS does not save call media, but the other person can record it. Headphones help prevent feedback.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="call-dark.png">
  <img alt="A call with a shared board, using fictional contacts" src="call.png">
</picture>

## Privacy and limits

Nerdz uses direct TLS 1.3 with a per-installation certificate. Trust depends on the code comparison. Display names are chosen by users and can change. No directory, relay or automatic discovery is involved. Keep your local profile private. The SQLite inbox and private key under `%LOCALAPPDATA%\NBS\data\Nerdz` are **unencrypted on disk**. Removing the identity changes how other devices recognize this installation.

The preview shows fictional conversations. New profiles start with just the local thread.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-nerdz` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python -m pip install --only-binary=":all:" -r requirements.txt
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
