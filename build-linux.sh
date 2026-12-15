#!/bin/bash
set -eu
base=$(mktemp -d)
root="$base/package"
mkdir -p "$base/app" "$root"/{DEBIAN,usr/bin,usr/share/{applications,icons/hicolor/256x256/apps,doc/daypin}} dist
cp daypin.py storage.py review.py art.py LICENSE "$base/app/"
cat > "$base/app/__main__.py" <<'PY'
import shutil, subprocess, sys
try:
    from daypin import main
except ModuleNotFoundError as e:
    if not str(e.name).startswith("PyQt5"):
        raise
    message = "山间待办需要 PyQt5。Ubuntu / Debian 可安装随附的 .deb 包，或运行 sudo apt install python3-pyqt5"
    if shutil.which("zenity"):
        subprocess.run(["zenity","--error","--text="+message])
    sys.exit(message)
sys.exit(main())
PY
python3 -m zipapp "$base/app" -p '/usr/bin/python3' -c -o dist/Daypin-Linux
chmod 755 dist/Daypin-Linux
install -m755 dist/Daypin-Linux "$root/usr/bin/daypin"
install -m644 daypin.desktop "$root/usr/share/applications/"
install -m644 daypin.png "$root/usr/share/icons/hicolor/256x256/apps/"
install -m644 README.md "$root/usr/share/doc/daypin/"
install -m644 LICENSE "$root/usr/share/doc/daypin/copyright"
cat > "$root/DEBIAN/control" <<'EOF'
Package: daypin
Version: 1.1.0
Architecture: all
Maintainer: Daypin <daypin@localhost>
Section: utils
Priority: optional
Depends: python3 (>= 3.8), python3-pyqt5 (>= 5.12)
Recommends: fonts-noto-cjk
Description: Desktop to-do widget with a Chinese interface
 A floating local checklist with reminders, pinned tasks and dark mode.
EOF
find "$root" -type d -exec chmod 755 {} +
dpkg-deb --root-owner-group --build "$root" dist/Daypin-Linux.deb
