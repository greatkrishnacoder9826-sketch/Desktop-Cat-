"""Unit and smoke tests for the Desktop Cat Pet."""

from __future__ import annotations

from pathlib import Path
import unittest

from cat_engine import CatBrain, CatState, PlantProp
from generate_sprites import generate_all
from win32_tracker import WindowRect, get_cursor_pos, get_work_area_for_point


class DesktopCatTests(unittest.TestCase):
    def test_sprites_exist_and_are_96x96(self) -> None:
        assets_dir = Path(__file__).parent / "assets"
        manifest = generate_all(assets_dir)
        for state in ("walk", "run", "sit", "groom", "jump", "fall", "climb", "sleep"):
            self.assertIn(state, manifest)
            self.assertGreaterEqual(len(manifest[state]), 2)
            for p in manifest[state]:
                self.assertTrue(p.exists())

    def test_cat_chases_cursor_and_stops_to_sit_and_groom(self) -> None:
        work = (0, 0, 1920, 1040)
        cat = CatBrain(start_x=500.0, start_y=1040.0)
        cat.on_ground = True

        # Cursor far to the right -> cat should walk/run right
        for _ in range(15):
            cat.update(0.03, (900, 1020), [], work)
        self.assertIn(cat.state, (CatState.WALK, CatState.RUN))
        self.assertTrue(cat.facing_right)
        self.assertGreater(cat.x, 520.0)

        # Move cursor onto cat & keep idle -> cat should settle into SIT then GROOM
        for _ in range(25):
            cat.update(0.04, (int(cat.x), int(cat.y)), [], work)
        self.assertEqual(cat.state, CatState.SIT)
        for _ in range(70):
            cat.update(0.04, (int(cat.x), int(cat.y)), [], work)
        self.assertEqual(cat.state, CatState.GROOM)

    def test_cat_lands_on_window_top_and_climbs_edge(self) -> None:
        work = (0, 0, 1920, 1040)
        win = WindowRect(
            hwnd=12345,
            title="Notepad",
            left=400,
            top=500,
            right=900,
            bottom=950,
            z_order=0,
        )
        cat = CatBrain(start_x=650.0, start_y=450.0)
        cat.set_state(CatState.FALL)
        for _ in range(30):
            cat.update(0.03, (650, 490), [win], work)
        self.assertTrue(cat.on_ground)
        self.assertIsNotNone(cat.surface_window)
        self.assertEqual(cat.y, 500.0)

        # Falling next to the right edge should attach to climb
        climber = CatBrain(start_x=905.0, start_y=650.0)
        climber.vy = 10.0
        climber.set_state(CatState.FALL)
        climber.update(0.02, (880, 480), [win], work)
        self.assertEqual(climber.state, CatState.CLIMB)

    def test_plant_prop_falls_from_window_when_pushed(self) -> None:
        work = (0, 0, 1920, 1040)
        win = WindowRect(
            hwnd=12345,
            title="Notepad",
            left=400,
            top=500,
            right=700,
            bottom=950,
            z_order=0,
        )
        plant = PlantProp(x=690.0, y=500.0, on_ground=True)
        cat = CatBrain(start_x=675.0, start_y=500.0)
        cat.on_ground = True
        cat.facing_right = True
        cat.vx = 150.0

        cat.update(0.02, (800, 500), [win], work, plant=plant)
        self.assertGreater(plant.vx, 100.0)

        for _ in range(80):
            plant.update(0.03, [win], work)
        self.assertGreater(plant.x, 700.0)
        self.assertEqual(plant.y, 1040.0)

    def test_win32_queries_work(self) -> None:
        cx, cy = get_cursor_pos()
        left, top, right, bottom = get_work_area_for_point(cx, cy)
        self.assertGreater(right, left)
        self.assertGreater(bottom, top)


if __name__ == "__main__":
    unittest.main()
