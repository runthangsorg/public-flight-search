"""July planner, 2026-12-07 brief: Beijing via an Amman stopover, no beach-only or bad-weather picks."""
import json
import unittest
from pathlib import Path
from unittest import mock

from public_flight_search import holidays as hol
from public_flight_search.holidays import (
    SUMMER_RESORT_CATALOG, STOPOVER_HUBS, STOPOVER_WANTED_HUBS, filter_resorts,
)

ROOT = Path(__file__).resolve().parents[1]
JULY = json.loads((ROOT / "examples" / "july_holiday_config.json").read_text(encoding="utf-8"))
KEYS = [d["key"] for d in JULY["destinations"]]

REMOVED = {
    # far beach-only or little to explore (Diani, Mauritius, Seychelles and Koh Samui were kept:
    # they have sights or are not far)
    "lombok", "koh_phangan", "gili_islands", "okinawa",
    # bad July weather (hurricane or sargassum, cold wet winter)
    "riviera_maya", "cape_town",
}


class JulyListTests(unittest.TestCase):
    def test_removed_destinations_are_gone_from_the_july_config(self):
        self.assertFalse(REMOVED & set(KEYS))

    def test_beijing_is_in_and_routes_through_amman(self):
        dest = next(d for d in JULY["destinations"] if d["key"] == "beijing")
        self.assertEqual(dest["airports"], ["PEK"])
        self.assertFalse(dest["nonstop_from_london"])
        self.assertIn("Amman", dest["flight_hours_source"])
        self.assertEqual(hol.HOLIDAY_AIRPORTS["beijing"], "PEK")


class AmmanHubTests(unittest.TestCase):
    def test_amman_is_a_two_night_stopover_hub_priced_as_an_estimate(self):
        hub = STOPOVER_HUBS["AMM"]
        self.assertEqual(hub["nights_each_way"], 2)
        self.assertEqual(hub["hotel"]["confidence"], "estimate")
        self.assertIn("AMM", STOPOVER_WANTED_HUBS)


class BeachOptionalInJulyTests(unittest.TestCase):
    def test_a_beachless_resort_is_not_dropped_in_july_but_still_is_in_december(self):
        # A one-unit entry with no beach, so only the beach gate decides.
        arch = {"suite_type": "Two-bedroom suite", "suite_nightly_gbp": 0.0,
                "suite_peak_nightly_gbp": 0.0, "beach_walkable": False,
                "pool_heated_c": 30, "tripadvisor": None, "nonstop_from": ()}
        resort = dict(SUMMER_RESORT_CATALOG["beijing"][0])
        with mock.patch.dict(hol.SUITE_ARCHITECTURE, {resort["name"]: arch}):
            _, dropped_july = filter_resorts([resort], is_summer=True)
            _, dropped_dec = filter_resorts([resort], is_summer=False)
        self.assertFalse([w for _, w in dropped_july if "beach" in w])
        self.assertTrue([w for _, w in dropped_dec if "beach" in w])


if __name__ == "__main__":
    unittest.main()
