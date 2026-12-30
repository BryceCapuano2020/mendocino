import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ["MAP"] = "mendocino"
sys.path[:0] = [str(HERE), str(HERE / "base")]

from shapely.geometry import LineString, box, mapping

import build
from firedata import distinct, nifc
from geo import Corridor
from sea import sea_from
from match import Index, split


class Areas(unittest.TestCase):
    def test_an_area_with_no_forest_roads_keeps_its_other_roads_whole(self):
        line = LineString([(0, 0), (500, 0)])
        pieces = split(line, "12", Index([], []))
        self.assertEqual([label for label, _ in pieces], [-1])
        self.assertAlmostEqual(pieces[0][1].length, 500)
        self.assertEqual(sum(p.length for p in Corridor([], 20).outside(line)), 500)

    def test_a_fire_listed_twice_is_drawn_once(self):
        fire = lambda name, acres: dict(name=name, year=2013, acres=acres, cause=None, complex=None)
        square, inside, far = (mapping(box(*b)) for b in ((0, 0, 2, 2), (0, 0, 1, 1), (9, 9, 10, 10)))
        kept = list(distinct([(fire("BLACK", 10), inside), (fire("BLACK", 40), square), (fire("BLACK", 5), far), (fire(None, 3), inside), (fire(None, 3), inside)]))
        self.assertEqual([f["acres"] for f, _ in kept], [40, 5, 3, 3])

    def test_the_sea_lies_to_the_right_of_the_coastline(self):
        area = box(0, 0, 10, 10)
        coast = LineString([(4, 12), (4, -2)])
        island = LineString([(1, 5), (2, 5), (2, 6), (1, 6), (1, 5)])
        self.assertAlmostEqual(sea_from([coast], area).area, 40)
        self.assertAlmostEqual(sea_from([coast, island], area).area, 39)
        self.assertEqual(sea_from([], area).area, 0)

    def test_a_missing_name_or_year_stays_missing(self):
        read = nifc({"INCIDENT": "Unknown", "FIRE_YEAR_INT": 0, "GIS_ACRES": None})
        self.assertEqual((read["name"], read["year"]), (None, None))


class Builds(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root, build.ROOT = build.ROOT, Path(self.folder.name)
        (build.raw("a") / "out").mkdir(parents=True)
        (build.home("a") / "tiles").mkdir(parents=True)
        self.settings = {"area": [0, 0, 1, 1], "fires": "nifc", "forests": [], "rules": [], "layers": ["base", "fires", "land"]}

    def tearDown(self):
        build.ROOT = self.root
        self.folder.cleanup()

    def test_a_changed_area_never_reuses_old_downloads(self):
        build.keep_downloads_for("a", "base", self.settings)
        old = build.raw("a") / "base/old.json"
        old.write_text("{}")
        build.keep_downloads_for("a", "base", self.settings)
        self.assertTrue(old.exists())
        build.keep_downloads_for("a", "base", {**self.settings, "area": [0, 0, 2, 1]})
        self.assertFalse(old.exists())
        self.assertTrue((build.raw("a") / "base-before-1/old.json").exists())
        build.keep_downloads_for("a", "base", {**self.settings, "area": [0, 0, 2, 1], "fires": "calfire"})
        self.assertTrue((build.raw("a") / "base-before-2").exists())

    def test_an_incomplete_step_publishes_nothing(self):
        (build.raw("a") / "out/base.pmtiles").write_text("new")
        (build.raw("a") / "out/peaks.json").write_text("{}")
        with self.assertRaises(SystemExit):
            build.publish("a", "base", self.settings)
        self.assertFalse((build.home("a") / "tiles/base.pmtiles").exists())

    def test_new_downloads_make_the_layers_built_on_them_stale(self):
        before = build.inputs("a", "land", self.settings)
        build.record("a", "base data", "changed")
        self.assertNotEqual(build.inputs("a", "land", self.settings), before)


if __name__ == "__main__":
    unittest.main()
