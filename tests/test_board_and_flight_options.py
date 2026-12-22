"""Owner rules of 2026-09-30: board basis and three flight options.

Board basis (both planners):

* every hotel deal includes breakfast at minimum; room-only is not a deal;
* a rate whose page did not state the board is "board unverified" and is never
  assumed to include breakfast;
* island resorts (Maldives, Mauritius, Zanzibar, Seychelles) show every board
  basis the hotel actually sells, each priced separately, and nothing invented;
* stopover hotels (Doha, Muscat) are breakfast at minimum too.

Flights, for every long-haul (over 8 hours) destination, side by side and each
a total for the whole party:

* (a) Business on the normal route: the default headline;
* (b) Economy on the same route;
* (c) Economy with about two nights in Doha or Muscat each way, stopover
  hotels included.

The budget is tested against each option separately, and no option is hidden
because another fits better.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
import unittest

from public_flight_search import holidays as hol
from public_flight_search.holidays import (
    BOARD_ROOM_ONLY,
    BREAKFAST_BASES,
    ISLAND_RULE_KEYS,
    STOPOVER_HUBS,
    STOPOVER_LINK_HUBS,
    STOPOVER_WANTED_HUBS,
    board_code,
    collect_holiday_deals,
    filter_resorts,
    load_holiday_config,
    priceable_date_pairs,
    render_holiday_report,
    resort_catalog,
)

ROOT = Path(__file__).parents[1]
JULY = ROOT / "examples" / "july_holiday_config.json"
DEC = ROOT / "examples" / "dec_holiday_config.json"
#: Synthetic ceilings; neither is the owner's budget.
UNCAPPED_GBP = 60000.0


def _resort(name: str, board: str, **extra) -> dict:
    hol.SUITE_ARCHITECTURE.setdefault(
        name,
        {
            "suite_type": "test unit", "suite_nightly_gbp": 100.0,
            "suite_peak_nightly_gbp": 100.0, "beach_walkable": True,
            "pool_heated_c": 28, "tripadvisor": 4.6, "nonstop_from": (),
        },
    )
    resort = {"name": name, "board": board}
    resort.update(extra)
    return resort


class BoardCodeTests(unittest.TestCase):
    def test_board_text_maps_to_a_basis(self):
        cases = {
            "Bed & Breakfast": "BB",
            "Half Board": "HB",
            "Full Board": "FB",
            "All Inclusive": "AI",
            "Ultra All Inclusive": "AI",
            "Golden Inclusive": "AI",
            "Luxury All Inclusive": "AI",
            "Room only": "RO",
            "board unverified": "UNVERIFIED",
            "": "UNVERIFIED",
            "something new": "UNVERIFIED",
        }
        for text, code in cases.items():
            with self.subTest(text=text):
                self.assertEqual(board_code(text), code)
        self.assertEqual(BREAKFAST_BASES, frozenset({"BB", "HB", "FB", "AI"}))


class BreakfastMinimumTests(unittest.TestCase):
    def test_room_only_is_never_a_deal(self):
        kept, dropped = filter_resorts([_resort("Test Room Only Resort", "Room only")])
        self.assertEqual(kept, [])
        self.assertIn("room only", dropped[0][1])

    def test_an_unstated_board_is_never_assumed(self):
        kept, dropped = filter_resorts([_resort("Test Unverified Resort", "board unverified")])
        self.assertEqual(kept, [])
        self.assertIn("board unverified", dropped[0][1])

    def test_breakfast_and_above_are_kept(self):
        for board in ("Bed & Breakfast", "Half Board", "Full Board", "All Inclusive"):
            with self.subTest(board=board):
                kept, _ = filter_resorts([_resort(f"Test {board} Resort", board)])
                self.assertEqual(len(kept), 1)

    def test_no_catalogue_card_is_room_only_or_unverified(self):
        for config_path in (JULY, DEC):
            config = load_holiday_config(config_path.read_text(encoding="utf-8"))
            for deal in collect_holiday_deals(config, max_budget_gbp=UNCAPPED_GBP):
                with self.subTest(config=config_path.name, resort=deal.resort_name):
                    self.assertIn(board_code(deal.board_basis), BREAKFAST_BASES)


class IslandBoardTests(unittest.TestCase):
    def test_island_keys(self):
        for key in ("maldives", "mauritius", "zanzibar", "seychelles"):
            self.assertIn(key, ISLAND_RULE_KEYS)

    def test_an_island_resort_must_price_each_basis_it_sells(self):
        bare = _resort("Test Island Bare", "Half Board")
        kept, dropped = filter_resorts([bare], island=True)
        self.assertEqual(kept, [])
        self.assertIn("board", dropped[0][1])
        priced = _resort(
            "Test Island Priced", "Half Board",
            board_options=(
                {"basis": "HB", "nightly_gbp": 400.0, "source": "test"},
                {"basis": "AI", "nightly_gbp": 520.0, "source": "test"},
            ),
        )
        kept, dropped = filter_resorts([priced], island=True)
        self.assertEqual(len(kept), 1, dropped)

    def test_an_island_option_cannot_be_room_only_or_unpriced(self):
        for options in (
            ({"basis": "RO", "nightly_gbp": 300.0, "source": "test"},),
            ({"basis": "HB", "nightly_gbp": 0.0, "source": "test"},),
            ({"basis": "HB", "nightly_gbp": 300.0, "source": ""},),
        ):
            with self.subTest(options=options):
                resort = _resort("Test Island Broken", "Half Board", board_options=options)
                kept, _ = filter_resorts([resort], island=True)
                self.assertEqual(kept, [])

    def test_every_catalogue_island_resort_prices_its_bases(self):
        for config_path in (JULY, DEC):
            config = load_holiday_config(config_path.read_text(encoding="utf-8"))
            catalog = resort_catalog(config)
            for key in ISLAND_RULE_KEYS:
                for resort in catalog.get(key, []):
                    with self.subTest(resort=resort["name"]):
                        # Brief 2026-10-30: the July catalogue gained
                        # unpaid island entries (Mauritius, Seychelles)
                        # whose board no rate has been read for. By the
                        # same no-price-no-card rule as the H6 entries,
                        # they carry "board": "unverified" and no bases
                        # to price; the rule below still governs every
                        # entry that does claim a board.
                        if resort.get("board") == "unverified":
                            self.assertNotIn("board_options", resort)
                            continue
                        # A resort whose OWN booking engine sells no board at
                        # all has no basis to price: BASK Gili Meno and Rimba
                        # Villas were read on 2026-10-31 with every July plan
                        # flagged "Room Only" (BASK's engine returns
                        # is_included_breakfast false on all nine room types,
                        # Rimba's villa plan puts breakfast "at an additional
                        # cost"). Their rates are real and stored, and the
                        # breakfast minimum refuses the card - which is the
                        # rule above, not this one demanding a board the hotel
                        # does not sell.
                        if board_code(resort.get("board")) == BOARD_ROOM_ONLY:
                            self.assertFalse(resort.get("board_options"))
                            continue
                        options = resort.get("board_options") or ()
                        self.assertTrue(options)
                        for option in options:
                            self.assertIn(option["basis"], BREAKFAST_BASES)
                            self.assertGreater(option["nightly_gbp"], 0)
                            self.assertTrue(option["source"])
                        self.assertEqual(
                            board_code(resort["board"]),
                            min(options, key=lambda o: o["nightly_gbp"])["basis"],
                        )


class StopoverHotelTests(unittest.TestCase):
    def test_hubs_include_doha_and_muscat_with_breakfast(self):
        # Doha and Muscat are the two hubs the unpriced "price this yourself"
        # link shows (STOPOVER_LINK_HUBS); STOPOVER_HUBS may hold more hubs
        # than that (Abu Dhabi, Dubai, added 2026-09-30) for the priced path.
        self.assertTrue({"DOH", "MCT"}.issubset(set(STOPOVER_HUBS)))
        for hub, info in STOPOVER_HUBS.items():
            with self.subTest(hub=hub):
                self.assertIn(board_code(info["hotel"]["board"]), BREAKFAST_BASES)
                self.assertEqual(info["nights_each_way"], 2)
                self.assertTrue(info["hotel"]["hotel_url"].startswith("https://"))
                self.assertTrue(info["hotel"]["source"])

    def test_istanbul_and_zurich_are_hubs_with_a_sourced_breakfast_hotel(self):
        # Owner, 8 Nov 2026: "stopovers in switzerland, dubai, istanbul", Economy
        # on every leg. Each new hub carries a hotel for five adults with its
        # own source, and either a read rate or an estimate that says so.
        labels = {"IST": "Istanbul", "ZRH": "Zurich (Switzerland)"}
        for hub, label in labels.items():
            with self.subTest(hub=hub):
                self.assertIn(hub, STOPOVER_HUBS)
                info = STOPOVER_HUBS[hub]
                self.assertEqual(info["label"], label)
                self.assertEqual(info["nights_each_way"], 2)
                hotel = info["hotel"]
                self.assertTrue(hotel["name"])
                self.assertTrue(hotel["hotel_url"].startswith("https://"))
                self.assertTrue(hotel["unit"])
                self.assertIn(board_code(hotel["board"]), BREAKFAST_BASES)
                self.assertGreater(float(hotel["nightly_gbp"]), 0)
                self.assertTrue(hotel["source"])
                self.assertIn(hotel["confidence"], {"market-supported", "estimate"})

    def test_dubai_istanbul_and_zurich_are_asked_to_be_priced(self):
        # The fares the planner asks the private reader for (stopover_wanted).
        # The unpriced link list stays at Doha and Muscat for the e-mail size
        # budget; a read fare through any hub here still prices its card.
        self.assertEqual(STOPOVER_WANTED_HUBS, ("DOH", "MCT", "DXB", "IST", "ZRH", "AMM"))
        self.assertTrue(set(STOPOVER_WANTED_HUBS).issubset(set(STOPOVER_HUBS)))
        self.assertTrue(set(STOPOVER_LINK_HUBS).issubset(set(STOPOVER_WANTED_HUBS)))


class StopoverSeasonTests(unittest.TestCase):
    """Owner direction 2026-09-30: Economy-with-stopover is wanted in every
    season, not just July. The fare is therefore season-scoped — a July read
    and a December read coexist, and neither can leak into the other's card."""

    def test_every_read_fare_declares_the_season_it_was_read_for(self):
        for key, fares in hol.STOPOVER_FARES.items():
            for fare in fares:
                with self.subTest(key=key):
                    self.assertIn(
                        str(fare.get("season", "")).strip().lower(), {"summer", "winter"}
                    )

    def test_a_fare_answers_only_for_its_own_season(self):
        # A summer read must never surface on a December card. Synthetic, so the
        # contract is tested whether or not any read is committed today: the
        # season gate is not the same thing as "there happens to be a July read".
        saved = hol.STOPOVER_FARES
        hol.STOPOVER_FARES = _synthetic_stopover_fares(_july_uncapped())
        try:
            self.assertTrue(hol.stopover_fares_for("DOH", "HKT", "summer"))
            self.assertEqual(hol.stopover_fares_for("DOH", "HKT", "winter"), ())
        finally:
            hol.STOPOVER_FARES = saved

    def test_december_cards_gain_no_stopover_from_the_july_reads(self):
        december = load_holiday_config(DEC.read_text(encoding="utf-8"))
        for deal in collect_holiday_deals(december):
            for option in deal.flight_options:
                with self.subTest(resort=deal.resort_name):
                    self.assertNotEqual(option.get("kind"), "stopover")

    def test_a_card_with_no_read_fare_offers_the_hub_itinerary_to_price(self):
        # A long-haul card with no read stopover fare must offer the itinerary
        # to price rather than invent one, and say plainly that nothing is priced
        # yet. The read-fare map is emptied for this test so the answer does not
        # depend on which reads happen to be committed; the December config no
        # longer has a long-haul card at all (its only ones were 3-room or
        # unknown units, filtered by the one-booking rule on 2026-10-02).
        july = _july_uncapped()
        saved = hol.STOPOVER_FARES
        hol.STOPOVER_FARES = {}
        try:
            html = render_holiday_report(
                july, generated_at="2026-09-30T00:00:00+00:00",
                deals=collect_holiday_deals(july),
            )
        finally:
            hol.STOPOVER_FARES = saved
        # No invented price: the block says nothing is priced yet, and links the
        # multi-city itinerary per hub, naming the hub hotel the owner would stay
        # in. The wording changed on 2026-10-15 (the stopover is the holiday, so
        # "price on request" is the one answer that will not do) and the old
        # string may not survive anywhere in the report.
        self.assertIn("not priced yet", html)
        self.assertNotIn("price on request", html)
        self.assertIn("price this multi-city itinerary", html)
        self.assertIn("Rixos Gulf Hotel Doha", html)
        self.assertIn("Mövenpick Hotel and Apartments Ghala Muscat", html)
        # And the whole report still fits the e-mail budget (Gmail clips at 102 KB).
        self.assertLess(len(html.encode("utf-8")), 102_000)

    def test_every_link_hub_is_a_real_stopover_hub(self):
        self.assertTrue(STOPOVER_LINK_HUBS)
        self.assertTrue(set(STOPOVER_LINK_HUBS).issubset(set(STOPOVER_HUBS)))

    def test_adding_a_stopover_hub_does_not_grow_the_unpriced_link_list(self):
        # STOPOVER_HUBS can gain hubs for the *priced* path (a real fare read)
        # without inflating the "price this yourself" link list on every
        # long-haul card with no read fare — that list is capped to
        # STOPOVER_LINK_HUBS, because each line costs ~400 bytes and the
        # December report (no priced fares yet, so every long-haul card hits
        # this link path) already sits close to the Gmail 102 KB clip.
        december = load_holiday_config(DEC.read_text(encoding="utf-8"))
        baseline_html = render_holiday_report(
            december, generated_at="2026-09-30T00:00:00+00:00", deals=collect_holiday_deals(december)
        )
        baseline_lines = baseline_html.count("price this multi-city itinerary")
        hol.STOPOVER_HUBS["TEST_EXTRA_HUB"] = {
            "label": "Test Hub",
            "nights_each_way": 2,
            "hotel": {
                "name": "Test Hub Hotel", "hotel_url": "https://example.invalid/test-hub",
                "board": "Bed & Breakfast", "unit": "Test Room",
                "nightly_gbp": 100.0, "source": "test", "confidence": "estimate",
            },
        }
        try:
            grown_html = render_holiday_report(
                december, generated_at="2026-09-30T00:00:00+00:00", deals=collect_holiday_deals(december)
            )
        finally:
            del hol.STOPOVER_HUBS["TEST_EXTRA_HUB"]
        self.assertEqual(grown_html.count("price this multi-city itinerary"), baseline_lines)
        self.assertNotIn("Test Hub Hotel", grown_html)


def _july_uncapped():
    config = load_holiday_config(JULY.read_text(encoding="utf-8"))
    return dataclasses.replace(config, max_budget_gbp=UNCAPPED_GBP)


def _synthetic_stopover_fares(config, airports=("HKT", "USM"), hubs=("DOH", "MCT")):
    """Whole-party stopover fares for the pairs THIS config prices.

    A card is priced a stopover only when a read exists for ITS OWN dates
    (owner brief 2026-10-04, H4: reads are keyed per pair), so a test of the
    stopover ROW needs reads for the pairs the report actually renders, and
    they are built here - synthetic figures, stamped so they can never be
    mistaken for a read.
    """
    fares: dict[tuple[tuple[str, str], str, str], list[dict]] = {}
    for outbound, returning in priceable_date_pairs(config):
        for hub_index, hub in enumerate(hubs):
            for airport in airports:
                legs = hol.stopover_legs(hub, airport, outbound, returning)
                fares.setdefault(((outbound, returning), hub, airport), []).append({
                    "pair": (outbound, returning),
                    "legs": legs,
                    "origin": "LHR",
                    "total_gbp": 5000.0 + 1000.0 * hub_index,
                    "carrier": "SYNTHETIC test carrier",
                    "observed_at": "synthetic",
                    "season": "summer",
                    "source_url": hol.build_google_flights_legs_url(
                        legs, travellers=5, cabin_class="ECONOMY"
                    ),
                })
    return {key: tuple(value) for key, value in fares.items()}


class FlightOptionTests(unittest.TestCase):
    def test_every_long_haul_card_carries_economy_and_business_and_stopover_rows(self):
        # RE-ASSERTED 2026-10-15 (was "..._and_no_business_row"): owner direction
        # supersedes the 2026-10-04 "only quote business class for direct
        # flights" rule for the ROW. Every long-haul card now shows a Business
        # price BESIDE its Economy one, so no July card is Business-free any
        # more — while the Economy row, the (b)-is-the-headline rule and the Gulf
        # stopover rows stay exactly as they were.
        #
        # No July destination has a London nonstop on these dates, so the
        # Business row is a one-stop fare; with no Business fare READ for these
        # dates it is the row that states the gap and links the Business search.
        config = _july_uncapped()
        # Priced stopover rows need fares read for the pairs this run prices;
        # the committed ones were read for a pair the owner's window no longer
        # contains (see _synthetic_stopover_fares).
        saved = hol.STOPOVER_FARES
        hol.STOPOVER_FARES = _synthetic_stopover_fares(config)
        try:
            deals = collect_holiday_deals(config)
        finally:
            hol.STOPOVER_FARES = saved
        self.assertTrue(deals)
        thai = {"koh_samui", "koh_phangan", "khao_lak"}
        for deal in deals:
            with self.subTest(resort=deal.resort_name):
                kinds = [o["kind"] for o in deal.flight_options]
                self.assertEqual(kinds[0], "business")
                business = deal.flight_options[0]
                self.assertEqual(business["cabin"], "BUSINESS")
                # No Business fare was read for these dates, so the row says so
                # and offers the Business search instead of a number — and it
                # names the route the card flies rather than a hub it invented.
                self.assertTrue(business["not_priced"])
                self.assertEqual(business["total_pkg"], 0.0)
                self.assertTrue(business["source_url"].startswith(
                    "https://www.google.com/travel/flights"))
                self.assertTrue(str(business["route"]).strip())
                # The CARD is still Economy, and the Economy row is its price.
                economy = next(o for o in deal.flight_options if o["kind"] == "economy")
                self.assertEqual(economy["cabin"], "ECONOMY")
                self.assertEqual(deal.cabin_class, "ECONOMY")
                self.assertEqual(deal.total_package_price_gbp, economy["total_pkg"])
                if deal.destination_key in thai:
                    self.assertIn("stopover", kinds, "Thailand cards carry at least one Gulf-hub stopover option")

    def test_a_business_route_still_carries_its_business_row(self):
        # The other half of the rule: Cancún flies nonstop 18 Oct 2026 - 11 Apr
        # 2027, so a December card for it is quoted Business and keeps (a)
        # Business, (b) Economy, (c) the stopover. Without this the first test
        # would also pass if the Business row had simply been deleted.
        config = load_holiday_config(DEC.read_text(encoding="utf-8"))
        cancun = next(d for d in config.destinations if d.key == "riviera_maya")
        self.assertEqual(cancun.cabin_class, "BUSINESS")
        deals = collect_holiday_deals(
            dataclasses.replace(config, max_budget_gbp=UNCAPPED_GBP))
        carded = [d for d in deals if d.destination_key == "riviera_maya"]
        self.assertTrue(carded, "the December Riviera Maya resort cards as Business")
        for deal in carded:
            with self.subTest(resort=deal.resort_name):
                kinds = [o["kind"] for o in deal.flight_options]
                self.assertEqual(kinds[:2], ["business", "economy"])
                self.assertEqual(deal.flight_options[0]["cabin"], "BUSINESS")
                self.assertEqual(deal.cabin_class, "BUSINESS")

    def test_each_option_total_adds_up(self):
        for deal in collect_holiday_deals(_july_uncapped()):
            for option in deal.flight_options:
                if option["total_pkg"] is None:
                    continue
                with self.subTest(resort=deal.resort_name, kind=option["kind"], hub=option.get("hub")):
                    self.assertAlmostEqual(
                        option["total_pkg"],
                        option["flight_cost"] + option["hotel_cost"] + option["stopover_hotel_cost"],
                        places=2,
                    )
                    self.assertAlmostEqual(
                        option["true_d2d"],
                        option["total_pkg"] + option["uk_ground"] + option["transfer"],
                        places=2,
                    )
                    if option["kind"] == "stopover":
                        self.assertEqual(option["cabin"], "ECONOMY")
                        self.assertGreater(option["stopover_hotel_cost"], 0)
                        self.assertEqual(option["stopover_nights"], 4)
                    elif option["kind"] == "stopover_premium_economy":
                        self.assertEqual(option["cabin"], "PREMIUM_ECONOMY")
                        self.assertGreater(option["stopover_hotel_cost"], 0)
                        self.assertEqual(option["stopover_nights"], 4)
                    else:
                        self.assertEqual(option["stopover_hotel_cost"], 0)

    def test_the_budget_is_tested_per_option_and_no_option_is_hidden(self):
        # Cancelled's December card is the one route the owner still quotes
        # Business on, so it is where "each option is tested on its own" is
        # still a question with two answers.
        config = dataclasses.replace(
            load_holiday_config(DEC.read_text(encoding="utf-8")),
            max_budget_gbp=UNCAPPED_GBP,
        )
        cancun = next(d for d in collect_holiday_deals(config)
                      if d.destination_key == "riviera_maya")
        options = {o["kind"]: o for o in cancun.flight_options}
        self.assertIn("business", options)
        self.assertIn("economy", options)
        business = options["business"]["true_d2d"]
        economy = options["economy"]["true_d2d"]
        self.assertLess(economy, business)
        # A ceiling between the two: Business over, Economy within. The resort
        # is still a card and still shows its Business option, flagged over.
        ceiling = round((economy + business) / 2, 2)
        squeezed = dataclasses.replace(config, max_budget_gbp=ceiling)
        card = next(
            d for d in collect_holiday_deals(squeezed)
            if d.resort_name == cancun.resort_name
        )
        flags = {o["kind"]: o["within_budget"] for o in card.flight_options if o.get("hub") is None}
        self.assertFalse(flags["business"])
        self.assertTrue(flags["economy"])
        html = hol.render_flight_options(
            card.flight_options, travellers=5,
            dates=(card.outbound_date, card.return_date),
            airport=card.destination_airport, origin=card.origin)
        self.assertIn("Flight options for 5", html)
        self.assertIn("over budget", html)
        self.assertIn("within budget", html)

    def test_a_resort_is_over_budget_only_when_every_option_is(self):
        config = load_holiday_config(JULY.read_text(encoding="utf-8"))
        tiny = dataclasses.replace(config, max_budget_gbp=1000.0)
        self.assertEqual(collect_holiday_deals(tiny), ())
        for row in hol.LAST_OVER_BUDGET:
            with self.subTest(resort=row["resort_name"]):
                self.assertTrue(row["flight_options"])
                self.assertFalse(any(o["within_budget"] for o in row["flight_options"]))

    def test_december_doha_and_muscat_are_never_silent(self):
        december = load_holiday_config(DEC.read_text(encoding="utf-8"))
        deals = collect_holiday_deals(december)
        carded = {d.destination_key for d in deals}
        listed = {row["destination_key"] for row in hol.LAST_OVER_BUDGET}
        for key in ("doha",):
            with self.subTest(key=key):
                self.assertIn(key, carded | listed)
        html = render_holiday_report(december, generated_at="2026-09-30T00:00:00+00:00", deals=deals)
        self.assertIn("Rixos Gulf Hotel Doha", html)
        self.assertIn("Rule not applied — pools heated", html)
        # Muscat, Zanzibar, Cancún and Mauritius each have a resort whose
        # one-booking unit needed saying out loud: Mauritius is three rooms and
        # the rest were re-admitted on 2026-10-03 (H6) once their real unit was
        # confirmed — two rooms on one booking for Muscat, a four-bedroom villa
        # for Zanzibar, a two-bedroom suite for Cancún. All four must be NAMED in
        # the report, so no destination is silently absent; where they appear is
        # their business, and the only one still removed is removed for the
        # three-rooms reason.
        for name in (
            "InterContinental Muscat",
            "Nungwi Dreams by Mantis",
            "Sofitel Mauritius L&#x27;Impérial Resort &amp; Spa",
            "Grand Fiesta Americana Coral Beach Cancún All Inclusive Spa &amp; Resort",
        ):
            with self.subTest(resort=name):
                self.assertIn(name, html)
        self.assertIn("needs 3 rooms — breaks the one-unit rule", html)
        # The three re-admitted units are shown on the card, so the reader can
        # see WHAT the one booking is rather than being told only that one
        # exists.
        for unit in (
            "2 rooms on one booking (3 + 2 adults)",
            "4-Bedroom Presidential Villa (one unit for 5)",
            "Ocean Front Two Bedroom Family &amp; Friends Suite (one unit for 5)",
        ):
            with self.subTest(unit=unit):
                self.assertIn(unit, html)
        self.assertNotIn(
            "unit not verified - cannot confirm one booking for 5",
            html,
            "no December resort is left with an unconfirmed unit — saying one "
            "was would be a stale claim now that each has a verified one",
        )

    def test_short_haul_cards_are_unchanged(self):
        december = load_holiday_config(DEC.read_text(encoding="utf-8"))
        for deal in collect_holiday_deals(december):
            if deal.cabin_class == "ECONOMY":
                self.assertEqual(deal.flight_options, ())

    def test_the_card_labels_the_board_and_every_option(self):
        # An economy-owned long-haul card now numbers from (a) Business: since
        # 2026-10-15 every long-haul card carries that row, so Economy is (b) and
        # the Gulf stopover (c). The property this test exists for is unchanged —
        # no dangling letter with nothing above it.
        config = _july_uncapped()
        deals = collect_holiday_deals(config)
        html = render_holiday_report(config, generated_at="2026-09-30T00:00:00+00:00", deals=deals)
        self.assertIn("(a) Business", html)
        self.assertIn("(b) Economy, same route", html)
        self.assertIn("(c) Economy + 2 nights", html)
        self.assertNotIn("(a) Economy, same route", html)
        self.assertIn("Board:", html)

    def test_a_business_card_still_numbers_from_a_business(self):
        # Rendered directly rather than through the whole report: the detailed
        # renderer caps at ten hotels cheapest-first, and now that every other
        # December destination is economy the business cards fall outside that
        # cut. The letters are a property of the options block, not of where a
        # card happens to sort.
        config = dataclasses.replace(
            load_holiday_config(DEC.read_text(encoding="utf-8")),
            max_budget_gbp=UNCAPPED_GBP,
        )
        card = next(d for d in collect_holiday_deals(config)
                    if d.destination_key == "riviera_maya")
        html = hol.render_flight_options(
            card.flight_options, travellers=5,
            dates=(card.outbound_date, card.return_date),
            airport=card.destination_airport, origin=card.origin)
        self.assertIn("(a) Business, normal route", html)
        self.assertIn("(b) Economy, same route", html)


class SeasonCatalogueTests(unittest.TestCase):
    def test_december_only_keys_never_price_a_july_card(self):
        july = load_holiday_config(JULY.read_text(encoding="utf-8"))
        summer = resort_catalog(july)
        winter = hol.WINTER_RESORT_CATALOG
        for key in winter:
            if key not in hol.BOTH_SEASON_WINTER_KEYS:
                with self.subTest(key=key):
                    self.assertIsNot(summer.get(key), winter[key])


if __name__ == "__main__":
    unittest.main()
