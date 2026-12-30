# Receta del .exe:  .venv\Scripts\pyinstaller --noconfirm WallChanger.spec
import re
from pathlib import Path
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct,
    VSVersionInfo,
)

version = re.search(r'__version__ = "(.+)"', Path("Mainpy.py").read_text("utf-8"))[1]
numbers = (*map(int, version.split(".")), 0)
info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
    kids=[
        StringFileInfo([StringTable("0C0A04B0", [
            StringStruct("ProductName", "WallChanger"),
            StringStruct("FileDescription", "WallChanger"),
            StringStruct("FileVersion", version),
            StringStruct("ProductVersion", version),
            StringStruct("OriginalFilename", "WallChanger.exe"),
            StringStruct("LegalCopyright", "Licencia MIT"),
        ])]),
        VarFileInfo([VarStruct("Translation", [0x0C0A, 1200])]),
    ],
)

analysis = Analysis(
    ["Mainpy.py"],
    datas=[("assets/icon.png", "assets"), ("assets/check.png", "assets"),
           ("LICENSE", "."), ("licenses", "licenses")],
    excludes=["PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "tkinter",
              "ssl", "_ssl", "unittest"],
)
# Partes de Qt que la app no usa: traducciones, dibujo 3D por software y red.
UNUSED = ("translations", "opengl32sw", "qt6network", "qt6qml", "qt6quick", "qt6pdf",
          "qt6svg", "qt6virtualkeyboard", "networkinformation", "tls",
          "platforminputcontexts", "libcrypto", "libssl")
def needed(item):
    return not any(part in item[0].lower() for part in UNUSED)

EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    list(filter(needed, analysis.binaries)),
    list(filter(needed, analysis.datas)),
    name="WallChanger",
    icon="assets/icon.ico",
    version=info,
    console=False,
    upx=False,
)
