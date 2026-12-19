#!/usr/bin/env python3
"""Check that the preferred animation selector covers the shipped DONNY scenes."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANAGER = ROOT / "applications/services/desktop/animations/animation_manager.c"
MANIFEST = ROOT / "assets/dolphin/external/manifest.txt"
LEVELUP = {"Levelup1_128x64", "Levelup2_128x64"}


class DonnyAnimationSelectionTest(unittest.TestCase):
    def test_all_shipped_donny_animations_are_preferred(self):
        source = MANAGER.read_text(encoding="utf-8")
        function = re.search(
            r"static bool animation_manager_is_donny_animation\([^}]+\}", source
        )
        self.assertIsNotNone(function)
        prefixes = re.findall(r'strncmp\(info->name, "([^"]+)",\s*(\d+)\)', function.group())
        self.assertTrue(prefixes)
        for prefix, length in prefixes:
            self.assertEqual(len(prefix), int(length))
        names = re.findall(r"^Name: ([^\r\n]+)$", MANIFEST.read_text(encoding="utf-8"), re.M)
        names = [name for name in names if name not in LEVELUP]
        self.assertEqual(len(names), 15)
        self.assertEqual(len(set(names)), 15)
        for name in names:
            with self.subTest(animation=name):
                self.assertTrue(any(name.startswith(prefix) for prefix, _ in prefixes))
        self.assertFalse(any("L1_Sleep_128x64".startswith(prefix) for prefix, _ in prefixes))

    def test_only_default_collection_is_shipped(self):
        names = set(re.findall(r"^Name: ([^\r\n]+)$", MANIFEST.read_text(), re.M))
        folders = {p.name for p in MANIFEST.parent.iterdir() if p.is_dir()}
        self.assertEqual(folders, names)
        # Level-up scenes are packed through the manifest but played by name, outside the rotation.
        self.assertLessEqual(LEVELUP, folders)
        folders -= LEVELUP
        self.assertTrue(all(name.startswith('DB_') for name in folders))

    def test_default_frames_and_fallback_exist(self):
        for meta in (ROOT/'assets/dolphin').rglob('meta.txt'):
            with self.subTest(animation=meta.parent.name):
                fields = dict(line.split(': ', 1) for line in meta.read_text().splitlines()
                              if ': ' in line and not line.startswith('#'))
                for frame in fields['Frames order'].split():
                    self.assertTrue((meta.parent/f'frame_{int(frame)}.png').is_file())
        manager = MANAGER.read_text()
        name = re.search(r'#define HARDCODED_ANIMATION_NAME\s+"([^"]+)"', manager)[1]
        self.assertTrue(name.startswith('DB_'))
        self.assertTrue((ROOT/'assets/dolphin/internal'/name/'meta.txt').is_file())


if __name__ == "__main__":
    unittest.main()
