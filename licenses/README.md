# Licencias de terceros

El código de WallChanger tiene licencia MIT. El `.exe` incluye además:

| Componente | Licencia | Código fuente |
|---|---|---|
| Qt 6 y PySide6 6.12.1 (Qt for Python) | [LGPL 3.0](LGPL-3.0.txt), que amplía la [GPL 3.0](GPL-3.0.txt) | https://code.qt.io |
| Python 3.11 | [PSF](Python.txt) | https://www.python.org |
| Cargador de PyInstaller 6.22.3 | GPL 2.0 con excepción para las apps creadas con él | https://github.com/pyinstaller/pyinstaller |

Qt y PySide6 se incluyen sin modificar. Puedes sustituirlos por otra versión compatible:
cámbiala en `requirements.txt` y crea el `.exe` como explica
[CONTRIBUTING.md](../CONTRIBUTING.md).
