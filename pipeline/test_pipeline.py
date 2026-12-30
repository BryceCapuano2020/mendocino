import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ["MAP"] = "mendocino"
sys.path[:0] = [str(HERE), str(HERE / "base")]

from shapely.geometry import LineString, box, mapping

from firedata import distinct, nifc
from geo import Corridor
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

    def test_a_missing_name_or_year_stays_missing(self):
        read = nifc({"INCIDENT": "Unknown", "FIRE_YEAR_INT": 0, "GIS_ACRES": None})
        self.assertEqual((read["name"], read["year"]), (None, None))


if __name__ == "__main__":
    unittest.main()
