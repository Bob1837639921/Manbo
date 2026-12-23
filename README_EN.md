<div align="center">
  <img src="community/assets/icon.svg" width="80" alt="Manbo">
  <h1>Manbo Community</h1>
  <p>Translate a selection without leaving the line you’re reading.</p>
  <p><a href="README.md">简体中文</a> · <a href="community/">Source</a> · <a href="CONTRIBUTING.md">Contribute</a> · <a href="https://manbo.novasolo.cloud/">Free Standard edition</a></p>
</div>

![Manbo Community running cat and expandable bilingual view](docs/images/capsule.gif)

**Community** is the GPL-3.0-only Windows app in this repository. Its interface is in Simplified Chinese. It supports Google translation into 15 languages, local screenshot OCR, a compact floating window and configurable shortcuts.

**Standard** is a separate, free, closed-source Windows app with multiple engines, optional AI translation, in-place screenshot translation, speech and a desktop pet. The [Release installers and portable builds](https://github.com/Bob1837639921/Manbo/releases/latest) are Standard. Clone main for the latest Community source. Release source archives are historical snapshots and do not build Standard.

## Try it

| Action | Shortcut |
| --- | --- |
| Translate selected text | Copy the same selection twice with Ctrl+C |
| Open the editor | Alt+Q, then Ctrl+Enter to translate |
| Extract text locally | Alt+X, then drag a rectangle on the current display |
| Compare with the original | Click 原文 |
| Hide the window | Esc |
| Edit shortcuts or disable double-copy | 设置 in the capsule or tray menu |

![Light and dark settings](docs/images/settings.png)

## Run on Windows 10 or 11 x64

Install Git and 64-bit Python 3.10. Run in PowerShell.

```powershell
git clone https://github.com/Bob1837639921/Manbo.git
cd Manbo\community
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Test and build

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe main.py --self-test
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.18.0
.\.venv\Scripts\python.exe build.py
```

Keep the entire `dist\ManboCommunity` folder. Launch `ManboCommunity.exe`.

## Privacy

Double-copy is on by default. Copying identical text twice in quick succession in one external app sends it to Google for translation. Disable it before handling sensitive text. The unofficial Google endpoint may be unavailable or rate limited. Screenshots and OCR stay local. Only text is sent if you choose to translate it. Preferences are stored separately and the app does not save translation history.

See [license notes](docs/licenses.md) and [contribution guidelines](CONTRIBUTING.md).
