"""WallChanger: elige tu fondo de pantalla desde un pop-up, con un atajo de teclado.

Cómo se reparte el archivo:
  1. Windows      -> fondo de pantalla y atajo global
  2. Imágenes     -> carpeta y miniaturas
  3. Configuración
  4. Cordillera   -> el pop-up: forma, movimiento y dibujo
  5. App          -> permiso inicial, ajustes y conexión de todo
"""

import ctypes
import json
import os
import sys
import threading
import winreg
from ctypes import wintypes
from pathlib import Path

if os.name != "nt":
    raise SystemExit("WallChanger solo funciona en Windows.")

try:
    from PySide6.QtCore import (
        QElapsedTimer, QEasingCurve, QEvent, QRectF, QSize, QStandardPaths, Qt, QThreadPool,
        QTimer, QVariantAnimation, Signal,
    )
    from PySide6.QtGui import (
        QBrush, QColor, QCursor, QFont, QFontMetricsF, QGuiApplication, QIcon, QImage,
        QImageReader, QPainter, QPixmap, QTransform,
    )
    from PySide6.QtWidgets import (
        QApplication, QButtonGroup, QCheckBox, QFileDialog, QGridLayout, QHBoxLayout,
        QLabel, QMenu, QMessageBox, QPushButton, QSlider, QSystemTrayIcon, QVBoxLayout,
        QWidget,
    )
except ImportError:
    raise SystemExit(
        "Falta PySide6. Abre WallChanger con el Python del proyecto:\n"
        r"  .venv\Scripts\python Mainpy.py"
    )

from textos import LANGUAGES, language, set_language, tr

APP_NAME = "WallChanger"
__version__ = "1.2.0"
CONFIG_PATH = Path.home() / ".wallchanger" / "config.json"
ASSETS = Path(__file__).resolve().parent / "assets"
ICON_PATH = ASSETS / "icon.png"
CHECK_PATH = ASSETS / "check.png"
EXTENSIONS = {".png", ".jpg", ".jpeg"}
SCAN_EVERY_MS = 1000


# --------------------------------------------------------------------------
# 1. Windows
# --------------------------------------------------------------------------

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

SPI_SETDESKWALLPAPER = 0x0014
SPI_GETDESKWALLPAPER = 0x0073
SPI_GETCLIENTAREAANIMATION = 0x1042
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02
WM_QUIT = 0x0012
WM_HOTKEY = 0x0312
HOTKEY_ID = 1
MOD_NOREPEAT = 0x4000
ERROR_ALREADY_EXISTS = 183

user32.SystemParametersInfoW.argtypes = (
    wintypes.UINT, wintypes.UINT, wintypes.LPVOID, wintypes.UINT
)
user32.SystemParametersInfoW.restype = wintypes.BOOL
user32.RegisterHotKey.argtypes = (
    wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT
)
user32.RegisterHotKey.restype = wintypes.BOOL
user32.UnregisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int)
user32.GetMessageW.argtypes = (
    ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT
)
user32.GetMessageW.restype = ctypes.c_int
user32.PeekMessageW.argtypes = (
    ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT,
    wintypes.UINT,
)
user32.PostThreadMessageW.argtypes = (
    wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
)
user32.SetForegroundWindow.argtypes = (wintypes.HWND,)
kernel32.GetCurrentThreadId.restype = wintypes.DWORD
kernel32.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
kernel32.CreateMutexW.restype = wintypes.HANDLE


def set_wallpaper(path):
    if not user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, ctypes.c_wchar_p(str(path)),
        SPIF_UPDATEINIFILE | SPIF_SENDCHANGE,
    ):
        raise ctypes.WinError(ctypes.get_last_error())


def get_wallpaper():
    buffer = ctypes.create_unicode_buffer(1024)
    user32.SystemParametersInfoW(SPI_GETDESKWALLPAPER, len(buffer), buffer, 0)
    return buffer.value


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
# Aquí anota Windows si apagaste la app en Administrador de tareas > Inicio.
APPROVED_KEY = (r"Software\Microsoft\Windows\CurrentVersion\Explorer"
                r"\StartupApproved\Run")


def startup_command():
    """Lo que ejecuta Windows al iniciar sesión: sin consola y en silencio."""
    if getattr(sys, "frozen", False):  # es el .exe, no el código fuente
        return f'"{sys.executable}" --inicio'
    python = Path(sys.executable).with_name("pythonw.exe")
    return f'"{python}" "{Path(__file__).resolve()}" --inicio'


def read_registry(key, name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
            return winreg.QueryValueEx(handle, name)[0]
    except FileNotFoundError:
        return None


def delete_registry(key, name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as handle:
            winreg.DeleteValue(handle, name)
    except FileNotFoundError:
        pass


def starts_with_windows():
    if read_registry(RUN_KEY, APP_NAME) != startup_command():
        return False
    approved = read_registry(APPROVED_KEY, APP_NAME)
    return not (approved and approved[0] & 1)  # impar = apagado por el usuario


def set_start_with_windows(enabled):
    if enabled:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as handle:
            winreg.SetValueEx(handle, APP_NAME, 0, winreg.REG_SZ, startup_command())
        delete_registry(APPROVED_KEY, APP_NAME)
    else:
        delete_registry(RUN_KEY, APP_NAME)


def animations_enabled():
    """Respeta «Efectos de animación» en la accesibilidad de Windows."""
    enabled = wintypes.BOOL(True)
    user32.SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(enabled), 0)
    return bool(enabled.value)


MODIFIERS = {"Ctrl": 0x0002, "Alt": 0x0001, "Shift": 0x0004, "Win": 0x0008}
KEYS = {chr(code): code for code in (*range(0x30, 0x3A), *range(0x41, 0x5B))}
KEYS.update({f"F{n}": 0x6F + n for n in range(1, 13)})
KEYS["Espacio"] = 0x20
KEY_NAMES = {code: name for name, code in KEYS.items()}


def parse_hotkey(text):
    """'Ctrl+Alt+W' -> (modificadores, tecla) como los pide Windows."""
    *names, key = text.split("+")
    if key not in KEYS or any(name not in MODIFIERS for name in names):
        raise ValueError(tr("Usa letras, números, F1 a F12 o Espacio."))
    if not set(names) - {"Shift"} and not (key[0] == "F" and len(key) > 1):
        raise ValueError(tr("Incluye Ctrl, Alt o Win."))
    modifiers = 0
    for name in names:
        modifiers |= MODIFIERS[name]
    return modifiers, KEYS[key]


class HotkeyListener:
    """Escucha un atajo global. Windows exige registrarlo y leerlo en el mismo hilo."""

    def __init__(self, on_press):
        self.on_press = on_press  # se llama desde el hilo del atajo
        self.thread = None
        self.thread_id = None
        self.active = False

    def start(self, hotkey):
        """Devuelve True si Windows aceptó el atajo."""
        self.stop()
        modifiers, key = parse_hotkey(hotkey)
        ready = threading.Event()
        accepted = []

        def listen():
            message = wintypes.MSG()
            user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)  # crea la cola
            self.thread_id = kernel32.GetCurrentThreadId()
            if user32.RegisterHotKey(None, HOTKEY_ID, modifiers | MOD_NOREPEAT, key):
                accepted.append(True)
            ready.set()
            if not accepted:
                return
            while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
                if message.message == WM_HOTKEY:
                    self.on_press()
            user32.UnregisterHotKey(None, HOTKEY_ID)

        self.thread = threading.Thread(target=listen, daemon=True)
        self.thread.start()
        ready.wait()
        self.active = bool(accepted)
        return self.active

    def stop(self):
        if self.thread and self.thread.is_alive():
            user32.PostThreadMessageW(self.thread_id, WM_QUIT, 0, 0)
            self.thread.join(timeout=2)
        self.thread = None
        self.active = False


# --------------------------------------------------------------------------
# 2. Imágenes
# --------------------------------------------------------------------------

def scan_folder(folder):
    """Lista de (ruta, fecha, tamaño). Si un archivo cambia, cambia su entrada."""
    images = []
    with os.scandir(folder) as entries:
        for entry in entries:
            if os.path.splitext(entry.name)[1].lower() not in EXTENSIONS:
                continue
            try:
                if entry.is_file():
                    info = entry.stat()
                    images.append((entry.path, info.st_mtime_ns, info.st_size))
            except OSError:
                continue  # se borró mientras se leía
    return sorted(images, key=lambda image: os.path.basename(image[0]).lower())


def load_thumbnail(path, side):
    """Imagen reducida que cubre un cuadro de `side` píxeles. Nula si está dañada."""
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)
    size = reader.size()
    if size.isValid():
        box = QSize(side, side)
        reader.setScaledSize(size.scaled(box, Qt.AspectRatioMode.KeepAspectRatioByExpanding))
    return reader.read()


# --------------------------------------------------------------------------
# 3. Configuración
# --------------------------------------------------------------------------

DEFAULT_CONFIG = {
    "folder": None,             # None = el usuario todavía no dio permiso
    "hotkey": "Ctrl+Alt+W",
    "position": [0.5, 1.0],     # 0..1 dentro de la pantalla: centro, abajo
    "animation": "cordillera",  # una de ANIMATIONS
    "speed": 1.0,               # 2.0 = el doble de rápido
    "language": None,           # "es", "en" o None = el de Windows
}


ANIMATIONS = {
    "cordillera": "Cordillera",   # la cima primero, luego las laderas
    "rebote": "Rebote",           # igual, pero se pasa un poco y vuelve
    "despliegue": "Despliegue",   # las laderas salen de detrás de la cima
    "deslizar": "Deslizar",       # todo entra junto
    "aparecer": "Aparecer",       # solo transparencia
    "ninguna": "Sin animación",
}
MIN_SPEED, MAX_SPEED = 0.25, 3.0


def valid_setting(key, value):
    """El valor listo para usar; lanza un error si no sirve."""
    if key == "folder" and not (value is None or isinstance(value, str)):
        raise ValueError(value)
    if key == "hotkey":
        parse_hotkey(value)
    if key == "position":
        x, y = value
        return [min(max(float(x), 0.0), 1.0), min(max(float(y), 0.0), 1.0)]
    if key == "animation" and value not in ANIMATIONS:
        raise ValueError(value)
    if key == "language" and value is not None and value not in LANGUAGES:
        raise ValueError(value)
    if key == "speed":
        return min(max(float(value), MIN_SPEED), MAX_SPEED)
    return value


def load_config():
    config = dict(DEFAULT_CONFIG)
    try:
        saved = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return config
    for key in DEFAULT_CONFIG:
        try:
            config[key] = valid_setting(key, saved[key])
        except (KeyError, ValueError, TypeError, AttributeError):
            pass  # falta o está dañado: se queda el valor inicial
    return config


def save_config(config):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = CONFIG_PATH.with_suffix(".tmp")
    temporary.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, CONFIG_PATH)


# --------------------------------------------------------------------------
# 4. Cordillera
# --------------------------------------------------------------------------

# Colores tomados del logo: plata y tinta.
SILVER = QColor("#ECEDF1")
MIST = QColor("#D3D6DD")
STONE = QColor("#5E626B")
INK = QColor("#17191D")
FONT = "Segoe UI"

# Ancho y alto según la distancia a la cima. La última ya es invisible.
SLOPE = [(176, 116), (122, 80), (88, 54), (60, 34), (40, 22)]
GAP = 6
MARGIN = 24                     # aire para la sombra
PILL_HEIGHT = 30
PILL_GAP = 14
OPEN_MS, MOVE_MS, CLOSE_MS = 520, 320, 180  # a velocidad 1
CONFIRM_MS, PREVIEW_MS = 450, 1100          # pausas; no dependen de la velocidad
STAGGER = 0.12                  # retraso de cada ladera al abrir

# Distancia de la cima al centro de cada escalón.
OFFSETS = [0.0]
for _inner, _outer in zip(SLOPE, SLOPE[1:]):
    OFFSETS.append(OFFSETS[-1] + _inner[0] / 2 + GAP + _outer[0] / 2)

POPUP_SIZE = QSize(
    round(2 * (OFFSETS[3] + SLOPE[3][0] / 2 + MARGIN)),
    MARGIN + SLOPE[0][1] + PILL_GAP + PILL_HEIGHT + MARGIN,
)


def slope_at(distance):
    """(centro x, ancho, alto, opacidad) a esa distancia de la cima; admite decimales."""
    away = abs(distance)
    last = len(SLOPE) - 1
    if away >= last:
        return None
    step = int(away)
    part = away - step

    def blend(a, b):
        return a + (b - a) * part

    center = blend(OFFSETS[step], OFFSETS[step + 1])
    width = blend(SLOPE[step][0], SLOPE[step + 1][0])
    height = blend(SLOPE[step][1], SLOPE[step + 1][1])
    return (center if distance >= 0 else -center), width, height, min(1.0, last - away)


def edge_at(position):
    """Dirección del borde más cercano, por donde entra el pop-up."""
    x, y = position
    if y > 2 / 3:
        return 0, 1
    if y < 1 / 3:
        return 0, -1
    if x < 1 / 3:
        return -1, 0
    if x > 2 / 3:
        return 1, 0
    return 0, 0  # centro de la pantalla: aparece en su sitio


def entrance(style, reveal, distance):
    """(opacidad, lejanía del borde, apertura) de una imagen mientras se abre.

    La lejanía va de 1 (fuera) a 0 (en su sitio); la apertura, de 0 (detrás de la
    cima) a 1. `reveal` avanza de 0 a 1 a ritmo constante.
    """
    if style in ("cordillera", "rebote"):
        delay = min(abs(distance), 3) * STAGGER
        part = min(max((reveal - delay) / (1 - 3 * STAGGER), 0.0), 1.0)
    else:
        part = reveal
    left = 1 - part
    risen = 1 - left ** 3
    if style == "rebote":
        away = left ** 2 * (2.7 * left - 1.7)  # se pasa del sitio y vuelve
        return min(1.0, risen * 1.6), away, 1.0
    if style == "aparecer":
        return part, 0.0, 1.0
    if style == "despliegue":
        return min(1.0, part * 4), 0.0, risen
    return min(1.0, risen * 1.6), 1 - risen, 1.0


def place_window(position, area, size):
    """Esquina de la ventana para una posición 0..1 dentro del área útil."""
    x, y, width, height = area
    return (
        x + round(position[0] * max(0, width - size[0])),
        y + round(position[1] * max(0, height - size[1])),
    )


def relative_position(corner, area, size):
    """Lo contrario de place_window; sirve en cualquier pantalla."""
    x, y, width, height = area
    return [
        min(max((corner[0] - x) / max(1, width - size[0]), 0), 1),
        min(max((corner[1] - y) / max(1, height - size[1]), 0), 1),
    ]


class Popup(QWidget):
    thumbnail_ready = Signal(object, QImage)
    wallpaper_done = Signal(int, bool)

    def __init__(self, app):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.NoDropShadowWindowHint)
        self.app = app
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle(APP_NAME)
        self.setFixedSize(POPUP_SIZE)
        self.setMouseTracking(True)

        self.images = []
        self.photos = {}            # imagen -> QPixmap, o None si está dañada
        self.requested = set()
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(2)
        self.priority = 0
        self.thumbnail_ready.connect(self.on_thumbnail)
        self.wallpaper_done.connect(self.on_wallpaper)

        self.selected = 0
        self.current = ""           # fondo en uso
        self.message = ""
        self.is_open = False
        self.applying = False
        self.previewing = False     # abierto desde Ajustes, sin quitarle el foco
        self.targets = []           # zonas con clic: (rectángulo, acción)
        self.press = None
        self.dragged = False
        self.wheel = 0

        self.position = 0.0         # imagen que está en la cima; decimal al moverse
        self.reveal = 0.0           # 0 = oculto, 1 = abierto
        self.sliding = self.animation(self.set_position)
        self.showing = self.animation(self.set_reveal)
        self.showing.finished.connect(self.on_reveal_end)
        self.closed_at = QElapsedTimer()
        self.closing = QTimer(self, singleShot=True, timeout=self.close_popup)

    def animation(self, update):
        animation = QVariantAnimation(self)
        animation.valueChanged.connect(update)
        return animation

    def run(self, animation, start, end, duration, curve):
        animation.stop()
        animation.setStartValue(float(start))
        animation.setEndValue(float(end))
        still = self.app.config["animation"] == "ninguna" or not animations_enabled()
        animation.setDuration(0 if still else round(duration / self.app.config["speed"]))
        animation.setEasingCurve(curve)
        animation.start()

    def set_position(self, value):
        self.position = value
        self.update()

    def set_reveal(self, value):
        self.reveal = value
        self.update()

    # Datos ---------------------------------------------------------------

    def set_images(self, images):
        chosen = self.images[self.selected][0] if self.images else None
        if chosen is None:
            self.selected = len(images) // 2  # primera vez: montaña con dos laderas
        self.images = images
        alive = set(images)
        self.photos = {key: photo for key, photo in self.photos.items() if key in alive}
        self.requested &= alive
        paths = [image[0] for image in images]
        if chosen in paths:
            self.selected = paths.index(chosen)
        else:
            self.selected = min(self.selected, max(0, len(images) - 1))
        self.sliding.stop()
        self.position = float(self.selected)
        self.request_thumbnails()
        self.update()

    def request_thumbnails(self):
        """Pide las cercanas; las últimas pedidas se cargan primero."""
        ratio = max(screen.devicePixelRatio() for screen in QGuiApplication.screens())
        side = round(SLOPE[0][0] * ratio)
        nearby = self.images[max(0, self.selected - 8):self.selected + 9]
        for image in nearby:
            if image not in self.requested:
                self.requested.add(image)
                self.priority += 1
                self.pool.start(
                    lambda image=image: self.thumbnail_ready.emit(
                        image, load_thumbnail(image[0], side)),
                    self.priority)

    def on_thumbnail(self, image, picture):
        if image in self.requested:
            self.photos[image] = None if picture.isNull() else QPixmap.fromImage(picture)
            self.update()

    # Abrir y cerrar ------------------------------------------------------

    def toggle(self):
        if self.is_open and not self.previewing:
            self.close_popup()
        else:
            self.open_popup()

    def preview(self):
        """Muestra un momento cómo queda, sin quitarle el foco a Ajustes."""
        self.showing.stop()
        self.reveal = 0.0
        self.open_popup(preview=True)
        self.closing.start(self.showing.duration() + PREVIEW_MS)

    def open_popup(self, preview=False):
        self.previewing = preview
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, preview)
        self.closing.stop()
        self.applying = False
        self.message = ""
        self.current = os.path.normcase(get_wallpaper())
        for index, image in enumerate(self.images):
            if os.path.normcase(image[0]) == self.current:
                self.selected = index
        self.sliding.stop()
        self.position = float(self.selected)
        self.request_thumbnails()
        self.is_open = True
        self.place()
        self.show()
        self.raise_()
        if not preview:
            self.activateWindow()
            user32.SetForegroundWindow(int(self.winId()))
            self.setFocus()
        self.run(self.showing, self.reveal, 1, OPEN_MS, QEasingCurve.Type.Linear)

    def just_closed(self):
        return self.closed_at.isValid() and self.closed_at.elapsed() < 300

    def close_popup(self):
        if self.is_open:
            self.is_open = False
            self.closed_at.start()
            self.press = None
            self.closing.stop()
            self.run(self.showing, self.reveal, 0, CLOSE_MS, QEasingCurve.Type.InQuad)

    def on_reveal_end(self):
        if not self.is_open:
            self.hide()

    def area(self):
        """Pantalla del mouse, sin la barra de tareas."""
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        return area.x(), area.y(), area.width(), area.height()

    def place(self):
        size = (self.width(), self.height())
        self.move(*place_window(self.app.config["position"], self.area(), size))

    # Acciones ------------------------------------------------------------

    def select(self, index):
        if self.images and self.is_open and not self.applying:
            self.selected = index % len(self.images)
            self.message = ""
            self.request_thumbnails()
            self.run(self.sliding, self.position, self.selected, MOVE_MS,
                     QEasingCurve.Type.OutCubic)

    def apply(self, index):
        if not self.images or not self.is_open or self.applying:
            return
        if index != self.selected:
            self.select(index)
        self.applying = True
        path = self.images[index][0]
        broken = self.photos.get(self.images[index], True) is None

        def work():  # Windows puede tardar; así la animación no se detiene
            try:
                if broken or not QImageReader(path).canRead():
                    raise OSError("imagen dañada")
                set_wallpaper(path)
                worked = True
            except OSError:
                worked = False
            self.wallpaper_done.emit(index, worked)

        self.priority += 1
        self.pool.start(work, self.priority)

    def on_wallpaper(self, index, worked):
        self.applying = False
        if worked:
            self.current = os.path.normcase(get_wallpaper())
            self.closing.start(CONFIRM_MS)
        else:
            self.message = tr("No se pudo usar esta imagen. Prueba con otra.")
        self.update()

    # Teclado y mouse -----------------------------------------------------

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key.Key_Left:
            self.select(self.selected - 1)
        elif key == Qt.Key.Key_Right:
            self.select(self.selected + 1)
        elif key == Qt.Key.Key_Home:
            self.select(0)
        elif key == Qt.Key.Key_End:
            self.select(len(self.images) - 1)
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not event.isAutoRepeat():
            if self.images:
                self.apply(self.selected)
            else:
                self.empty_action()
        elif key == Qt.Key.Key_Escape:
            self.close_popup()

    def wheelEvent(self, event):
        self.wheel += event.angleDelta().y() or -event.angleDelta().x()
        steps = int(self.wheel / 120)
        if steps:
            self.wheel -= steps * 120
            self.select(self.selected - steps)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.ActivationChange:
            if not self.isActiveWindow():
                self.close_popup()
            elif self.previewing:  # hizo clic en la vista previa: ya es de verdad
                self.previewing = False
                self.closing.stop()
        super().changeEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.press = (event.globalPosition().toPoint(), self.pos())
            self.dragged = False

    def mouseMoveEvent(self, event):
        if not self.press:
            hand = self.action_at(event.position()) is not None
            self.setCursor(Qt.CursorShape.PointingHandCursor if hand
                           else Qt.CursorShape.ArrowCursor)
            return
        moved = event.globalPosition().toPoint() - self.press[0]
        if self.dragged or moved.manhattanLength() > 6:
            self.dragged = True
            self.move(self.press[1] + moved)

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self.press:
            return
        self.press = None
        if self.dragged:
            corner, size = (self.x(), self.y()), (self.width(), self.height())
            self.app.set_position(relative_position(corner, self.area(), size))
            self.place()
            return
        action = self.action_at(event.position())
        if action:
            action()

    def action_at(self, point):
        for rect, action in self.targets:
            if rect.contains(point):
                return action
        return None

    def empty_action(self):
        self.app.show_settings() if self.app.folder_missing else self.app.open_folder()

    # Dibujo --------------------------------------------------------------

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing
                               | QPainter.RenderHint.SmoothPixmapTransform)
        self.targets = []
        # De fuera hacia dentro, para que la cima quede encima.
        count = len(self.images)
        if self.previewing and not count:
            count, self.position = 7, 3.0  # siluetas, para ver la animación sin fotos
        order = sorted(range(count), key=lambda i: -abs(i - self.position))
        for index in order:
            self.paint_image(painter, index)
        self.targets.reverse()
        self.paint_pill(painter)

    def motion(self, distance):
        """(opacidad, desplazamiento x, desplazamiento y, apertura) en este instante."""
        style = self.app.config["animation"]
        if self.is_open:
            shown, away, spread = entrance(style, self.reveal, distance)
            travel = 90 * away
        else:
            shown = self.reveal
            travel = 0 if style in ("aparecer", "despliegue") else 24 * (1 - shown)
            spread = shown if style == "despliegue" else 1.0
        x, y = edge_at(self.app.config["position"])
        return shown, x * travel, y * travel, spread

    def paint_image(self, painter, index):
        distance = index - self.position
        slope = slope_at(distance)
        if slope is None:
            return
        center, width, height, opacity = slope
        shown, dx, dy, spread = self.motion(distance)
        if shown <= 0:
            return
        base = MARGIN + SLOPE[0][1] + dy
        middle = self.width() / 2 + center * spread + dx
        rect = QRectF(middle - width / 2, base - height, width, height)
        peak = max(0.0, 1 - abs(distance))   # 1 en la cima, 0 en las laderas
        radius = 6 + 4 * peak
        painter.setOpacity(opacity * shown)
        self.paint_shadow(painter, rect, radius, 5 + round(5 * peak))
        painter.setPen(Qt.PenStyle.NoPen)
        if peak > 0:
            edge = 3 * peak
            painter.setBrush(SILVER)
            painter.drawRoundedRect(rect.adjusted(-edge, -edge, edge, edge),
                                    radius + edge, radius + edge)

        image = self.images[index] if self.images else None
        photo = self.photos.get(image)
        if photo:
            scale = max(width / photo.width(), height / photo.height())
            fit = QTransform.fromTranslate(
                rect.center().x() - photo.width() * scale / 2,
                rect.center().y() - photo.height() * scale / 2).scale(scale, scale)
            brush = QBrush(photo)
            brush.setTransform(fit)
            painter.setBrush(brush)
            painter.drawRoundedRect(rect, radius, radius)
        else:
            painter.setBrush(MIST)
            painter.drawRoundedRect(rect, radius, radius)
            if image in self.photos and peak > 0.5:
                painter.setPen(STONE)
                painter.setFont(font(12))
                painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, tr("No se puede leer"))
        if opacity > 0.5:
            self.targets.append((rect, lambda: self.apply(index)))

    def paint_shadow(self, painter, rect, radius, size):
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(15, 18, 26, 14))
        for grow in range(size, 0, -1):
            painter.drawRoundedRect(rect.adjusted(-grow, -grow + 3, grow, grow + 3),
                                    radius + grow, radius + grow)

    def paint_pill(self, painter):
        shown, dx, dy, _ = self.motion(0)
        if shown <= 0:
            return
        action = None
        detail = ""
        if self.message:
            text = self.message
        elif self.images:
            image = self.images[self.selected]
            text = os.path.splitext(os.path.basename(image[0]))[0]
            in_use = os.path.normcase(image[0]) == self.current
            detail = tr("En uso") if in_use else tr(
                "{n} de {total}", n=self.selected + 1, total=len(self.images))
        elif self.app.folder_missing:
            text, detail = tr("No encuentro tu carpeta de fondos"), tr("Elegir otra")
            action = self.empty_action
        else:
            text, detail = tr("Tu carpeta está vacía. Agrega un PNG o JPG"), tr("Abrir carpeta")
            action = self.empty_action

        strong, quiet = font(13, QFont.Weight.DemiBold), font(12)
        text = QFontMetricsF(strong).elidedText(text, Qt.TextElideMode.ElideMiddle, 340)
        text_width = QFontMetricsF(strong).horizontalAdvance(text) + 1
        detail_width = QFontMetricsF(quiet).horizontalAdvance(detail) + 1 if detail else 0
        width = 14 + text_width + (12 + detail_width if detail else 0) + 14
        top = MARGIN + SLOPE[0][1] + PILL_GAP + dy
        left = (self.width() - width) / 2 + dx
        pill = QRectF(left, top, width, PILL_HEIGHT)
        gear = QRectF(pill.right() + 8, top, PILL_HEIGHT, PILL_HEIGHT)

        painter.setOpacity(shown)
        for shape in (pill, gear):
            self.paint_shadow(painter, shape, PILL_HEIGHT / 2, 5)
            painter.setBrush(SILVER)
            painter.drawRoundedRect(shape, PILL_HEIGHT / 2, PILL_HEIGHT / 2)
        middle = Qt.AlignmentFlag.AlignVCenter
        painter.setPen(INK)
        painter.setFont(strong)
        painter.drawText(QRectF(left + 14, top - 1, text_width, PILL_HEIGHT), middle, text)
        if detail:
            quiet.setUnderline(action is not None)
            painter.setFont(quiet)
            painter.setPen(STONE)
            painter.drawText(QRectF(left + 26 + text_width, top - 1, detail_width,
                                    PILL_HEIGHT), middle, detail)
        icons = QFont("Segoe Fluent Icons")
        icons.setFamilies(["Segoe Fluent Icons", "Segoe MDL2 Assets"])
        icons.setPixelSize(14)
        painter.setFont(icons)
        painter.setPen(INK)
        painter.drawText(gear, Qt.AlignmentFlag.AlignCenter, "\ue713")
        if action:
            self.targets.append((pill, action))
        self.targets.append((gear, self.app.show_settings))


def font(pixels, weight=QFont.Weight.Normal):
    result = QFont(FONT)
    result.setPixelSize(pixels)
    result.setWeight(weight)
    return result


# --------------------------------------------------------------------------
# 5. App
# --------------------------------------------------------------------------

POSITIONS = {  # en el orden en que se dibujan: tres filas de tres
    "Arriba a la izquierda": [0.0, 0.0],
    "Arriba al centro": [0.5, 0.0],
    "Arriba a la derecha": [1.0, 0.0],
    "Al centro a la izquierda": [0.0, 0.5],
    "En medio de la pantalla": [0.5, 0.5],
    "Al centro a la derecha": [1.0, 0.5],
    "Abajo a la izquierda": [0.0, 1.0],
    "Abajo al centro": [0.5, 1.0],
    "Abajo a la derecha": [1.0, 1.0],
}
SPEED_STEP = 0.25
RUNNING_NOTE = "Puedes cerrar esta ventana. WallChanger sigue activo junto al reloj."
TAKEN_NOTE = "Otro programa ya usa este atajo. Elige uno distinto."
STYLE = """
QWidget { background: #ECEDF1; color: #17191D; font-family: 'Segoe UI'; font-size: 13px; }
QLabel#title { font-size: 21px; font-weight: 600; }
QLabel#section { font-weight: 600; }
QLabel#note { color: #5E626B; font-size: 12px; }
QPushButton { background: #FFFFFF; border: 1px solid #B4B8C2; border-radius: 6px;
              padding: 6px 14px; }
QPushButton:hover { background: #F6F7F9; border-color: #5E626B; }
QPushButton:pressed { background: #D3D6DD; }
QPushButton:focus { border: 2px solid #17191D; padding: 5px 13px; }
QPushButton:checked { background: #17191D; color: #ECEDF1; border-color: #17191D; }
QPushButton:checked:focus { border: 2px solid #8A8F9B; }
QWidget#screen { background: #D3D6DD; border-radius: 8px; }
QPushButton#language { padding: 3px 9px; font-size: 12px; }
QPushButton#language:focus { padding: 2px 8px; }
QPushButton#cell { padding: 0; border-radius: 4px; border-color: #C3C7D0; }
QPushButton#cell:focus { padding: 0; }
QCheckBox { spacing: 8px; min-height: 26px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #5E626B;
                       border-radius: 4px; background: #FFFFFF; }
QCheckBox::indicator:checked { background: #17191D; border-color: #17191D;
                               image: url("CHECK_PATH"); }
QCheckBox::indicator:focus { border: 2px solid #17191D; width: 14px; height: 14px; }
QCheckBox::indicator:checked:focus { border-color: #8A8F9B; }
QSlider { min-height: 26px; }
QSlider::groove:horizontal { height: 4px; border-radius: 2px; background: #B4B8C2; }
QSlider::sub-page:horizontal { border-radius: 2px; background: #17191D; }
QSlider::handle:horizontal { width: 18px; height: 18px; margin: -7px 0; border-radius: 9px;
                             background: #17191D; }
QSlider::handle:horizontal:focus { background: #ECEDF1; border: 3px solid #17191D;
                                   width: 12px; height: 12px; }
QPushButton#main { background: #17191D; color: #ECEDF1; border-color: #17191D; }
QPushButton#main:hover { background: #33363D; }
QPushButton#main:focus { border: 2px solid #5E626B; }
"""


def label(text, name=""):
    result = QLabel(text)
    result.setObjectName(name)
    result.setTextFormat(Qt.TextFormat.PlainText)
    result.setWordWrap(name != "title")
    return result


def hotkey_text(hotkey):
    """El atajo como se lee; «Espacio» es su nombre interno en los dos idiomas."""
    return hotkey.replace("Espacio", tr("Espacio"))


def path_label(path):
    """Una ruta en una sola línea; si es larga se acorta por el medio."""
    result = label(QFontMetricsF(font(13)).elidedText(
        path, Qt.TextElideMode.ElideMiddle, 425))
    result.setWordWrap(False)
    result.setToolTip(path)
    return result


def speed_text(speed):
    text = f"{speed:g}×"
    return text.replace(".", ",") if language() == "es" else text


def button(text, action, name=""):
    result = QPushButton(text)
    result.setObjectName(name)
    result.setAutoDefault(True)
    result.clicked.connect(lambda: action())
    return result


def row(*widgets):
    layout = QHBoxLayout()
    layout.setSpacing(8)
    for widget in widgets:
        layout.addStretch(1) if widget is None else layout.addWidget(widget)
    return layout


class App(QWidget):
    """La ventana de permiso y ajustes; también une carpeta, atajo y pop-up."""

    hotkey_pressed = Signal()

    def __init__(self, quiet=False):
        # La ventana es plateada siempre; así Windows en modo oscuro no pinta
        # casillas y bordes blancos sobre ella.
        QGuiApplication.styleHints().setColorScheme(Qt.ColorScheme.Light)
        super().__init__()
        self.config = load_config()
        set_language(self.config["language"])
        self.images = None
        self.folder_missing = False
        self.capturing = False
        self.started = False
        self.startup_wanted = False  # lo marcado en la primera pantalla, aún sin aplicar
        self.page = None
        self.count = self.status = self.shortcut = self.place_name = None

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.setStyleSheet(STYLE.replace("CHECK_PATH", CHECK_PATH.as_posix()))
        self.outer = QVBoxLayout(self)
        self.outer.setContentsMargins(0, 0, 0, 0)
        self.outer.setSizeConstraint(QVBoxLayout.SizeConstraint.SetFixedSize)

        self.popup = Popup(self)
        self.hotkey_pressed.connect(self.popup.toggle)
        self.hotkey = HotkeyListener(self.hotkey_pressed.emit)
        self.tray = self.make_tray()
        self.scanner = QTimer(self, interval=SCAN_EVERY_MS, timeout=self.watch_folder)
        if self.config["folder"]:
            self.start()
            if not quiet and self.hotkey.active:
                self.tray.showMessage(
                    tr("WallChanger está activo"),
                    tr("Pulsa {atajo} para elegir tu fondo.",
                       atajo=hotkey_text(self.config["hotkey"])),
                    self.windowIcon(), 4000)
        else:
            self.show_permission()

    # Bandeja -------------------------------------------------------------

    def make_tray(self):
        """El icono junto al reloj. Un clic abre el pop-up; clic derecho, el menú."""
        self.menu = QMenu()
        self.fill_menu()
        tray = QSystemTrayIcon(self.windowIcon(), self)
        tray.setContextMenu(self.menu)
        tray.activated.connect(self.on_tray)
        return tray

    def fill_menu(self):
        self.menu.clear()
        choose = self.menu.addAction(tr("Elegir fondo"))
        # Espera a que el menú se cierre, para que no le quite el foco al pop-up.
        choose.triggered.connect(lambda: QTimer.singleShot(0, self.popup.open_popup))
        self.menu.setDefaultAction(choose)
        self.menu.addAction(tr("Abrir carpeta de fondos")).triggered.connect(self.open_folder)
        self.menu.addAction(tr("Ajustes")).triggered.connect(self.show_settings)
        self.menu.addSeparator()
        self.menu.addAction(tr("Salir de WallChanger")).triggered.connect(self.quit)

    def on_tray(self, reason):
        if reason != QSystemTrayIcon.ActivationReason.Trigger:
            return
        # Si estaba abierto, este mismo clic ya lo cerró al quitarle el foco.
        if not self.popup.just_closed():
            self.popup.toggle()

    def update_tray(self):
        self.tray.setToolTip(f"{APP_NAME} {__version__} ({hotkey_text(self.config['hotkey'])})")

    def new_page(self, title):
        if self.page:
            self.outer.removeWidget(self.page)
            self.page.hide()
            self.page.deleteLater()
        self.page = QWidget()
        self.page.setFixedWidth(480)
        layout = QVBoxLayout(self.page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(6)
        logo = QLabel()
        picture = QPixmap(str(ICON_PATH))
        if not picture.isNull():
            ratio = self.devicePixelRatio()
            picture = picture.scaledToWidth(round(56 * ratio),
                                            Qt.TransformationMode.SmoothTransformation)
            picture.setDevicePixelRatio(ratio)
            logo.setPixmap(picture)
        layout.addLayout(row(logo, label(title, "title"), None, *self.language_buttons()))
        self.outer.addWidget(self.page)
        return layout

    def language_buttons(self):
        group = QButtonGroup(self.page)
        for code, name in LANGUAGES.items():
            choice = button(code.upper(), lambda code=code: self.change_language(code),
                            "language")
            choice.setCheckable(True)
            choice.setChecked(code == language())
            choice.setToolTip(name)
            choice.setAccessibleName(name)
            group.addButton(choice)
        return group.buttons()

    def change_language(self, code):
        self.config["language"] = code
        set_language(code)
        self.fill_menu()
        self.update_tray()
        if self.started:
            self.save()
            self.show_settings()
        else:  # sin permiso todavía no se guarda nada en el equipo
            self.show_permission()

    def present(self):
        self.show()
        self.raise_()
        self.activateWindow()

    # Permiso inicial -----------------------------------------------------

    def show_permission(self):
        pictures = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.PicturesLocation)
        folder = Path(pictures) / APP_NAME
        layout = self.new_page(tr("Tu carpeta de fondos"))
        layout.addSpacing(8)
        layout.addWidget(label(tr(
            "WallChanger necesita tu permiso para crear una carpeta y leer las imágenes "
            "que pongas en ella. No revisa ninguna otra carpeta.")))
        layout.addSpacing(6)
        layout.addWidget(label(tr("Se creará en:"), "note"))
        layout.addWidget(path_label(str(folder)))
        layout.addSpacing(10)
        startup = QCheckBox(tr("Abrir WallChanger al iniciar Windows"))
        startup.setChecked(self.startup_wanted)
        startup.toggled.connect(lambda checked: setattr(self, "startup_wanted", checked))
        layout.addWidget(startup)
        layout.addSpacing(14)
        allow = button(tr("Permitir y crear carpeta"),
                       lambda: self.accept_folder(folder), "main")
        layout.addLayout(row(
            allow,
            button(tr("Elegir otra…"), self.choose_folder),
            button(tr("No permitir"), self.quit), None))
        allow.setFocus()  # y no el selector de idioma, que va antes
        self.present()

    def choose_folder(self):
        chosen = QFileDialog.getExistingDirectory(self, tr("Carpeta para tus fondos"))
        if chosen:
            self.accept_folder(Path(chosen))

    def accept_folder(self, folder):
        previous = self.config["folder"]
        try:
            folder.mkdir(parents=True, exist_ok=True)
            self.config["folder"] = str(folder)
            save_config(self.config)
        except OSError as error:
            self.config["folder"] = previous
            QMessageBox.critical(
                self, APP_NAME, tr("No se pudo usar esa carpeta.") + f"\n\n{error}")
            return
        if self.started:
            self.watch_folder()
            self.show_settings()
        else:
            error = self.apply_startup() if self.startup_wanted else ""
            self.start()
            if self.hotkey.active:  # si no, start() ya mostró Ajustes con el aviso
                self.show_settings()
            if error:
                self.status.setText(error)

    def start(self):
        self.started = True
        self.update_tray()
        self.tray.show()
        self.watch_folder()
        self.scanner.start()
        if not self.hotkey.start(self.config["hotkey"]):
            self.show_settings()
            self.status.setText(tr(TAKEN_NOTE))

    # Carpeta -------------------------------------------------------------

    def watch_folder(self):
        try:
            images, missing = scan_folder(self.config["folder"]), False
        except OSError:
            images, missing = [], True
        if images != self.images or missing != self.folder_missing:
            self.images, self.folder_missing = images, missing
            self.popup.set_images(images)
            if self.count:
                self.count.setText(self.count_text())

    def count_text(self):
        if self.folder_missing:
            return tr("Esta carpeta ya no existe. Elige otra.")
        total = len(self.images or [])
        return tr("1 imagen detectada") if total == 1 else tr(
            "{n} imágenes detectadas", n=total)

    def open_folder(self):
        try:
            os.startfile(self.config["folder"])
        except OSError:
            self.show_settings()

    # Ajustes -------------------------------------------------------------

    def show_settings(self):
        self.popup.close_popup()
        self.end_capture()
        layout = self.new_page(APP_NAME)

        layout.addSpacing(8)
        layout.addWidget(label(tr("Carpeta de fondos"), "section"))
        layout.addWidget(path_label(self.config["folder"]))
        self.count = label(self.count_text(), "note")
        layout.addWidget(self.count)
        open_folder = button(tr("Abrir carpeta"), self.open_folder)
        layout.addLayout(row(open_folder,
                             button(tr("Cambiar carpeta…"), self.choose_folder), None))
        open_folder.setFocus()

        layout.addSpacing(14)
        layout.addWidget(label(tr("Atajo de teclado"), "section"))
        self.shortcut = label(hotkey_text(self.config["hotkey"]))
        self.shortcut.setWordWrap(False)
        layout.addLayout(row(self.shortcut, None,
                             button(tr("Cambiar atajo"), self.begin_capture)))

        layout.addSpacing(14)
        layout.addWidget(label(tr("Posición del pop-up"), "section"))
        self.add_position_controls(layout)
        layout.addSpacing(14)
        layout.addWidget(label(tr("Animación"), "section"))
        self.add_animation_controls(layout)

        layout.addSpacing(14)
        startup = QCheckBox(tr("Abrir WallChanger al iniciar Windows"))
        startup.setChecked(starts_with_windows())
        startup.clicked.connect(lambda checked: self.change_startup(startup, checked))
        layout.addWidget(startup)

        layout.addSpacing(12)
        self.status = label(tr(RUNNING_NOTE), "note")
        layout.addWidget(self.status)
        layout.addLayout(row(None, button(tr("Salir de WallChanger"), self.quit)))
        self.present()

    def apply_startup(self, enabled=True):
        """Cambia el inicio con Windows. Devuelve el error para mostrarlo, o ""."""
        try:
            set_start_with_windows(enabled)
        except OSError as error:
            return tr("No se pudo cambiar el inicio con Windows: {error}", error=error)
        return ""

    def change_startup(self, box, enabled):
        error = self.apply_startup(enabled)
        if error:
            box.setChecked(not enabled)
            self.status.setText(error)
            return
        self.status.setText(tr("Se abrirá al iniciar Windows.") if enabled
                            else tr("Ya no se abrirá al iniciar Windows."))

    def add_position_controls(self, layout):
        """Una pantalla en miniatura: cada casilla es un lugar del pop-up."""
        screen = QWidget()
        screen.setObjectName("screen")
        grid = QGridLayout(screen)
        grid.setContentsMargins(6, 6, 6, 6)
        grid.setSpacing(4)
        self.cells = QButtonGroup(screen)
        for index, (name, value) in enumerate(POSITIONS.items()):
            cell = button("", lambda value=value: self.change("position", value), "cell")
            cell.setCheckable(True)
            cell.setFixedSize(46, 26)
            cell.setToolTip(tr(name))
            cell.setAccessibleName(tr(name))
            self.cells.addButton(cell, index)
            grid.addWidget(cell, index // 3, index % 3)
        self.place_name = label("")
        text = QVBoxLayout()
        text.addStretch(1)
        text.addWidget(self.place_name)
        text.addWidget(label(tr("El pop-up entra desde ese borde. También puedes "
                                "arrastrarlo a cualquier lugar."), "note"))
        text.addStretch(1)
        line = row(screen)
        line.setSpacing(16)
        line.addLayout(text, 1)
        layout.addLayout(line)
        self.show_position()

    def show_position(self):
        """Marca la casilla en uso, o ninguna si lo arrastraste a otro sitio."""
        if not self.place_name:
            return
        places = list(POSITIONS.values())
        position = self.config["position"]
        chosen = places.index(position) if position in places else -1
        self.cells.setExclusive(False)
        for cell in self.cells.buttons():
            cell.setChecked(self.cells.id(cell) == chosen)
        self.cells.setExclusive(chosen >= 0)
        self.place_name.setText(tr(list(POSITIONS)[chosen]) if chosen >= 0 else tr("Lugar propio"))

    def add_animation_controls(self, layout):
        grid = QGridLayout()
        grid.setSpacing(8)
        styles = QButtonGroup(self.page)
        for index, (style, name) in enumerate(ANIMATIONS.items()):
            choice = button(tr(name), lambda style=style: self.change("animation", style))
            choice.setCheckable(True)
            choice.setChecked(style == self.config["animation"])
            styles.addButton(choice)
            grid.addWidget(choice, index // 3, index % 3)
        layout.addLayout(grid)

        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setAccessibleName(tr("Velocidad de la animación"))
        slider.setRange(round(MIN_SPEED / SPEED_STEP), round(MAX_SPEED / SPEED_STEP))
        slider.setPageStep(1)
        slider.setValue(round(self.config["speed"] / SPEED_STEP))
        amount = label(speed_text(self.config["speed"]))
        amount.setWordWrap(False)
        amount.setFixedWidth(44)
        amount.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        slider.valueChanged.connect(
            lambda value: amount.setText(speed_text(value * SPEED_STEP)))
        # Al arrastrar solo se guarda al soltar; con teclado o clic, en cada paso.
        slider.valueChanged.connect(
            lambda value: slider.isSliderDown() or self.change("speed", value * SPEED_STEP))
        slider.sliderReleased.connect(
            lambda: self.change("speed", slider.value() * SPEED_STEP))
        speed = label(tr("Velocidad"))
        speed.setWordWrap(False)
        line = row(speed, slider, amount)
        line.setStretch(1, 1)
        layout.addLayout(line)
        if not animations_enabled():
            layout.addWidget(label(tr(
                "Windows tiene desactivados los efectos de animación, "
                "así que no verás movimiento."), "note"))

    def change(self, key, value):
        """Guarda un ajuste del pop-up y lo enseña."""
        self.config[key] = list(value) if key == "position" else value
        self.save()
        self.show_position()
        self.popup.preview()

    def set_position(self, position):
        self.config["position"] = position
        self.save()
        self.show_position()

    def save(self):
        try:
            save_config(self.config)
        except OSError as error:
            QMessageBox.critical(
                self, APP_NAME, tr("No se guardaron los ajustes.") + f"\n\n{error}")

    # Cambio de atajo -----------------------------------------------------

    def begin_capture(self):
        self.hotkey.stop()  # para poder volver a pulsar el atajo actual
        self.capturing = True
        self.shortcut.setText(tr("Pulsa el nuevo atajo…"))
        self.status.setText(tr("Esc para cancelar."))
        self.grabKeyboard()

    def keyPressEvent(self, event):
        if not self.capturing:
            super().keyPressEvent(event)
            return
        key = event.nativeVirtualKey()
        if key == 0x1B:
            self.end_capture()
            return
        if key in (0x10, 0x11, 0x12, 0x5B, 0x5C, *range(0xA0, 0xA6)):
            return  # aún falta la tecla principal
        held = event.modifiers()
        names = [name for name, modifier in (
            ("Ctrl", Qt.KeyboardModifier.ControlModifier),
            ("Alt", Qt.KeyboardModifier.AltModifier),
            ("Shift", Qt.KeyboardModifier.ShiftModifier),
            ("Win", Qt.KeyboardModifier.MetaModifier)) if held & modifier]
        self.try_hotkey("+".join([*names, KEY_NAMES.get(key, "?")]))

    def try_hotkey(self, hotkey):
        try:
            accepted = self.hotkey.start(hotkey)
        except ValueError as error:
            self.status.setText(str(error))
            return
        if not accepted:
            self.status.setText(tr(
                "{atajo} ya está en uso. Prueba otro.", atajo=hotkey_text(hotkey)))
            return
        self.config["hotkey"] = hotkey
        self.save()
        self.update_tray()
        self.end_capture(restart=False)
        self.status.setText(tr("Atajo guardado."))

    def end_capture(self, restart=True):
        if not self.capturing:
            return
        self.capturing = False
        self.releaseKeyboard()
        self.shortcut.setText(hotkey_text(self.config["hotkey"]))
        self.status.setText(tr(RUNNING_NOTE))
        if restart and not self.hotkey.start(self.config["hotkey"]):
            self.status.setText(tr(TAKEN_NOTE))

    def changeEvent(self, event):
        if event.type() == QEvent.Type.ActivationChange and not self.isActiveWindow():
            self.end_capture()
        super().changeEvent(event)

    def closeEvent(self, event):
        self.end_capture()
        if self.started:
            event.accept()  # solo se cierra la ventana; el atajo sigue activo
        else:
            self.quit()

    def quit(self):
        self.capturing = False
        self.hotkey.stop()
        self.scanner.stop()
        self.tray.hide()
        self.popup.hide()
        self.popup.pool.clear()
        self.popup.pool.waitForDone()
        QApplication.quit()


def main():
    application = QApplication(sys.argv)
    application.setQuitOnLastWindowClosed(False)
    mutex = kernel32.CreateMutexW(None, False, "WallChanger.unica")
    if mutex and ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        if "--inicio" in sys.argv:
            return
        config = load_config()
        set_language(config["language"])
        QMessageBox.information(
            None, APP_NAME, tr("WallChanger ya está abierto. Pulsa {atajo}.",
                               atajo=hotkey_text(config["hotkey"])))
        return
    window = App(quiet="--inicio" in sys.argv)  # la referencia mantiene viva la app
    application.exec()
    del window


if __name__ == "__main__":
    main()
