# ContentPilot for Windows 10/11

This is a Windows desktop version of ContentPilot. It uses Python + PySide6 and creates a Windows installer (`ContentPilot-Setup-Windows11.exe`) with PyInstaller and Inno Setup.

## Features
- ZIP Manager with Add ZIP and Saved ZIPs.
- Extracts archives into `%LOCALAPPDATA%\\ContentPilot\\SavedZIPs`.
- Attempts to delete the source ZIP only after successful extraction; Windows may deny deletion if the file is locked or access is unavailable.
- Lists supported videos in each saved archive.
- Copies per-video title, description and hashtags when matching metadata files are found.
- Copies video files to `Downloads\\ContentPilot\\Videos`.
- Opens YouTube Studio and Gemini.
- Imports and tracks skill ZIPs locally.

## Build the installer in GitHub Actions
1. Create a GitHub repository and upload the contents of this folder (including the hidden `.github` directory).
2. Open Actions.
3. Choose **Build ContentPilot Windows Installer**.
4. Click **Run workflow** and wait for a green success check.
5. Download the artifact **ContentPilot-Windows11-Installer**.
6. Inside the artifact, run `ContentPilot-Setup-Windows11.exe`.

## Build locally (optional)
Install Python 3.11, then run:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
pyinstaller --noconfirm --clean --windowed --name ContentPilot app/main.py
choco install innosetup --yes
iscc installer.iss
```

The installer is not compiled in this source ZIP. The Windows runner compiles it.
