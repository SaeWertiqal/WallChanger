# Colaborar en WallChanger

Los errores y las ideas van en [Issues](https://github.com/SaeWertiqal/WallChanger/issues).
Para un error, di tu versión de Windows, cuántas pantallas usas, su ampliación y los pasos
para repetirlo.

## Preparar el proyecto

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python Mainpy.py
```

Cierra antes la copia que tengas abierta: solo puede haber una.

## Pruebas

```powershell
.venv\Scripts\python -m unittest
```

No cambian tu fondo ni tu inicio con Windows. Lo visual se revisa abriendo la app.

## Cómo está organizado

Los textos en inglés están en `textos.py` y el resto de la app en `Mainpy.py`, en cinco partes:

1. **Windows:** fondo de pantalla, atajo global e inicio automático.
2. **Imágenes:** lectura de la carpeta y miniaturas.
3. **Configuración:** ajustes guardados y su validación.
4. **Cordillera:** el pop-up. `SLOPE` define la forma y `entrance` las animaciones.
5. **App:** permiso, ajustes, icono junto al reloj y conexión de todo.

Para añadir una animación, ponla en `ANIMATIONS` y descríbela en `entrance`. Las pruebas
comprueban que empiece oculta y termine en su sitio.

Los textos nuevos se escriben en español dentro de `tr("…")` y se traducen en `ENGLISH`, en
`textos.py`. Las pruebas fallan si falta o sobra una traducción.

## Crear el .exe

```powershell
.venv\Scripts\pyinstaller --noconfirm WallChanger.spec
```

Queda en `dist\WallChanger.exe`. La versión sale de `__version__` en `Mainpy.py`.

## Enviar cambios

Haz un *fork*, crea una rama, añade pruebas si cambias la lógica y abre un *pull request*
que explique qué cambia para quien usa la app. Al enviarlo aceptas publicarlo con la
licencia MIT.
