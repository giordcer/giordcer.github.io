#!/usr/bin/env python3
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import build  # noqa: E402


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        build.build()
        cls.site = ROOT / "_site"

    def read(self, rel: str) -> str:
        return (self.site / rel).read_text(encoding="utf-8")

    def test_home_and_resume(self) -> None:
        home = self.read("index.html")
        self.assertIn("I like to build things.", home)
        self.assertIn("/assets/GCResume-0626.pdf", home)
        self.assertTrue((self.site / "assets/GCResume-0626.pdf").is_file())

    def test_sidebar_order(self) -> None:
        home = self.read("index.html")
        coffee = home.find("/portfolio/coffee-grinder")
        whoop = home.find("/portfolio/whoop-frame")
        checkers = home.find("/portfolio/Checkers-Engine")
        tailsitter = home.find("/portfolio/Tailsitter-VTOL")
        dryer = home.find("/posts/Correlating-Filament-Dryer-Settings-to-Numerical-Values")
        krak = home.find("/posts/Krakwing-Build-Notes")
        sync = home.find("/posts/Sync-Obsidian-Data-Between-Platforms")
        sram = home.find("/posts/SRAM-Gx-T-Type-Pogo-Pin-Repair")
        self.assertTrue(0 < coffee < whoop < checkers < tailsitter < dryer < krak < sync < sram)
        self.assertIn("Portfolio", home)
        self.assertIn("Posts", home)

    def test_migrated_pages(self) -> None:
        pages = {
            "portfolio/coffee-grinder.html": "coffee grinder",
            "portfolio/whoop-frame.html": "whoop",
            "portfolio/Checkers-Engine.html": "cerutti-ai-final.pdf",
            "portfolio/Tailsitter-VTOL.html": "AZHqeh_pDvA",
            "posts/Correlating-Filament-Dryer-Settings-to-Numerical-Values.html": "Missing image: IMG_2908.jpeg",
            "posts/Krakwing-Build-Notes.html": "IMG_2843.jpeg",
            "posts/Sync-Obsidian-Data-Between-Platforms.html": "Remotely Save",
            "posts/SRAM-Gx-T-Type-Pogo-Pin-Repair.html": "Pogo Pin Sourcing",
        }
        for rel, needle in pages.items():
            self.assertIn(needle, self.read(rel), rel)

    def test_obsidian_links(self) -> None:
        sram = self.read("posts/SRAM-Gx-T-Type-Pogo-Pin-Repair.html")
        self.assertIn('href="/posts/SRAM-Gx-T-Type-Pogo-Pin-Repair#pogo-pin-sourcing"', sram)
        sync = self.read("posts/Sync-Obsidian-Data-Between-Platforms.html")
        self.assertIn("Set up rclone &amp; iCloud Drive on a Linux machine", sync)
        self.assertNotIn("[[Set up rclone", sync)
        krak = self.read("posts/Krakwing-Build-Notes.html")
        self.assertIn("Krakwing Build Instructions", krak)
        self.assertNotIn("[[Krakwing Build Instructions]]", krak)

    def test_unpublished_pdfs_and_pages(self) -> None:
        self.assertTrue((self.site / "assets/cerutti-ai-final.pdf").is_file())
        self.assertFalse((self.site / "assets/GCResume.pdf").exists())
        self.assertFalse((self.site / "assets/Cerutti_SpaceX_Presentation_0604.pdf").exists())
        self.assertFalse((self.site / "about.html").exists())
        self.assertFalse((self.site / ".obsidian").exists())
        home = self.read("index.html")
        self.assertNotIn("About", home)
        self.assertNotIn("2026-06-02", home)

    def test_spaced_image_and_404(self) -> None:
        sram = self.read("posts/SRAM-Gx-T-Type-Pogo-Pin-Repair.html")
        self.assertIn("IMG_3301%201.jpeg", sram)
        missing = self.read("404.html")
        self.assertIn("Page not found", missing)
        self.assertIn('"Helvetica Neue", Helvetica, Arial, sans-serif', self.read("site.css"))


if __name__ == "__main__":
    unittest.main()
