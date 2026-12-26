import os, sys, re, json, shutil, zipfile, subprocess, webbrowser
from pathlib import Path
from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QListWidget, QListWidgetItem, QMessageBox,
    QTabWidget, QFrame, QScrollArea, QGridLayout, QLineEdit, QSplitter
)

APP_NAME = "ContentPilot"
DATA_DIR = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "ContentPilot"
LIBRARY = DATA_DIR / "SavedZIPs"
DOWNLOADS = Path.home() / "Downloads" / "ContentPilot" / "Videos"
SKILLS = DATA_DIR / "Skills"
for folder in (LIBRARY, DOWNLOADS, SKILLS):
    folder.mkdir(parents=True, exist_ok=True)
BUNDLED_SKILL = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1])) / "assets" / "skill.v4.zip"
if BUNDLED_SKILL.exists() and not (SKILLS / "skill.v4.zip").exists():
    shutil.copy2(BUNDLED_SKILL, SKILLS / "skill.v4.zip")

VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
META_NAMES = {
    "title": {"title.txt", "title.md"},
    "description": {"description.txt", "description.md"},
    "hashtags": {"hashtags.txt", "hashtags.md", "tags.txt"}
}

def safe_extract(zip_path: Path, target: Path):
    target.mkdir(parents=True, exist_ok=False)
    total = 0
    count = 0
    try:
        with zipfile.ZipFile(zip_path) as z:
            for info in z.infolist():
                count += 1
                if count > 5000:
                    raise ValueError("Archive contains too many entries (limit 5,000).")
                name = info.filename.replace("\\", "/")
                if name.startswith("/") or re.match(r"^[A-Za-z]:", name) or ".." in Path(name).parts:
                    raise ValueError("Unsafe path found in ZIP. Import stopped.")
                dest = (target / name).resolve()
                if target.resolve() not in dest.parents and dest != target.resolve():
                    raise ValueError("Unsafe ZIP path.")
                if info.is_dir():
                    dest.mkdir(parents=True, exist_ok=True)
                    continue
                total += info.file_size
                if total > 2 * 1024 * 1024 * 1024:
                    raise ValueError("Expanded ZIP exceeds 2 GB limit.")
                dest.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as src, open(dest, "wb") as out:
                    shutil.copyfileobj(src, out, 1024 * 1024)
        if count == 0:
            raise ValueError("The ZIP is empty.")
    except Exception:
        shutil.rmtree(target, ignore_errors=True)
        raise

def video_files(folder):
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXTS)

def metadata_for(video: Path, root: Path):
    # Prefer metadata in the video's own folder, then matching sibling folder.
    candidates = [video.parent]
    stem = video.stem.lower()
    for p in root.rglob("*"):
        if p.is_dir() and (p.name.lower() == stem or p.name.lower() in {f"video_{stem}", f"video-{stem}"}):
            candidates.append(p)
    result = {}
    for key, names in META_NAMES.items():
        for folder in candidates:
            found = next((folder / n for n in names if (folder / n).is_file()), None)
            if found:
                try:
                    result[key] = found.read_text(encoding="utf-8-sig").strip()
                except Exception:
                    result[key] = ""
                break
    return result

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ContentPilot")
        self.resize(1120, 760)
        self.setMinimumSize(900, 620)
        self.setStyleSheet("""
            QWidget { background:#11101a; color:#eeeaf7; font-family:'Segoe UI'; font-size:10pt; }
            QTabWidget::pane { border:1px solid #343044; border-radius:12px; }
            QTabBar::tab { background:#211e30; padding:13px 22px; margin:4px; border-radius:8px; }
            QTabBar::tab:selected { background:#7049bd; }
            QPushButton { background:#7049bd; color:white; border:0; border-radius:9px; padding:11px 16px; font-weight:600; }
            QPushButton:hover { background:#8965d0; }
            QPushButton:disabled { background:#484454; color:#aaa; }
            QListWidget, QLineEdit { background:#1c1928; border:1px solid #393349; border-radius:8px; padding:8px; }
            QLabel#muted { color:#aaa2ba; }
            QFrame#card { background:#1c1928; border:1px solid #393349; border-radius:12px; }
        """)
        tabs = QTabWidget()
        tabs.addTab(self.dashboard(), "Home")
        tabs.addTab(self.zip_manager(), "ZIP Manager")
        tabs.addTab(self.skills_page(), "Skill File")
        self.setCentralWidget(tabs)
        self.tabs = tabs

    def dashboard(self):
        w = QWidget(); l = QVBoxLayout(w); l.setContentsMargins(30,30,30,30); l.setSpacing(18)
        title = QLabel("ContentPilot"); title.setStyleSheet("font-size:30pt;font-weight:800;color:#cbb5ff")
        l.addWidget(title)
        l.addWidget(QLabel("Your Shorts creation and content management desktop center."))
        row = QHBoxLayout()
        for label, sub, url in [
            ("Upload to YouTube", "Open YouTube Studio", "https://studio.youtube.com/"),
            ("Generate with Gemini", "Open Gemini", "https://gemini.google.com/")
        ]:
            card = QFrame(); card.setObjectName("card"); cl = QVBoxLayout(card)
            h = QLabel(label); h.setStyleSheet("font-size:16pt;font-weight:700")
            cl.addWidget(h); cl.addWidget(QLabel(sub))
            b = QPushButton("Open"); b.clicked.connect(lambda _, u=url: webbrowser.open(u)); cl.addWidget(b)
            row.addWidget(card)
        l.addLayout(row)
        l.addWidget(QLabel("Use ZIP Manager to import Gemini-generated ZIPs, browse saved videos, download videos and copy metadata."))
        l.addStretch()
        return w

    def zip_manager(self):
        w = QWidget(); root = QVBoxLayout(w); root.setContentsMargins(20,20,20,20)
        header = QHBoxLayout()
        heading = QLabel("ZIP Manager"); heading.setStyleSheet("font-size:23pt;font-weight:700")
        header.addWidget(heading); header.addStretch()
        add = QPushButton("＋ Add ZIP"); add.clicked.connect(self.add_zip); header.addWidget(add)
        root.addLayout(header)
        root.addWidget(QLabel("Saved extracted archives"))
        split = QSplitter()
        self.archive_list = QListWidget(); self.archive_list.itemClicked.connect(self.open_archive)
        split.addWidget(self.archive_list)
        right = QWidget(); self.video_layout = QVBoxLayout(right); self.video_layout.setAlignment(Qt.AlignTop)
        self.video_scroll = QScrollArea(); self.video_scroll.setWidgetResizable(True); self.video_scroll.setWidget(right)
        split.addWidget(self.video_scroll); split.setStretchFactor(1,3)
        root.addWidget(split)
        self.refresh_archives()
        return w

    def refresh_archives(self):
        if not hasattr(self, "archive_list"): return
        self.archive_list.clear()
        for folder in sorted(LIBRARY.iterdir(), reverse=True):
            if folder.is_dir():
                item = QListWidgetItem(folder.name); item.setData(Qt.UserRole, str(folder)); self.archive_list.addItem(item)

    def add_zip(self):
        file, _ = QFileDialog.getOpenFileName(self, "Select Gemini ZIP", str(Path.home()), "ZIP archives (*.zip)")
        if not file: return
        src = Path(file)
        folder_name = re.sub(r"[^A-Za-z0-9._-]+", "_", src.stem) + "_" + datetime.now().strftime("%Y%m%d_%H%M%S")
        target = LIBRARY / folder_name
        try:
            safe_extract(src, target)
        except Exception as e:
            QMessageBox.critical(self, "Import failed", str(e)); return
        # Attempt permanent deletion only after successful extraction; Windows may deny it if file is open/locked.
        try:
            src.unlink()
            msg = "ZIP extracted and original archive deleted."
        except Exception:
            msg = "ZIP extracted and saved. Windows did not permit deleting the original ZIP; delete it manually if desired."
        QMessageBox.information(self, "Import complete", msg)
        self.refresh_archives()

    def clear_video_cards(self):
        while self.video_layout.count():
            item = self.video_layout.takeAt(0)
            widget = item.widget()
            if widget: widget.deleteLater()

    def open_archive(self, item):
        folder = Path(item.data(Qt.UserRole))
        self.clear_video_cards()
        videos = video_files(folder)
        if not videos:
            self.video_layout.addWidget(QLabel("No supported video files found in this saved archive."))
            return
        for video in videos:
            meta = metadata_for(video, folder)
            card = QFrame(); card.setObjectName("card"); lay = QVBoxLayout(card)
            name = QLabel("🎬 " + video.name); name.setStyleSheet("font-size:14pt;font-weight:700")
            lay.addWidget(name)
            lay.addWidget(QLabel(f"{video.relative_to(folder)}  •  {video.stat().st_size/1024/1024:.1f} MB"))
            down = QPushButton("Download video to Downloads/ContentPilot/Videos")
            down.clicked.connect(lambda _, p=video: self.download_video(p)); lay.addWidget(down)
            for key, label in [("title","Title"),("description","Description"),("hashtags","Hashtags")]:
                line = QHBoxLayout(); text = QLabel(label + (": " + (meta.get(key) or "Not found")[:110])); text.setWordWrap(True); line.addWidget(text,1)
                copy = QPushButton("Copy " + label); copy.setEnabled(bool(meta.get(key)))
                copy.clicked.connect(lambda _, value=meta.get(key,""), lab=label: self.copy_text(value,lab))
                line.addWidget(copy); lay.addLayout(line)
            self.video_layout.addWidget(card)
        self.video_layout.addStretch()

    def download_video(self, source):
        try:
            DOWNLOADS.mkdir(parents=True, exist_ok=True)
            dest = DOWNLOADS / source.name
            if dest.exists():
                dest = DOWNLOADS / f"{source.stem}_{datetime.now().strftime('%H%M%S')}{source.suffix}"
            shutil.copy2(source, dest)
            QMessageBox.information(self, "Video saved", f"Saved to:\\n{dest}")
        except Exception as e:
            QMessageBox.critical(self, "Download failed", str(e))

    def copy_text(self, value, label):
        QApplication.clipboard().setText(value)
        self.statusBar().showMessage(label + " copied", 3000)

    def skills_page(self):
        w = QWidget(); l = QVBoxLayout(w); l.setContentsMargins(24,24,24,24)
        h = QLabel("Skill File Manager"); h.setStyleSheet("font-size:23pt;font-weight:700"); l.addWidget(h)
        l.addWidget(QLabel("Bundled skills and locally saved skill files."))
        self.skill_list = QListWidget(); l.addWidget(self.skill_list)
        self.refresh_skills()
        btns = QHBoxLayout()
        add = QPushButton("Import skill ZIP"); add.clicked.connect(self.import_skill); btns.addWidget(add)
        open_dir = QPushButton("Open Skills Folder"); open_dir.clicked.connect(lambda: os.startfile(str(SKILLS))); btns.addWidget(open_dir)
        l.addLayout(btns)
        return w

    def refresh_skills(self):
        self.skill_list.clear()
        for p in sorted(SKILLS.glob("*.zip")):
            item = QListWidgetItem(f"{p.name}  •  Downloaded on device")
            self.skill_list.addItem(item)

    def import_skill(self):
        file, _ = QFileDialog.getOpenFileName(self, "Import skill ZIP", str(Path.home()), "ZIP archives (*.zip)")
        if not file: return
        src = Path(file); dest = SKILLS / src.name
        if dest.exists():
            QMessageBox.information(self, "Already exists", "This skill ZIP is already saved on this device.")
            return
        shutil.copy2(src, dest); self.refresh_skills()
        QMessageBox.information(self, "Skill saved", f"Saved to {dest}")

def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    win = MainWindow(); win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
