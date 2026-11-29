"""July 2027 package specs: five adults, two rooms, short legs, one budget cap.

The holiday is one party of five adults across thirteen itineraries. Three rules
decide whether a package is bookable, and these tests pin each of them plus the
catalogue that ships with the module.

* **Two rooms, never a suite.** Room 1 takes three adults (two plus an extra
  bed) and Room 2 takes two, at every hotel. A single suite that sleeps five is
  one unit and fails; a room of four adults fails on capacity.
* **Economy over 8 hours needs a two-night stopover.** Business is exempt: a
  nonstop of 11.5 hours in Business is fine. 8.0 hours exactly is not OVER
  eight hours, so it passes; 8.1 does not.
* **£25,000 whole-party ceiling** on Tanzania and South Africa only.

Synthetic packages are built by the helpers so each failure isolates one rule;
the catalogue is then swept as a whole, and every one of its packages must pass.
"""

from __future__ import annotations

import unittest

from public_flight_search.july_packages import (
    BUDGET_CAP_GBP,
    BUDGET_CAPPED_OPTIONS,
    BUSINESS,
    CABINS,
    CATALOGUE,
    CORE_OPTIONS,
    ECONOMY,
    MAX_ADULTS_PER_ROOM,
    MAX_ECONOMY_LEG_HOURS,
    OVER_EIGHT_HOURS_ERROR,
    PARTY_ADULTS,
    ROOMS_PER_BOOKING,
    STOPOVER_NIGHTS_REQUIRED,
    FlightLeg,
    HotelStay,
    PackageOption,
    StopoverDetail,
    catalogued,
    catalogued_errors,
    is_valid,
    options_summary,
    package,
    validate_package,
)


def stay(room_adults=(3, 2), nights=7, name="Test hotel") -> HotelStay:
    return HotelStay(name, "Somewhere", nights, tuple(room_adults), board="bed and breakfast", total_gbp=5_000.0)


def leg(hours, cabin=ECONOMY, stopover=None, origin="LHR", destination="JNB") -> FlightLeg:
    return FlightLeg(origin, destination, hours, cabin=cabin, stopover=stopover)


def two_nights(hub="DOH") -> StopoverDetail:
    return StopoverDetail(hub, 2)


def build(**overrides) -> PackageOption:
    """A package that passes every rule, so a test can break exactly one thing."""
    fields = dict(
        key="synthetic",
        label="Synthetic package",
        option="uzbekistan",          # uncapped, so a budget never muddies another rule
        cabin=ECONOMY,
        adults=PARTY_ADULTS,
        nights=7,
        legs=(leg(4.0), leg(4.0, origin="JNB", destination="LHR")),
        stays=(stay(),),
        total_gbp=10_000.0,
    )
    fields.update(overrides)
    return PackageOption(**fields)


def messages(pkg: PackageOption) -> str:
    return " | ".join(validate_package(pkg))


class PartyAndRoomTests(unittest.TestCase):
    """Rule 1: five adults in exactly two rooms, 3 + 2, at every hotel."""

    def test_five_adults_in_two_rooms_passes(self):
        self.assertEqual(validate_package(build()), [])

    def test_the_catalogued_room_shape_is_three_plus_two(self):
        self.assertEqual(stay().room_adults, (3, 2))
        self.assertEqual(stay().rooms, ROOMS_PER_BOOKING)
        self.assertEqual(stay().adults, PARTY_ADULTS)

    def test_one_suite_for_five_adults_fails(self):
        # One unit sleeping all five: exactly the luxury-suite shape the brief bans.
        errors = validate_package(build(stays=(stay((5,)),)))
        self.assertTrue(errors)
        self.assertIn("exactly 2 rooms", messages(build(stays=(stay((5,)),))))
        self.assertIn("1 (5)", messages(build(stays=(stay((5,)),))))

    def test_two_rooms_with_four_adults_in_one_of_them_fails(self):
        # Room 1 with four adults is a suite by another name: the cap is two plus an extra bed.
        errors = validate_package(build(stays=(stay((4, 1)),)))
        self.assertTrue(errors)
        self.assertIn(f"allowed 1-{MAX_ADULTS_PER_ROOM}", messages(build(stays=(stay((4, 1)),))))

    def test_three_rooms_fail(self):
        errors = validate_package(build(stays=(stay((2, 2, 1)),)))
        self.assertTrue(errors)
        self.assertIn("exactly 2 rooms", messages(build(stays=(stay((2, 2, 1)),))))

    def test_a_party_that_is_not_five_adults_fails(self):
        for adults in (4, 6, 0):
            with self.subTest(adults=adults):
                msg = messages(build(adults=adults, stays=(stay((2, 2)),)))
                self.assertIn(f"must be exactly {PARTY_ADULTS}", msg)

    def test_two_rooms_that_do_not_hold_the_whole_party_fail_the_party_check(self):
        # 2 + 2 rooms for a party of five: the rooms are right, the party figure is not.
        msg = messages(build(adults=4, stays=(stay((2, 2)),)))
        self.assertIn("must be exactly 5", msg)

    def test_a_zero_night_stay_fails(self):
        msg = messages(build(stays=(stay(nights=0),)))
        self.assertIn("is not a stay", msg)

    def test_a_package_with_no_stay_fails(self):
        msg = messages(build(stays=()))
        self.assertIn("no hotel stay", msg)


class StopoverRuleTests(unittest.TestCase):
    """Rule 2: an Economy leg over 8.0 h needs a two-night stopover at a hub."""

    def test_economy_leg_over_eight_hours_without_a_stopover_fails(self):
        msg = messages(build(legs=(leg(11.0), leg(11.5, origin="JNB", destination="LHR"))))
        self.assertIn(OVER_EIGHT_HOURS_ERROR, msg)
        self.assertIn("LHR-JNB", msg)
        self.assertIn("no stopover", msg)

    def test_economy_leg_over_eight_hours_with_a_two_night_stopover_passes(self):
        pkg = build(legs=(leg(6.75), leg(8.35, stopover=two_nights("DOH"))))

        self.assertEqual(validate_package(pkg), [])

    def test_economy_leg_over_eight_hours_with_one_night_at_the_hub_fails(self):
        # A single night is a long connection, not the two-night stopover the rule asks for.
        pkg = build(legs=(leg(8.35, stopover=StopoverDetail("DOH", 1)),))
        msg = messages(pkg)
        self.assertIn(OVER_EIGHT_HOURS_ERROR, msg)
        self.assertIn("1 night(s) at DOH", msg)

    def test_a_stopover_longer_than_two_nights_passes(self):
        pkg = build(legs=(leg(8.35, stopover=StopoverDetail("IST", 3)),))
        self.assertEqual(validate_package(pkg), [])

    def test_business_leg_over_eight_hours_passes_without_a_stopover(self):
        pkg = build(cabin=BUSINESS, legs=(leg(11.0, cabin=BUSINESS), leg(11.5, cabin=BUSINESS)))
        self.assertEqual(validate_package(pkg), [])

    def test_business_alone_is_not_enough_when_the_leg_itself_is_economy(self):
        # The rule is the LEG's cabin: an 8.35 h leg ticketed economy inside a
        # package whose long-haul sectors are Business still needs the stopover.
        pkg = build(cabin=BUSINESS, legs=(leg(8.35, cabin=ECONOMY), leg(8.35, cabin=ECONOMY)))
        self.assertIn(OVER_EIGHT_HOURS_ERROR, messages(pkg))

    def test_exactly_eight_hours_is_not_over_eight_hours(self):
        self.assertEqual(validate_package(build(legs=(leg(8.0),))), [])

    def test_eight_point_one_hours_without_a_stopover_fails(self):
        self.assertIn(OVER_EIGHT_HOURS_ERROR, messages(build(legs=(leg(8.1),))))

    def test_a_short_leg_with_a_short_connection_passes(self):
        # Short transit is fine: only legs over eight hours need the stopover.
        pkg = build(legs=(leg(4.0), leg(3.5, stopover=StopoverDetail("DOH", 1))))
        self.assertEqual(validate_package(pkg), [])

    def test_a_leg_with_no_flight_time_fails(self):
        self.assertIn("no flight time", messages(build(legs=(leg(0.0),))))

    def test_an_unknown_cabin_fails(self):
        self.assertIn("is not one of", messages(build(legs=(leg(4.0, cabin="PREMIUM_ECONOMY"),))))
        self.assertIn("is not one of", messages(build(cabin="LIEFLAT")))

    def test_a_package_with_no_legs_fails(self):
        self.assertIn("no flight legs", messages(build(legs=())))

    def test_the_constants_match_the_rules(self):
        self.assertEqual(MAX_ADULTS_PER_ROOM, 3)
        self.assertEqual(ROOMS_PER_BOOKING, 2)
        self.assertEqual(PARTY_ADULTS, 5)
        self.assertEqual(STOPOVER_NIGHTS_REQUIRED, 2)
        self.assertEqual(BUDGET_CAP_GBP, 25_000.0)
        self.assertEqual(BUDGET_CAPPED_OPTIONS, frozenset({"tanzania", "south_africa"}))
        self.assertEqual(CABINS, (ECONOMY, BUSINESS))


class BudgetTests(unittest.TestCase):
    """Rule 3: £25,000 whole-party ceiling, on Tanzania and South Africa only."""

    def test_tanzania_over_the_cap_fails(self):
        msg = messages(build(option="tanzania", total_gbp=26_000.0))
        self.assertIn("exceeds the £25,000 cap", msg)
        self.assertIn("tanzania", msg)

    def test_south_africa_over_the_cap_fails(self):
        msg = messages(build(option="south_africa", total_gbp=25_000.01))
        self.assertIn("exceeds the £25,000 cap", msg)
        self.assertIn("south africa", msg)

    def test_the_cap_includes_its_own_figure(self):
        for option in ("tanzania", "south_africa"):
            with self.subTest(option=option):
                self.assertEqual(validate_package(build(option=option, total_gbp=BUDGET_CAP_GBP)), [])

    def test_under_the_cap_passes(self):
        for total in (1.0, 12_400.0, 24_999.99):
            with self.subTest(total=total):
                self.assertEqual(validate_package(build(option="tanzania", total_gbp=total)), [])

    def test_the_uncapped_options_may_exceed_the_cap(self):
        for option in ("uzbekistan", "kazakhstan", "indonesia", "vietnam",
                       "thailand", "maldives"):
            with self.subTest(option=option):
                self.assertEqual(validate_package(build(option=option, total_gbp=40_000.0)), [])

    def test_a_package_with_no_price_fails(self):
        self.assertIn("is not a price", messages(build(total_gbp=0.0)))


TROPICAL = ("indonesia", "vietnam", "thailand", "maldives")

#: The brief's figures: flights + hotels is the whole-party total.
TROPICAL_FIGURES = {
    "indonesia": (4_600.0, 5_800.0, 10_400.0, [5, 9]),
    "vietnam": (3_700.0, 5_500.0, 9_200.0, [7, 7]),
    "thailand": (4_400.0, 5_800.0, 10_200.0, [14]),
    "maldives": (4_500.0, 11_300.0, 15_800.0, [14]),
}


class TropicalBeachTests(unittest.TestCase):
    """The four beach options: 14 nights, two rooms, Economy only, uncapped."""

    def test_each_tropical_option_has_one_economy_package_with_the_brief_figures(self):
        for option, (flights, hotels, total, nights) in TROPICAL_FIGURES.items():
            with self.subTest(option=option):
                self.assertIn(option, CORE_OPTIONS)
                self.assertEqual(len(catalogued(option=option)), 1)
                pkg = catalogued(option=option)[0]
                self.assertEqual(pkg.cabin, ECONOMY)
                self.assertEqual(pkg.total_gbp, total)
                self.assertEqual([stay.nights for stay in pkg.stays], nights)
                self.assertEqual(sum(stay.total_gbp for stay in pkg.stays), hotels)
                self.assertEqual(total - hotels, flights)
                self.assertEqual(pkg.total_nights, 14)
                self.assertFalse(pkg.budget_capped)
                self.assertEqual(validate_package(pkg), [])

    def test_every_tropical_stay_books_two_rooms_of_three_and_two(self):
        for option in TROPICAL:
            for one in catalogued(option=option)[0].stays:
                with self.subTest(option=option, stay=one.name):
                    self.assertEqual(one.rooms, ROOMS_PER_BOOKING)
                    self.assertEqual(one.room_adults, (3, 2))
                    self.assertEqual(one.adults, PARTY_ADULTS)

    def test_no_tropical_leg_is_over_eight_hours_in_economy(self):
        for option in TROPICAL:
            pkg = catalogued(option=option)[0]
            for one in pkg.legs:
                with self.subTest(option=option, leg=one.label):
                    self.assertEqual(one.cabin, ECONOMY)
                    self.assertLessEqual(one.duration_hours, MAX_ECONOMY_LEG_HOURS)
            self.assertEqual(pkg.stopovers, ())

    def test_the_long_haul_is_split_at_doha_and_singapore(self):
        indonesia = catalogued(option="indonesia")[0]
        self.assertEqual([one.destination for one in indonesia.legs],
                         ["DOH", "SIN", "DPS", "LOP", "DPS", "SIN", "DOH", "LHR"])
        for option, hub in (("vietnam", "SIN"), ("thailand", "BKK"), ("maldives", "DOH")):
            with self.subTest(option=option):
                self.assertIn(hub, {one.destination for one in catalogued(option=option)[0].legs})

    def test_a_tropical_package_is_still_held_to_the_room_and_leg_rules(self):
        # Uncapped, but the two-room shape and the eight-hour line still apply.
        suite = HotelStay("One villa for five", "Atoll", 14, (5,), board="all inclusive",
                          total_gbp=11_300.0)
        self.assertTrue(validate_package(build(option="maldives", stays=(suite,))))
        long_leg = leg(9.5, origin="LHR", destination="MLE")
        self.assertIn(OVER_EIGHT_HOURS_ERROR,
                      " | ".join(validate_package(build(option="maldives", legs=(long_leg,)))))


class RestoredDestinationTests(unittest.TestCase):
    """The owner's list restored: Switzerland twice, Japan, Kenya and Mauritius.

    These were dropped from the catalogue while the Turks and Caicos work landed;
    each is held to the same three rules as the eight options before it.
    """

    RESTORED = {
        "switzerland": (16, [5, 6, 5], 15_749.0, 715.0, 586.0),
        "swiss_alps": (16, [5, 6, 5], 16_335.0, 715.0, 2_367.0),
        "japan": (12, [5, 7], 27_378.0, 18_328.0, 2_050.0),
        "kenya": (13, [4, 9], 17_800.0, 6_900.0, 3_100.0),
        "mauritius": (9, [3, 6], 17_340.0, 6_300.0, 1_950.0),
    }

    def test_each_restored_option_is_one_package_whose_total_adds_up(self):
        for option, (nights, stay_nights, total, flights, extras) in self.RESTORED.items():
            with self.subTest(option=option):
                self.assertIn(option, CORE_OPTIONS)
                self.assertEqual(len(catalogued(option=option)), 1)
                pkg = catalogued(option=option)[0]
                self.assertEqual(pkg.nights, nights)
                self.assertEqual([one.nights for one in pkg.stays], stay_nights)
                self.assertEqual(sum(one.nights for one in pkg.stays), nights)
                self.assertEqual(pkg.extras_gbp, extras)
                self.assertEqual(sum(one.total_gbp for one in pkg.stays)
                                 + pkg.extras_gbp + flights, total)
                self.assertEqual(pkg.total_gbp, total)
                self.assertFalse(pkg.budget_capped)
                self.assertEqual(validate_package(pkg), [])
                self.assertEqual(pkg.adults, PARTY_ADULTS)
                self.assertTrue(all(one.room_adults == (3, 2) for one in pkg.stays))

    def test_switzerland_is_two_short_open_jaw_sectors_and_no_stopover(self):
        for option in ("switzerland", "swiss_alps"):
            with self.subTest(option=option):
                pkg = catalogued(option=option)[0]
                self.assertEqual([one.label for one in pkg.legs], ["LHR-ZRH", "VCE-LHR"])
                self.assertTrue(all(one.duration_hours <= 2.0 for one in pkg.legs))
                self.assertEqual(pkg.stopovers, ())
                self.assertIn("Venice", [one.place for one in pkg.stays])

    def test_japan_is_business_because_no_economy_routing_stays_under_eight_hours(self):
        pkg = catalogued(option="japan")[0]
        self.assertEqual(pkg.cabin, BUSINESS)
        over = [one for one in pkg.legs if one.duration_hours > MAX_ECONOMY_LEG_HOURS]
        self.assertEqual(len(over), 2, "one long sector out, one back")
        self.assertTrue(all(one.cabin == BUSINESS for one in over))
        self.assertEqual(pkg.stopovers, ())

    def test_kenya_and_mauritius_are_economy_with_no_sector_over_eight_hours(self):
        for option in ("kenya", "mauritius"):
            pkg = catalogued(option=option)[0]
            self.assertEqual(pkg.cabin, ECONOMY)
            for one in pkg.legs:
                with self.subTest(option=option, leg=one.label):
                    self.assertLessEqual(one.duration_hours, MAX_ECONOMY_LEG_HOURS)
        self.assertEqual(catalogued(option="kenya")[0].stopovers, ())
        self.assertEqual({s.hub for s in catalogued(option="mauritius")[0].stopovers}, {"ACC"})


class CatalogueTests(unittest.TestCase):
    """The fifteen catalogued packages: two safaris in both cabins, Japan in Business."""

    def test_the_catalogue_is_fifteen_packages_in_the_named_order(self):
        self.assertEqual(len(CATALOGUE), 15)
        self.assertEqual(
            [(p.option, p.cabin) for p in CATALOGUE],
            [
                ("tanzania", ECONOMY),
                ("tanzania", BUSINESS),
                ("south_africa", ECONOMY),
                ("south_africa", BUSINESS),
                ("uzbekistan", ECONOMY),
                ("kazakhstan", ECONOMY),
                ("indonesia", ECONOMY),
                ("vietnam", ECONOMY),
                ("thailand", ECONOMY),
                ("maldives", ECONOMY),
                ("switzerland", ECONOMY),
                ("swiss_alps", ECONOMY),
                ("japan", BUSINESS),
                ("kenya", ECONOMY),
                ("mauritius", ECONOMY),
            ],
        )
        self.assertEqual(CORE_OPTIONS, ("tanzania", "south_africa", "uzbekistan",
                                        "kazakhstan", "indonesia", "vietnam",
                                        "thailand", "maldives", "switzerland",
                                        "swiss_alps", "japan", "kenya", "mauritius"))

    def test_every_catalogued_package_passes_validation(self):
        failures = {key: errs for key, errs in catalogued_errors().items() if errs}
        self.assertEqual(failures, {}, f"catalogued packages that break the rules: {failures}")
        for pkg in CATALOGUE:
            with self.subTest(package=pkg.key):
                self.assertTrue(is_valid(pkg))

    def test_the_safari_packages_sit_inside_the_cap_and_the_rest_are_uncapped(self):
        self.assertEqual({p.option for p in CATALOGUE if p.budget_capped}, {"tanzania", "south_africa"})
        for pkg in CATALOGUE:
            with self.subTest(package=pkg.key):
                if pkg.budget_capped:
                    self.assertLessEqual(pkg.total_gbp, BUDGET_CAP_GBP)
                else:
                    self.assertFalse(pkg.budget_capped)

    def test_every_stay_books_two_rooms_for_the_whole_party(self):
        for pkg in CATALOGUE:
            for one in pkg.stays:
                with self.subTest(package=pkg.key, stay=one.name):
                    self.assertEqual(one.rooms, ROOMS_PER_BOOKING)
                    self.assertEqual(one.adults, PARTY_ADULTS)
                    self.assertEqual(one.room_adults, (3, 2))

    def test_no_economy_package_flies_a_leg_over_eight_hours(self):
        # The point of the stopovers: the splurge routes are all 8.0 h or less.
        for pkg in catalogued(cabin=ECONOMY):
            for one in pkg.legs:
                with self.subTest(package=pkg.key, leg=one.label):
                    self.assertLessEqual(one.duration_hours, 8.0)

    def test_the_long_economy_itineraries_stop_two_nights_at_one_hub_each_way(self):
        for pkg in (package("tanzania_economy"), package("south_africa_economy")):
            with self.subTest(package=pkg.key):
                stops = pkg.stopovers
                self.assertEqual(len(stops), 2, "one stopover out, one back")
                self.assertEqual(len({s.hub for s in stops}), 1)
                for one in stops:
                    self.assertGreaterEqual(one.nights, STOPOVER_NIGHTS_REQUIRED)
                self.assertEqual(pkg.stopover_nights, 4)

    def test_business_needs_no_stopover_so_none_is_booked(self):
        for pkg in (package("south_africa_business"), package("tanzania_business")):
            with self.subTest(package=pkg.key):
                self.assertEqual(pkg.stopovers, ())
        # ...and South Africa's Business itinerary is flown over eight hours,
        # which is exactly what Business is allowed to do.
        sa = package("south_africa_business")
        self.assertTrue(any(one.cabin == BUSINESS and one.duration_hours > 8.0 for one in sa.legs))

    def test_uzbekistan_is_the_direct_seven_and_a_quarter_hour_flight(self):
        pkg = package("uzbekistan_economy")
        long_legs = [one for one in pkg.legs if one.duration_hours > 6.0]
        self.assertEqual(len(long_legs), 2)
        for one in long_legs:
            with self.subTest(leg=one.label):
                self.assertEqual(one.duration_hours, 7.25)
                self.assertIsNone(one.stopover)
        self.assertEqual(pkg.stopovers, ())
        self.assertTrue(10 <= pkg.total_nights <= 12)

    def test_kazakhstan_flies_via_istanbul_with_short_legs(self):
        for pkg in catalogued(option="kazakhstan"):
            with self.subTest(package=pkg.key):
                self.assertIn("IST", {one.origin for one in pkg.legs})
                self.assertTrue(all(one.duration_hours <= 8.0 for one in pkg.legs))
                self.assertEqual(pkg.stopovers, ())
                self.assertTrue(12 <= pkg.total_nights <= 14)

    def test_the_safari_options_keep_their_night_counts(self):
        # Safari 4n + Zanzibar 6-8n, and safari 4n + Cape Town 6-7n. The Business
        # itineraries take the shorter beach so the whole party stays under the cap.
        for key in ("tanzania_economy", "south_africa_economy"):
            with self.subTest(package=key):
                self.assertEqual([one.nights for one in package(key).stays], [4, 7])
        self.assertEqual([one.nights for one in package("tanzania_business").stays], [4, 6])
        self.assertEqual([one.nights for one in package("south_africa_business").stays], [4, 6])
        self.assertTrue(6 <= package("tanzania_economy").stays[1].nights <= 8)
        self.assertTrue(6 <= package("south_africa_economy").stays[1].nights <= 7)

    def test_the_african_totals_are_the_flights_plus_every_ground_cost(self):
        # The report itemises flights, stopover hotels, lodges, internal flights and fees;
        # any total that is not those sums is a figure no supplier quoted.
        self.assertEqual(package("tanzania_economy").total_gbp, 21_150.0)
        self.assertEqual(package("tanzania_business").total_gbp, 24_812.0)
        self.assertEqual(package("south_africa_economy").total_gbp, 21_300.0)
        self.assertEqual(package("south_africa_business").total_gbp, 24_720.0)
        self.assertEqual(sum(one.total_gbp for one in package("tanzania_business").stays), 9_740.0)
        self.assertEqual(sum(one.total_gbp for one in package("south_africa_business").stays), 10_520.0)

    def test_an_unknown_key_raises_and_none_is_silently_invented(self):
        with self.assertRaises(KeyError):
            package("atlantis_economy")

    def test_the_summary_rows_report_totals_and_validity(self):
        rows = options_summary()
        self.assertEqual(len(rows), len(CATALOGUE))
        for row in rows:
            with self.subTest(key=row["key"]):
                self.assertEqual(row["errors"], [])
                self.assertFalse(row["over_budget"])
                self.assertGreater(row["total_gbp"], 0)
                self.assertGreater(row["nights"], 0)


if __name__ == "__main__":
    unittest.main()
