"""Idiomas de WallChanger.

En el código los textos están en español: tr("Ajustes"). Si el idioma elegido es inglés
se busca aquí su traducción. Los datos variables van entre llaves: tr("{n} de {total}", ...).
"""

import ctypes

LANGUAGES = {"es": "Español", "en": "English"}
SPANISH = 0x0A

ENGLISH = {
    # Pop-up
    "No se pudo usar esta imagen. Prueba con otra.": "Couldn't use this image. Try another one.",
    "No se puede leer": "Can't be read",
    "En uso": "In use",
    "{n} de {total}": "{n} of {total}",
    "No encuentro tu carpeta de fondos": "Can't find your wallpaper folder",
    "Elegir otra": "Choose another",
    "Tu carpeta está vacía. Agrega un PNG o JPG": "Your folder is empty. Add a PNG or JPG",
    "Abrir carpeta": "Open folder",
    # Permiso
    "Tu carpeta de fondos": "Your wallpaper folder",
    "WallChanger necesita tu permiso para crear una carpeta y leer las imágenes que pongas "
    "en ella. No revisa ninguna otra carpeta.":
        "WallChanger needs your permission to create a folder and read the images you put "
        "in it. It doesn't look in any other folder.",
    "Se creará en:": "It will be created in:",
    "Permitir y crear carpeta": "Allow and create folder",
    "Elegir otra…": "Choose another…",
    "No permitir": "Don't allow",
    "Carpeta para tus fondos": "Folder for your wallpapers",
    "No se pudo usar esa carpeta.": "Couldn't use that folder.",
    # Icono junto al reloj
    "WallChanger está activo": "WallChanger is running",
    "Pulsa {atajo} para elegir tu fondo.": "Press {atajo} to choose your wallpaper.",
    "WallChanger ya está abierto. Pulsa {atajo}.": "WallChanger is already open. Press {atajo}.",
    "Elegir fondo": "Choose wallpaper",
    "Abrir carpeta de fondos": "Open wallpaper folder",
    "Ajustes": "Settings",
    "Salir de WallChanger": "Quit WallChanger",
    # Ajustes: carpeta
    "Carpeta de fondos": "Wallpaper folder",
    "Cambiar carpeta…": "Change folder…",
    "Esta carpeta ya no existe. Elige otra.": "This folder no longer exists. Choose another one.",
    "1 imagen detectada": "1 image found",
    "{n} imágenes detectadas": "{n} images found",
    # Ajustes: atajo
    "Atajo de teclado": "Keyboard shortcut",
    "Cambiar atajo": "Change shortcut",
    "Pulsa el nuevo atajo…": "Press the new shortcut…",
    "Esc para cancelar.": "Esc to cancel.",
    "Atajo guardado.": "Shortcut saved.",
    "{atajo} ya está en uso. Prueba otro.": "{atajo} is already in use. Try another one.",
    "Otro programa ya usa este atajo. Elige uno distinto.":
        "Another program already uses this shortcut. Choose a different one.",
    "Usa letras, números, F1 a F12 o Espacio.": "Use letters, numbers, F1 to F12 or Space.",
    "Incluye Ctrl, Alt o Win.": "Include Ctrl, Alt or Win.",
    "Espacio": "Space",
    # Ajustes: posición
    "Posición del pop-up": "Pop-up position",
    "Arriba a la izquierda": "Top left",
    "Arriba al centro": "Top center",
    "Arriba a la derecha": "Top right",
    "Al centro a la izquierda": "Middle left",
    "En medio de la pantalla": "Middle of the screen",
    "Al centro a la derecha": "Middle right",
    "Abajo a la izquierda": "Bottom left",
    "Abajo al centro": "Bottom center",
    "Abajo a la derecha": "Bottom right",
    "Lugar propio": "Custom spot",
    "El pop-up entra desde ese borde. También puedes arrastrarlo a cualquier lugar.":
        "The pop-up enters from that edge. You can also drag it anywhere.",
    # Ajustes: animación
    "Animación": "Animation",
    "Cordillera": "Ridge",
    "Rebote": "Bounce",
    "Despliegue": "Unfold",
    "Deslizar": "Slide",
    "Aparecer": "Fade",
    "Sin animación": "None",
    "Velocidad": "Speed",
    "Velocidad de la animación": "Animation speed",
    "Windows tiene desactivados los efectos de animación, así que no verás movimiento.":
        "Animation effects are turned off in Windows, so you won't see any motion.",
    # Ajustes: inicio y salida
    "Abrir WallChanger al iniciar Windows": "Open WallChanger when Windows starts",
    "Se abrirá al iniciar Windows.": "It will open when Windows starts.",
    "Ya no se abrirá al iniciar Windows.": "It will no longer open when Windows starts.",
    "No se pudo cambiar el inicio con Windows: {error}":
        "Couldn't change the Windows startup setting: {error}",
    "No se guardaron los ajustes.": "Your settings weren't saved.",
    "Puedes cerrar esta ventana. WallChanger sigue activo junto al reloj.":
        "You can close this window. WallChanger keeps running next to the clock.",
}

_current = "es"


def windows_language():
    """Español si Windows está en español; inglés en cualquier otro caso."""
    primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
    return "es" if primary == SPANISH else "en"


def set_language(choice):
    """`choice` es "es", "en" o None para usar el idioma de Windows."""
    global _current
    _current = choice or windows_language()


def language():
    return _current


def tr(text, **values):
    if _current == "en":
        text = ENGLISH[text]
    return text.format(**values) if values else text
