<p align="center"><img src="assets/icon.png" width="112" alt="Logo de WallChanger"></p>
<h1 align="center">WallChanger</h1>
<p align="center">Cambia tu fondo de pantalla en Windows con un atajo, sin abrir la configuración.</p>
<p align="center"><a href="https://github.com/SaeWertiqal/WallChanger/releases/latest"><b>Descargar WallChanger.exe</b></a></p>
<p align="center"><a href="README.md">English</a> | Español</p>
<p align="center"><a href="https://github.com/SaeWertiqal/WallChanger/actions/workflows/compilar.yml"><img src="https://github.com/SaeWertiqal/WallChanger/actions/workflows/compilar.yml/badge.svg?branch=main" alt="Estado de la compilación"></a></p>

![WallChanger se abre con Ctrl+Alt+W, recorre una montaña de fondos y cambia el escritorio con Enter](docs/imagenes/cordillera.es.gif)

## Cómo se usa

1. Descarga `WallChanger.exe` y ábrelo. No hay que instalar nada.
2. Da permiso para crear tu carpeta de fondos (`Imágenes\WallChanger`) o elige otra.
3. Guarda ahí tus imágenes PNG o JPG. WallChanger las detecta solo.
4. Pulsa `Ctrl+Alt+W` y elige.

| Acción | Teclado | Mouse |
|---|---|---|
| Abrir o cerrar | `Ctrl+Alt+W` | Clic en el icono junto al reloj |
| Recorrer | `←` `→`, `Inicio`, `Fin` | Rueda |
| Usar un fondo | `Enter` | Clic en la imagen |
| Cerrar | `Esc` | Clic fuera |
| Mover el pop-up | | Arrastrarlo |

### Windows muestra un aviso al abrirlo

El `.exe` no tiene firma digital, que es un certificado de pago, así que Windows puede
mostrar «Windows protegió su PC». Si lo descargaste de este repositorio, pulsa
**Más información** y luego **Ejecutar de todas formas**. También puedes comparar el
archivo con el SHA-256 publicado en cada versión:

```powershell
Get-FileHash .\WallChanger.exe
```

O, si lo prefieres, [ejecútalo desde el código](#ejecutar-desde-el-código).

### Comprueba que sale de este código

GitHub crea todas las versiones posteriores a la 1.1.0 desde el código público, no desde el
ordenador de nadie. Puedes [ver cada compilación](https://github.com/SaeWertiqal/WallChanger/actions/workflows/compilar.yml)
y, con [GitHub CLI](https://cli.github.com), confirmar que tu archivo salió de una:

```powershell
gh attestation verify .\WallChanger.exe --repo SaeWertiqal/WallChanger
```

## Personalización

<img src="docs/imagenes/ajustes.es.png" width="380" alt="Ventana de ajustes" align="right">

- **Atajo de teclado:** el que quieras, con Ctrl, Alt o Win, o de F1 a F12.
- **Posición:** nueve lugares, o arrastra el pop-up a cualquier sitio.
- **Animación:** Cordillera, Rebote, Despliegue, Deslizar, Aparecer o ninguna.
- **Velocidad:** de 0,25× a 3×.
- **Inicio con Windows:** apagado salvo que lo actives, al empezar o en Ajustes.
- **Idioma:** español o inglés. Empieza en el de Windows; cámbialo con ES / EN.

Abre los ajustes con el engranaje del pop-up o con clic derecho en el icono junto al reloj.
<br clear="right">

## Privacidad

- No se conecta a internet, no tiene anuncios y no recoge datos.
- Solo lee las imágenes de la carpeta que elijas. No las modifica ni las borra.
- Guarda tus ajustes en `.wallchanger\config.json`, en tu carpeta de usuario.
- Si activas el inicio con Windows, añade una entrada `WallChanger` al registro, en
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.

**Para desinstalarlo:** desactiva el inicio con Windows en Ajustes, elige *Salir de
WallChanger* y borra el `.exe` y la carpeta `.wallchanger`. Tus imágenes se quedan.

## Problemas frecuentes

- **No veo el icono:** está en la flecha `^` de la barra de tareas. Arrástralo fuera para
  fijarlo.
- **El atajo no abre nada:** otro programa puede estar usándolo. Cámbialo en Ajustes.
- **Una imagen dice «No se puede leer»:** el archivo está dañado o no es PNG o JPG.
- **Moví el `.exe` y ya no arranca con Windows:** vuelve a marcar la casilla en Ajustes.

Probado en Windows 11 con una pantalla al 100 %. Si algo falla con varios monitores o con
la pantalla ampliada, [cuéntalo aquí](https://github.com/SaeWertiqal/WallChanger/issues).

## Ejecutar desde el código

Necesitas Windows de 64 bits y Python 3.10 o superior.

```powershell
git clone https://github.com/SaeWertiqal/WallChanger.git
cd WallChanger
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python Mainpy.py
```

Para crear el `.exe` o colaborar, lee [CONTRIBUTING.md](CONTRIBUTING.md). Las decisiones de
diseño están en [docs/cordillera.md](docs/cordillera.md) y los cambios en
[CHANGELOG.md](CHANGELOG.md).

## Licencia

Código abierto con [licencia MIT](LICENSE). El `.exe` incluye Python y Qt, que tienen
[sus propias licencias](licenses/README.md).
