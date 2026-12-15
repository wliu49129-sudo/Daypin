#!/bin/bash
set -eu
: "${B:?B must point to the build directory containing py.zip and win/*.whl}"
out="$B/Daypin"
mkdir -p "$out/runtime"
cp daypin.py storage.py review.py art.py language.py wechat.py clouds.py "$out/runtime/"
mkdir -p "$out/runtime/segno"
cp segno/*.py segno/LICENSE "$out/runtime/segno/"
python3 - "$B" <<'PY'
from pathlib import Path
from zipfile import ZipFile
import sys
b=Path(sys.argv[1])
dest=b/'Daypin'/'runtime'
with ZipFile(b/'py.zip') as z:
    z.extractall(dest)
for f in (b/'win').glob('*.whl'):
    with ZipFile(f) as z:
        for n in z.namelist():
            if (n in ['PyQt5/__init__.py','PyQt5/QtCore.pyd','PyQt5/QtGui.pyd','PyQt5/QtWidgets.pyd']
                or n.startswith('PyQt5/sip.') or '.dist-info/' in n
                or n.startswith('PyQt5/Qt5/plugins/platforms/qwindows')
                or n.startswith('PyQt5/Qt5/plugins/platforms/qoffscreen')
                or (n.startswith('PyQt5/Qt5/bin/') and ('140' in n or n.endswith(('Qt5Core.dll','Qt5Widgets.dll','Qt5Gui.dll'))))):
                z.extract(n,dest)
(dest/'qt.conf').write_text('[Paths]\nPrefix=PyQt5/Qt5\nPlugins=plugins\n')
PY
gcc -S -mabi=ms -mno-red-zone -fshort-wchar -ffreestanding -fno-ident -fno-asynchronous-unwind-tables -fcf-protection=none -fno-stack-protector -O2 launcher.c -o "$B/launcher.s"
sed -E 's/@PLT//g;s/\.comm[[:space:]]+([^,]+),([0-9]+),.*/.bss\n.balign 32\n\1: .space \2/;/^[[:space:]]*\.(type|size|local|section[[:space:]]+.note)/d;s/\.section[[:space:]]+\.rodata.*/.section .rdata,"dr"/' "$B/launcher.s" > "$B/win.s"
x86_64-w64-mingw32-as "$B/win.s" -o "$B/launcher.o"
echo '1 ICON "daypin.ico"' > "$B/icon.rc"
x86_64-w64-mingw32-windres --preprocessor=cpp -I. -O coff -i "$B/icon.rc" -o "$B/icon.o"
x86_64-w64-mingw32-ld -s --subsystem windows -e start "$B/launcher.o" "$B/icon.o" -L"$B/tools/usr/x86_64-w64-mingw32/lib" -lkernel32 -luser32 -o "$out/Daypin.exe"
cp launcher.c daypin.ico build-win.sh LICENSE "$out/"
if test -f README.md; then cp README.md "$out/README.txt"; fi
(cd "$B" && zip -qFSr "$OLDPWD/dist/Daypin-Windows-x64.zip" Daypin -x '*__pycache__*')
