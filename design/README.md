# NBS desktop design

![NBS desktop design in light mode](light.png)

[Dark version](dark.png) · [Palette values](tokens.json) · [Wordmark](wordmark.svg) · [Icon sources](icons)

Open `index.html` in a local browser to compare the two themes. Everything in the reference works offline. The Learn window is a capture of the application. The icon grid shows the suite and its 44 tools. See the [library](suite.png) and its [dark mode](suite-dark.png). See Setup in [light](setup.png) and [dark](setup-dark.png) mode.

## Colour has a job

Use graphite for the header, signal yellow for the wordmark and one main action. Keep secondary actions neutral. Never put white type on signal yellow. Use ordinary text for values that change often, such as a file count or time remaining.

| Role | Light | Dark | Use |
| --- | --- | --- | --- |
| Graphite | `#17191B` | `#17191B` | Header, type on yellow |
| Signal | `#FFDA32` | `#FFDA32` | Wordmark, primary action |
| Canvas | `#F5F5F1` | `#1D2023` | Window |
| Surface | `#FFFFFF` | `#25292D` | Content and inputs |
| Body text | `#17191B` | `#F6F6F2` | Most text |
| Secondary text | `#565D63` | `#B6BDC3` | Dates, paths, units |
| Focus | `#195FBA` | `#90C4FF` | Keyboard location |
| Success | `#176144` | `#86DBAE` | Completed operation |
| Error | `#AA2C23` | `#FFA097` | Explain a failure and how to recover |

Pair colour with words or a distinct shape. The contrast tests require at least 4.5:1 for the tested text and surface pairs. They don't certify the accessibility of a whole window.

## Anatomy

- Keep the system's window controls. Place the wordmark, app name and appearance toggle in one horizontal header.
- Start at the task. Give the primary action a verb and an object, such as **Start review**. Don't open with a dashboard of zeroes.
- Use Segoe UI at 10 pt for body text, 14 pt for titles and 18 pt for major headings. Reserve Cascadia Mono or Consolas for hashes, version strings and aligned technical values.
- Use a 4 px rhythm, 8 px between related actions, 16–24 px between groups, 24 px window margins and roughly 40 px table rows at 100% scale.
- Keep the focus indicator visible. Keyboard users should reach the primary action, dismiss a dialog and return to their previous location.
- Use direct language. Tell the user what changed, where it went and what to do if it failed. Confirm destructive actions by naming what will be removed.
- Keep the logo intact. Each app icon has the same clipped upper-right corner, graphite pictogram and yellow field. Check the silhouette at 16, 24 and 48 px.

## Implement a fork

`tokens.json` and the SVGs are the design sources. [The asset compiler](../tools/assets.py) converts them into ICO and a small Python module. Build tools stay out of the application. [desktop.py](../desktop.py) is copied into each app folder alongside the compiled artwork. A change to this repository cannot silently change an installed application.

On first launch the theme follows the Windows app preference. A manual selection is saved in `%LOCALAPPDATA%\NBS\appearance.txt` and read by other NBS windows when they start. Set `NBS_THEME` to `light` or `dark` to preview either startup appearance.
## Messenger panels

Use the conversation rail for contacts, drafts and unread counts. Keep the active chat header, transcript and composer in the right panel. Outgoing text uses yellow with graphite lettering in both themes. Incoming messages and local notes sit on neutral surfaces. Pairing temporarily occupies the chat panel. Presence has a text label in addition to the coloured dot. [Light preview](../apps/nbs-nerdz/preview.png) · [Dark preview](../apps/nbs-nerdz/preview-dark.png)

## Cast

The preview remains on graphite in both themes so letterboxing stays consistent. The header tells the presenter whether the picture is private, live or paused. Keep the floating bar visible during sharing, even when NBS is minimized. [Light preview](../apps/nbs-cast/preview.png) · [Dark preview](../apps/nbs-cast/preview-dark.png)
