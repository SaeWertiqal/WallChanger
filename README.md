<p align="center"><img src="assets/icon.png" width="112" alt="WallChanger logo"></p>
<h1 align="center">WallChanger</h1>
<p align="center">Change your Windows wallpaper with a shortcut, without opening Settings.</p>
<p align="center"><a href="https://github.com/SaeWertiqal/WallChanger/releases/latest"><b>Download WallChanger.exe</b></a></p>
<p align="center">English | <a href="README.es.md">Español</a></p>
<p align="center"><a href="https://github.com/SaeWertiqal/WallChanger/actions/workflows/compilar.yml"><img src="https://github.com/SaeWertiqal/WallChanger/actions/workflows/compilar.yml/badge.svg?branch=main" alt="Build status"></a></p>

![WallChanger opens with Ctrl+Alt+W, moves through a mountain of wallpapers and changes the desktop with Enter](docs/imagenes/cordillera.gif)

## How to use it

1. Download `WallChanger.exe` and open it. There is nothing to install.
2. Allow it to create your wallpaper folder (`Pictures\WallChanger`) or choose another one.
3. Save your PNG or JPG images there. WallChanger finds them on its own.
4. Press `Ctrl+Alt+W` and choose.

| Action | Keyboard | Mouse |
|---|---|---|
| Open or close | `Ctrl+Alt+W` | Click the icon next to the clock |
| Browse | `←` `→`, `Home`, `End` | Wheel |
| Use a wallpaper | `Enter` | Click the image |
| Close | `Esc` | Click outside |
| Move the pop-up | | Drag it |

### Windows shows a warning when you open it

The `.exe` has no digital signature, which is a paid certificate, so Windows may show
"Windows protected your PC". If you downloaded it from this repository, click **More info**
and then **Run anyway**. You can also compare the file with the SHA-256 published with each
release:

```powershell
Get-FileHash .\WallChanger.exe
```

Or, if you prefer, [run it from source](#run-from-source).

### Check that it comes from this code

Every version after 1.1.0 is built by GitHub from the public source, not on someone's
computer. You can [watch each build](https://github.com/SaeWertiqal/WallChanger/actions/workflows/compilar.yml),
and with [GitHub CLI](https://cli.github.com) confirm that your file came from one:

```powershell
gh attestation verify .\WallChanger.exe --repo SaeWertiqal/WallChanger
```

## Make it yours

<img src="docs/imagenes/ajustes.png" width="380" alt="Settings window" align="right">

- **Keyboard shortcut:** any you like, with Ctrl, Alt or Win, or F1 to F12.
- **Position:** nine spots, or drag the pop-up anywhere.
- **Animation:** Ridge, Bounce, Unfold, Slide, Fade or none.
- **Speed:** from 0.25× to 3×.
- **Start with Windows:** off unless you turn it on, on the first screen or in Settings.
- **Language:** English or Spanish. It starts in your Windows language, or in English if
  that isn't Spanish; change it with ES / EN.

Open the settings with the gear in the pop-up, or by right-clicking the icon next to the
clock.
<br clear="right">

## Privacy

- It doesn't connect to the internet, show ads or collect data.
- It only reads the images in the folder you choose. It never changes or deletes them.
- Your settings are stored in `.wallchanger\config.json`, in your user folder.
- If you turn on starting with Windows, it adds a `WallChanger` entry to the registry, in
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.

**To uninstall it:** turn off starting with Windows in Settings, choose *Quit WallChanger*,
then delete the `.exe` and the `.wallchanger` folder. Your images stay.

## Troubleshooting

- **I can't see the icon:** it's behind the `^` arrow on the taskbar. Drag it out to pin it.
- **The shortcut does nothing:** another program may be using it. Change it in Settings.
- **An image says "Can't be read":** the file is damaged or isn't a PNG or JPG.
- **I moved the `.exe` and it no longer starts with Windows:** tick the box in Settings again.

Tested on Windows 11 with one screen at 100% scaling. If something goes wrong with several
monitors or a scaled display, [let us know](https://github.com/SaeWertiqal/WallChanger/issues).

## Run from source

You need 64-bit Windows and Python 3.10 or later.

```powershell
git clone https://github.com/SaeWertiqal/WallChanger.git
cd WallChanger
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python Mainpy.py
```

To build the `.exe` or contribute, read [CONTRIBUTING.md](CONTRIBUTING.md) (in Spanish;
issues and pull requests in English are welcome). See also the
[changelog](CHANGELOG.md) and the [design notes](docs/cordillera.md), both in Spanish.

## License

Open source under the [MIT License](LICENSE). The `.exe` includes Python and Qt, which have
[their own licenses](licenses/README.md).
