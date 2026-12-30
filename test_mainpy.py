"""Pruebas de la lógica. Ejecutar: .venv\\Scripts\\python -m unittest"""

import ast
import tempfile
import unittest
import winreg
from pathlib import Path
from string import Formatter
from unittest import mock

from PySide6.QtGui import QImage

import Mainpy as app
import textos


class HotkeyTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(app.parse_hotkey("Ctrl+Alt+W"), (0x0003, 0x57))
        self.assertEqual(app.parse_hotkey("F9"), (0, 0x78))
        self.assertEqual(app.parse_hotkey("Win+Shift+Espacio"), (0x000C, 0x20))

    def test_rejects_keys_that_would_block_typing(self):
        for text in ("W", "F", "Shift+W", "Ctrl+?", "", "Hyper+W"):
            with self.subTest(text), self.assertRaises(ValueError):
                app.parse_hotkey(text)

    def test_listener_reports_a_taken_shortcut_and_releases_it(self):
        first, second = (app.HotkeyListener(lambda: None) for _ in range(2))
        self.addCleanup(first.stop)
        self.addCleanup(second.stop)
        self.assertTrue(first.start("Ctrl+Alt+Shift+F11"))
        self.assertFalse(second.start("Ctrl+Alt+Shift+F11"))
        first.stop()
        self.assertTrue(second.start("Ctrl+Alt+Shift+F11"))


class FileTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def test_scan_only_finds_png_and_jpg(self):
        for name in ("b.PNG", "a.jpg", "c.jpeg", "notas.txt", "d.png.crdownload"):
            (self.folder / name).write_bytes(b"x")
        (self.folder / "carpeta.png").mkdir()
        names = [Path(image[0]).name for image in app.scan_folder(self.folder)]
        self.assertEqual(names, ["a.jpg", "b.PNG", "c.jpeg"])

    def test_scan_notices_a_replaced_file(self):
        (self.folder / "a.png").write_bytes(b"x")
        before = app.scan_folder(self.folder)
        (self.folder / "a.png").write_bytes(b"otro")
        self.assertNotEqual(before, app.scan_folder(self.folder))

    def test_thumbnail_covers_the_box_without_distortion(self):
        source = self.folder / "alta.png"
        picture = QImage(400, 900, QImage.Format.Format_RGB32)
        picture.fill(0xFFFF0000)
        picture.save(str(source))
        small = app.load_thumbnail(source, 100)
        self.assertEqual((small.width(), small.height()), (100, 225))
        self.assertEqual(small.pixelColor(50, 100).name(), "#ff0000")

    def test_broken_image_gives_a_null_thumbnail(self):
        broken = self.folder / "mala.jpg"
        broken.write_bytes(b"esto no es una imagen")
        self.assertTrue(app.load_thumbnail(broken, 100).isNull())

    def test_config_round_trip_and_damaged_file(self):
        original = app.CONFIG_PATH
        self.addCleanup(setattr, app, "CONFIG_PATH", original)
        app.CONFIG_PATH = self.folder / "ajustes" / "config.json"
        self.assertEqual(app.load_config(), app.DEFAULT_CONFIG)
        saved = {"folder": "C:\\Imágenes", "hotkey": "Ctrl+Alt+F", "position": [0.2, 0.8],
                 "animation": "rebote", "speed": 1.5, "language": "en"}
        app.save_config(saved)
        self.assertEqual(app.load_config(), saved)
        for damaged in ("{", "[]", '{"position": 3}', '{"hotkey": null}'):
            app.CONFIG_PATH.write_text(damaged, encoding="utf-8")
            self.assertEqual(app.load_config(), app.DEFAULT_CONFIG)


    def test_one_damaged_setting_does_not_reset_the_others(self):
        original = app.CONFIG_PATH
        self.addCleanup(setattr, app, "CONFIG_PATH", original)
        app.CONFIG_PATH = self.folder / "config.json"
        app.CONFIG_PATH.write_text(
            '{"folder": "C:/F", "animation": "girar", "speed": 99, "hotkey": "Ctrl+Alt+F"}')
        config = app.load_config()
        self.assertEqual((config["folder"], config["hotkey"]), ("C:/F", "Ctrl+Alt+F"))
        self.assertEqual((config["animation"], config["speed"]), ("cordillera", 3.0))


class StartupTests(unittest.TestCase):
    """Usa una clave de registro de prueba, nunca la de inicio real."""

    def setUp(self):
        self.addCleanup(winreg.DeleteKey, winreg.HKEY_CURRENT_USER,
                        r"Software\WallChangerPruebas")
        for name in ("RUN_KEY", "APPROVED_KEY"):
            key = rf"Software\WallChangerPruebas\{name}"
            self.addCleanup(setattr, app, name, getattr(app, name))
            self.addCleanup(winreg.DeleteKey, winreg.HKEY_CURRENT_USER, key)
            winreg.CreateKey(winreg.HKEY_CURRENT_USER, key).Close()
            setattr(app, name, key)

    def test_turning_it_on_and_off(self):
        self.assertFalse(app.starts_with_windows())
        app.set_start_with_windows(True)
        self.assertTrue(app.starts_with_windows())
        app.set_start_with_windows(False)
        app.set_start_with_windows(False)
        self.assertFalse(app.starts_with_windows())

    def test_command_for_source_and_exe(self):
        self.assertIn("pythonw.exe", app.startup_command())
        with mock.patch.object(app.sys, "frozen", True, create=True), \
                mock.patch.object(app.sys, "executable", r"C:\Apps\WallChanger.exe"):
            self.assertEqual(app.startup_command(), r'"C:\Apps\WallChanger.exe" --inicio')

    def test_respects_task_manager(self):
        app.set_start_with_windows(True)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, app.APPROVED_KEY) as key:
            winreg.SetValueEx(key, app.APP_NAME, 0, winreg.REG_BINARY, b"\3" + bytes(11))
        self.assertFalse(app.starts_with_windows())
        app.set_start_with_windows(True)
        self.assertTrue(app.starts_with_windows())


class LanguageTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(textos.set_language, textos.language())

    def texts_in_code(self):
        """Todo lo que la app pasa por tr(), más los nombres guardados en tablas."""
        tree = ast.parse(Path(app.__file__).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "tr":
                if isinstance(node.args[0], ast.Constant):
                    yield node.args[0].value
        yield from app.ANIMATIONS.values()
        yield from app.POSITIONS
        yield from (app.RUNNING_NOTE, app.TAKEN_NOTE)

    def test_every_text_is_translated_and_none_is_left_over(self):
        self.assertEqual(set(self.texts_in_code()), set(textos.ENGLISH))

    def test_translations_keep_the_same_data(self):
        def fields(text):
            return sorted(part[1] for part in Formatter().parse(text) if part[1])
        for spanish, english in textos.ENGLISH.items():
            self.assertEqual(fields(spanish), fields(english), spanish)

    def test_language_follows_windows_unless_chosen(self):
        for windows, expected in ((0x0C0A, "es"), (0x080A, "es"), (0x0409, "en"),
                                  (0x0407, "en")):
            with mock.patch.object(textos.ctypes, "windll") as windll:
                windll.kernel32.GetUserDefaultUILanguage.return_value = windows
                textos.set_language(None)
                self.assertEqual(textos.language(), expected)
                textos.set_language("es")
                self.assertEqual(textos.tr("Ajustes"), "Ajustes")

    def test_numbers_and_shortcuts_read_naturally(self):
        textos.set_language("en")
        self.assertEqual(app.speed_text(1.25), "1.25×")
        self.assertEqual(app.hotkey_text("Ctrl+Espacio"), "Ctrl+Space")
        textos.set_language("es")
        self.assertEqual(app.speed_text(1.25), "1,25×")


class LayoutTests(unittest.TestCase):
    def test_position_round_trip_on_second_monitor(self):
        area, size = (-1920, 0, 1920, 1040), (840, 178)
        corner = app.place_window([0.5, 1.0], area, size)
        self.assertEqual(corner, (-1380, 862))
        self.assertEqual(app.relative_position(corner, area, size), [0.5, 1.0])

    def test_mountain_keeps_even_gaps_while_it_moves(self):
        for shift in (0, 0.25, 0.5, 0.9):
            tiles = [app.slope_at(index - shift) for index in range(-2, 4)]
            for left, right in zip(tiles, tiles[1:]):
                gap = (right[0] - right[1] / 2) - (left[0] + left[1] / 2)
                if shift == 0:
                    self.assertAlmostEqual(gap, app.GAP)
                self.assertGreater(gap, 0)

    def test_peak_is_centered_and_far_images_vanish(self):
        self.assertEqual(app.slope_at(0), (0, 176, 116, 1))
        self.assertIsNone(app.slope_at(4))
        self.assertLess(app.slope_at(-3.5)[3], 1)

    def test_every_animation_starts_hidden_and_ends_in_place(self):
        for style in app.ANIMATIONS:
            for distance in range(4):
                with self.subTest(style=style, distance=distance):
                    self.assertAlmostEqual(app.entrance(style, 0, distance)[0], 0)
                    for value, end in zip(app.entrance(style, 1, distance), (1, 0, 1)):
                        self.assertAlmostEqual(value, end)

    def test_animations_really_differ(self):
        self.assertGreater(app.entrance("cordillera", 0.4, 0)[0],
                           app.entrance("cordillera", 0.4, 3)[0])
        self.assertLess(min(app.entrance("rebote", n / 50, 0)[1] for n in range(51)), 0)
        self.assertLess(app.entrance("despliegue", 0.2, 2)[2], 1)

    def test_popup_enters_from_the_chosen_edge(self):
        edges = [app.edge_at(value) for value in app.POSITIONS.values()]
        self.assertEqual(edges, [(0, -1)] * 3 + [(-1, 0), (0, 0), (1, 0)] + [(0, 1)] * 3)


if __name__ == "__main__":
    unittest.main()
