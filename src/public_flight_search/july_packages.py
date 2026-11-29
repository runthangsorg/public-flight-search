"""July 2027 package specs for five adults: two rooms, short legs, one budget cap.

The July 2027 holiday is one party of FIVE ADULTS and thirteen destination options
(Tanzania safari + Zanzibar; South Africa safari + Cape Town; Uzbekistan's Silk
Road; Kazakhstan Silk Road & Tian Shan; Bali and Lombok; Da Nang and Hoi An; Koh
Samui; the Maldives; Switzerland's lakes with Lake Como and Venice; Zermatt and
St Moritz with Venice; Japan's Tokyo and Okinawa; Kenya's Masai Mara and Diani;
Kruger with Mauritius), and three rules decide whether a package is bookable. They
live here as data plus one validator, so a package is checked by
code rather than by whoever typed the itinerary:

1. **Five adults in exactly two rooms.** Room 1 takes three adults (two plus an
   extra bed), Room 2 takes two, and the same shape is used at every hotel, so
   every stay is 2 x (3 + 2). A single suite that sleeps five is NOT a two-room
   booking: it is one unit, and the owner's rule (see ``trip_dossier``'s
   ``_ROOMS_FOR_HOTEL_SEARCH``) is a two-bedroom unit or two rooms, never a
   multi-bedroom suite that inflates the cost. ``MAX_ADULTS_PER_ROOM`` is 3 for
   the same reason — a fourth adult in a room is a suite by another name.
2. **No Economy leg over 8.0 hours without a two-night stopover.** The owner's
   standing rule is that any flight leg over eight hours is flown in Business
   (``cabin.economy_allowed``); on this trip the alternative is a hub stopover
   of two nights in each direction, which breaks the journey so every leg is
   8.0 hours or less. Business class needs no stopover: a short connection or a
   nonstop is fine. 8.0 hours exactly is NOT over eight hours.
3. **£25,000 is the ceiling** on the whole party for Tanzania Safari + Zanzibar
   and for South Africa Safari + Cape Town. The Central Asian and tropical
   options are not capped. The cap is a total for five adults, not a per-person
   figure.

Readings this module takes, because the brief leaves them open:

* A ``StopoverDetail`` belongs to the leg that DEPARTS after it: the LHR-DOH leg
  carries nothing, the DOH-JRO leg carries "2 nights at Doha", which is how a
  reader would say it.
* "Two nights" is a floor, not an exact figure (``nights >= 2``); a single night
  at the hub is a long connection, not a stopover, and is rejected where it is
  offered as the reason a long Economy leg is allowed.
* The Economy South Africa routing runs through ACCRA, not Doha or Dubai. Every
  Gulf hub is 8h20 or more from Johannesburg (DOH-JNB is about 6,460 km), so no
  Doha or Dubai routing can keep every leg at eight hours; LHR-ACC (6h54) then
  ACC-JNB (6h20) can, with the two-night stopover at Accra each way.
* Prices are indicative planning figures for the whole party, not quotes: the
  catalogue exists to be validated, and every card that prices a trip must
  still read its fare from evidence (``live_verify``, ``package_evidence``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

#: The party this whole holiday is priced for: five adults, no children.
PARTY_ADULTS = 5
#: Two rooms, never a suite (owner rule; ``trip_dossier._ROOMS_FOR_HOTEL_SEARCH``).
ROOMS_PER_BOOKING = 2
#: Two adults plus an extra bed: a fourth adult in a room is a suite by another name.
MAX_ADULTS_PER_ROOM = 3
#: The owner's boundary (``cabin.BUSINESS_FLIGHT_HOURS``): over eight hours is Business.
MAX_ECONOMY_LEG_HOURS = 8.0
#: Nights at the hub that turn a long journey into short legs.
STOPOVER_NIGHTS_REQUIRED = 2
#: The whole-party ceiling for the two safari options, in GBP.
BUDGET_CAP_GBP = 25_000.0
#: Options the cap applies to; Uzbekistan and Kazakhstan are uncapped.
BUDGET_CAPPED_OPTIONS: frozenset[str] = frozenset({"tanzania", "south_africa"})
ECONOMY = "economy"
BUSINESS = "business"
CABINS: tuple[str, ...] = (ECONOMY, BUSINESS)
#: The exact sentence a long Economy leg produces; tests pin it.
OVER_EIGHT_HOURS_ERROR = "Economy leg over 8h requires 2-night stopover"


@dataclass(frozen=True)
class StopoverDetail:
    """Two nights on the ground at a hub, before the leg that leaves it."""

    hub: str
    nights: int
    #: Where the party sleeps, when the package names it ("Doha Marriott").
    hotel: str = ""

    def is_two_night(self) -> bool:
        """True when this is a stopover and not a long connection."""
        return int(self.nights) >= STOPOVER_NIGHTS_REQUIRED


@dataclass(frozen=True)
class FlightLeg:
    """One flight, and the ground time the party spends before taking it."""

    origin: str
    destination: str
    duration_hours: float
    cabin: str = ECONOMY
    #: Ground time at ``origin`` before this leg departs; ``None`` for a connection or a nonstop.
    stopover: Optional[StopoverDetail] = None

    @property
    def label(self) -> str:
        return f"{str(self.origin).upper()}-{str(self.destination).upper()}"


@dataclass(frozen=True)
class HotelStay:
    """One booking: a hotel, its nights, and the adults in each of its rooms."""

    name: str
    place: str
    nights: int
    #: Adults per room, in booking order: ``(3, 2)`` is Room 1 with an extra bed.
    room_adults: tuple[int, ...]
    board: str = ""
    total_gbp: float = 0.0

    @property
    def rooms(self) -> int:
        return len(self.room_adults)

    @property
    def adults(self) -> int:
        return sum(int(n) for n in self.room_adults)


@dataclass(frozen=True)
class PackageOption:
    """A priced July 2027 itinerary: one option, one cabin, the whole party."""

    key: str
    label: str
    #: One of ``CORE_OPTIONS``.
    option: str
    cabin: str
    adults: int
    #: Nights in the main stays, excluding the stopover nights.
    nights: int
    legs: tuple[FlightLeg, ...]
    stays: tuple[HotelStay, ...]
    #: Whole-party total in GBP, flights and every night's stay included.
    total_gbp: float
    #: Rail, ferries, internal flights and entry fees that are not a hotel night.
    extras_gbp: float = 0.0
    notes: str = ""

    @property
    def budget_capped(self) -> bool:
        """True for the two safari options the £25,000 ceiling applies to."""
        return self.option in BUDGET_CAPPED_OPTIONS

    @property
    def stopovers(self) -> tuple[StopoverDetail, ...]:
        return tuple(leg.stopover for leg in self.legs if leg.stopover is not None)

    @property
    def stopover_nights(self) -> int:
        return sum(int(s.nights) for s in self.stopovers)

    @property
    def total_nights(self) -> int:
        """Every night away, main stays and hub stopovers together."""
        return sum(int(stay.nights) for stay in self.stays) + self.stopover_nights


#: The thirteen destinations this holiday prices: the eight first named, then the
#: Switzerland, Japan, Kenya and Mauritius shapes restored from the owner's list.
CORE_OPTIONS: tuple[str, ...] = (
    "tanzania", "south_africa", "uzbekistan", "kazakhstan",
    "indonesia", "vietnam", "thailand", "maldives",
    "switzerland", "swiss_alps", "japan", "kenya", "mauritius",
)


def _stay_errors(stay: HotelStay) -> list[str]:
    errors: list[str] = []
    shape = "+".join(str(int(n)) for n in stay.room_adults) or "no rooms"
    if stay.rooms != ROOMS_PER_BOOKING:
        errors.append(
            f"{stay.name}: {stay.adults} adults must be housed in exactly {ROOMS_PER_BOOKING} rooms, "
            f"found {stay.rooms} ({shape})"
        )
    for index, adults in enumerate(stay.room_adults, start=1):
        if int(adults) < 1 or int(adults) > MAX_ADULTS_PER_ROOM:
            errors.append(
                f"{stay.name}: room {index} sleeps {int(adults)} adults, "
                f"allowed 1-{MAX_ADULTS_PER_ROOM} (two plus an extra bed)"
            )
    if int(stay.nights) < 1:
        errors.append(f"{stay.name}: a stay of {int(stay.nights)} nights is not a stay")
    return errors


def _leg_errors(leg: FlightLeg) -> list[str]:
    """The per-leg checks. The long-leg test is the LEG's cabin, never the package's.

    A package's own cabin is what it prices the long-haul sectors in; a 1h15 regional hop inside a Business
    package is Economy because no business cabin is sold on it, and that leg is still held to the eight-hour
    line. So the rule is applied leg by leg, exactly as the brief states it.
    """
    errors: list[str] = []
    hours = float(leg.duration_hours)
    if hours <= 0:
        errors.append(f"{leg.label}: no flight time ({hours}h)")
    if leg.cabin not in CABINS:
        errors.append(f"{leg.label}: cabin {leg.cabin!r} is not one of {', '.join(CABINS)}")
    if leg.cabin == ECONOMY and hours > MAX_ECONOMY_LEG_HOURS:
        stop = leg.stopover
        if stop is None or not stop.is_two_night():
            ground = "no stopover" if stop is None else f"{int(stop.nights)} night(s) at {stop.hub}"
            errors.append(
                f"{OVER_EIGHT_HOURS_ERROR}: {leg.label} is {hours:g}h in economy with {ground}"
            )
    return errors


def validate_package(package: PackageOption) -> list[str]:
    """Every reason this package breaks the July rules; an empty list means it passes.

    The four checks the brief names, in one place: five adults, exactly two rooms
    at every stay with no room over three, an Economy leg over 8.0 h only behind a
    two-night stopover (Business is never asked for one), and the £25,000 ceiling
    on the Tanzania and South Africa options.
    """
    errors: list[str] = []
    if int(package.adults) != PARTY_ADULTS:
        errors.append(
            f"{package.key}: party is {int(package.adults)} adults, must be exactly {PARTY_ADULTS}"
        )
    if not package.stays:
        errors.append(f"{package.key}: no hotel stay, so nothing houses the party")
    for stay in package.stays:
        errors.extend(_stay_errors(stay))
    if package.cabin not in CABINS:
        errors.append(f"{package.key}: cabin {package.cabin!r} is not one of {', '.join(CABINS)}")
    if not package.legs:
        errors.append(f"{package.key}: no flight legs, so no leg rule can be met")
    for leg in package.legs:
        errors.extend(_leg_errors(leg))
    if float(package.total_gbp) <= 0:
        errors.append(f"{package.key}: total £{float(package.total_gbp):,.0f} is not a price")
    elif package.budget_capped and float(package.total_gbp) > BUDGET_CAP_GBP:
        errors.append(
            f"{package.key}: total £{float(package.total_gbp):,.0f} exceeds the "
            f"£{BUDGET_CAP_GBP:,.0f} cap for {package.option.replace('_', ' ')}"
        )
    return errors


def is_valid(package: PackageOption) -> bool:
    """``validate_package`` as a yes/no, for a catalogue sweep."""
    return not validate_package(package)


# ---------------------------------------------------------------------------
# The catalogued itineraries: four options, Economy and Business each.
# ---------------------------------------------------------------------------

_DOHA = StopoverDetail(hub="DOH", nights=2, hotel="airport-area hotel, both directions")
_ACCRA = StopoverDetail(hub="ACC", nights=2, hotel="Accra, both directions")

TANZANIA_ECONOMY = PackageOption(
    key="tanzania_economy",
    label="Tanzania Safari + Zanzibar (Economy, 2 nights Doha each way)",
    option="tanzania",
    cabin=ECONOMY,
    adults=5,
    nights=11,
    legs=(
        FlightLeg("LHR", "DOH", 6.75),
        FlightLeg("DOH", "JRO", 5.0, stopover=_DOHA),
        FlightLeg("JRO", "ZNZ", 1.25),
        FlightLeg("ZNZ", "DOH", 5.0),
        FlightLeg("DOH", "LHR", 6.75, stopover=_DOHA),
    ),
    stays=(
        HotelStay("Tarangire and Ngorongoro safari lodge", "Tarangire / Ngorongoro", 4, (3, 2),
                  board="full board, game drives included", total_gbp=5_840.0),
        HotelStay("Zanzibar beach hotel", "Zanzibar", 7, (3, 2),
                  board="bed and breakfast", total_gbp=4_550.0),
    ),
    total_gbp=21_150.0,
    notes=(
        "Arusha / Tarangire / Ngorongoro Crater 4n, then Zanzibar 7n (the brief's 6-8n); both 2-night "
        "Doha stopovers, the airport hotels, the internal bush flights and the park fees are inside the "
        "total. 15 nights away, 11 of them on the ground."
    ),
)

TANZANIA_BUSINESS = PackageOption(
    key="tanzania_business",
    label="Tanzania Safari + Zanzibar (Business, short Doha transit)",
    option="tanzania",
    cabin=BUSINESS,
    adults=5,
    nights=11,
    legs=(
        FlightLeg("LHR", "DOH", 6.75, cabin=BUSINESS),
        FlightLeg("DOH", "JRO", 5.0, cabin=BUSINESS),
        FlightLeg("JRO", "ZNZ", 1.25, cabin=ECONOMY),
        FlightLeg("ZNZ", "DOH", 5.0, cabin=ECONOMY),
        FlightLeg("DOH", "LHR", 6.75, cabin=BUSINESS),
    ),
    stays=(
        HotelStay("Tarangire and Ngorongoro safari lodge", "Tarangire / Ngorongoro", 4, (3, 2),
                  board="full board, game drives included", total_gbp=5_840.0),
        HotelStay("Zanzibar beach hotel", "Zanzibar", 6, (3, 2),
                  board="bed and breakfast", total_gbp=3_900.0),
    ),
    total_gbp=24_812.0,
    notes=(
        "Long-haul sectors in Business; the Zanzibar hop is a 1h15 regional sector and has no business "
        "cabin. Six Zanzibar nights, not seven: at the observed Business fare seven nights is over the "
        "£25,000 cap."
    ),
)

SOUTH_AFRICA_ECONOMY = PackageOption(
    key="south_africa_economy",
    label="South Africa Safari + Cape Town (Economy, 2 nights Accra each way)",
    option="south_africa",
    cabin=ECONOMY,
    adults=5,
    nights=11,
    legs=(
        FlightLeg("LHR", "ACC", 6.9),
        FlightLeg("ACC", "JNB", 6.33, stopover=_ACCRA),
        FlightLeg("JNB", "CPT", 2.0),
        FlightLeg("CPT", "JNB", 2.0),
        FlightLeg("JNB", "ACC", 6.33),
        FlightLeg("ACC", "LHR", 6.9, stopover=_ACCRA),
    ),
    stays=(
        HotelStay("Greater Kruger private reserve lodge", "Greater Kruger", 4, (3, 2),
                  board="full board, game drives included", total_gbp=6_920.0),
        HotelStay("Cape Town hotel", "Cape Town", 7, (3, 2),
                  board="bed and breakfast", total_gbp=4_850.0),
    ),
    total_gbp=21_300.0,
    notes=(
        "Safari 4n in a private reserve, Cape Town 7n. The one routing that keeps every Economy leg at "
        "eight hours or less: Gulf hubs are over 8h from Johannesburg, LHR-ACC and ACC-JNB are not."
    ),
)

SOUTH_AFRICA_BUSINESS = PackageOption(
    key="south_africa_business",
    label="South Africa Safari + Cape Town (Business, London nonstops)",
    option="south_africa",
    cabin=BUSINESS,
    adults=5,
    nights=11,
    legs=(
        FlightLeg("LHR", "JNB", 11.0, cabin=BUSINESS),
        FlightLeg("JNB", "CPT", 2.0, cabin=BUSINESS),
        FlightLeg("CPT", "LHR", 11.5, cabin=BUSINESS),
    ),
    stays=(
        HotelStay("Greater Kruger private reserve lodge", "Greater Kruger", 4, (3, 2),
                  board="full board, game drives included", total_gbp=6_920.0),
        HotelStay("Cape Town hotel", "Cape Town", 6, (3, 2),
                  board="bed and breakfast", total_gbp=3_600.0),
    ),
    total_gbp=24_720.0,
    notes="Both long sectors are nonstops in Business, so no stopover is needed and none is booked.",
)

UZBEKISTAN_ECONOMY = PackageOption(
    key="uzbekistan_economy",
    label="Uzbekistan Silk Road (Economy, 7h15 direct)",
    option="uzbekistan",
    cabin=ECONOMY,
    adults=5,
    nights=11,
    legs=(
        FlightLeg("LHR", "TAS", 7.25),
        FlightLeg("TAS", "SKD", 1.0),
        FlightLeg("UGC", "TAS", 1.5),
        FlightLeg("TAS", "LHR", 7.25),
    ),
    stays=(
        HotelStay("Tashkent hotel", "Tashkent", 2, (3, 2), board="bed and breakfast", total_gbp=1_120.0),
        HotelStay("Samarkand hotel", "Samarkand", 3, (3, 2), board="bed and breakfast", total_gbp=1_950.0),
        HotelStay("Bukhara hotel", "Bukhara", 3, (3, 2), board="bed and breakfast", total_gbp=1_680.0),
        HotelStay("Khiva hotel", "Khiva", 3, (3, 2), board="bed and breakfast", total_gbp=1_560.0),
    ),
    total_gbp=12_400.0,
    notes="Tashkent 2n, Samarkand 3n, Bukhara 2n, Khiva 2n, Tashkent 2n; Bukhara-Khiva by road.",
)

KAZAKHSTAN_ECONOMY = PackageOption(
    key="kazakhstan_economy",
    label="Kazakhstan Silk Road & Tian Shan (Economy, via Istanbul)",
    option="kazakhstan",
    cabin=ECONOMY,
    adults=5,
    nights=13,
    legs=(
        FlightLeg("LHR", "IST", 4.0),
        FlightLeg("IST", "ALA", 5.3),
        FlightLeg("ALA", "HSA", 1.5),
        FlightLeg("HSA", "ALA", 1.5),
        FlightLeg("ALA", "IST", 5.5),
        FlightLeg("IST", "LHR", 4.0),
    ),
    stays=(
        HotelStay("Almaty 5-star hotel", "Almaty", 6, (3, 2), board="bed and breakfast", total_gbp=4_200.0),
        HotelStay("Turkistan Silk Road heritage hotel (Mausoleum of Khoja Ahmed Yasawi)", "Turkistan", 4, (3, 2), board="bed and breakfast", total_gbp=3_100.0),
        HotelStay("Almaty mountain resort", "Medeu / Shymbulak", 3, (3, 2), board="half board", total_gbp=2_500.0),
    ),
    total_gbp=12_900.0,
    notes="Almaty 6n, Turkistan 4n (Islamic heritage & Mausoleum of Khoja Ahmed Yasawi), Medeu/Shymbulak 3n; every leg under eight hours.",
)

INDONESIA_ECONOMY = PackageOption(
    key="indonesia_economy",
    label="Indonesia: Bali and Lombok / Gili Islands (Economy, via Doha and Singapore)",
    option="indonesia",
    cabin=ECONOMY,
    adults=5,
    nights=14,
    legs=(
        FlightLeg("LHR", "DOH", 6.75),
        FlightLeg("DOH", "SIN", 7.5),
        FlightLeg("SIN", "DPS", 2.5),
        FlightLeg("DPS", "LOP", 0.8),
        FlightLeg("LOP", "DPS", 0.8),
        FlightLeg("DPS", "SIN", 2.5),
        FlightLeg("SIN", "DOH", 7.5),
        FlightLeg("DOH", "LHR", 6.75),
    ),
    stays=(
        HotelStay("Bali beachfront resort", "Bali", 5, (3, 2),
                  board="bed and breakfast", total_gbp=2_200.0),
        HotelStay("Lombok / Gili Islands beach resort "
                  "(Pondok Santi Estate / Kalandara Resort / Pullman Lombok)",
                  "Lombok / Gili Islands", 9, (3, 2),
                  board="bed and breakfast", total_gbp=3_600.0),
    ),
    total_gbp=10_400.0,
    notes="Bali 5n, then Lombok/Gili 9n; via Doha and Singapore, every Economy sector 7.5h or less.",
)

VIETNAM_ECONOMY = PackageOption(
    key="vietnam_economy",
    label="Vietnam: Da Nang and Hoi An beachfront (Economy, via Doha and Hanoi)",
    option="vietnam",
    cabin=ECONOMY,
    adults=5,
    nights=14,
    legs=(
        FlightLeg("LHR", "DOH", 6.75),
        FlightLeg("DOH", "HAN", 6.6),
        FlightLeg("HAN", "DAD", 1.3),
        FlightLeg("DAD", "SIN", 2.7),
        FlightLeg("SIN", "DOH", 7.5),
        FlightLeg("DOH", "LHR", 6.75),
    ),
    stays=(
        HotelStay("Hyatt Regency Danang", "Da Nang", 7, (3, 2),
                  board="bed and breakfast", total_gbp=2_600.0),
        HotelStay("Danang Marriott Resort & Spa", "Da Nang", 7, (3, 2),
                  board="bed and breakfast", total_gbp=2_900.0),
    ),
    total_gbp=9_200.0,
    notes="Da Nang 7n, Hoi An 7n; out via Doha and Hanoi, back via Da Nang, Singapore and Doha.",
)

THAILAND_ECONOMY = PackageOption(
    key="thailand_economy",
    label="Thailand: Koh Samui beach resort (Economy, via Doha and Bangkok)",
    option="thailand",
    cabin=ECONOMY,
    adults=5,
    nights=14,
    legs=(
        FlightLeg("LHR", "DOH", 6.75),
        FlightLeg("DOH", "BKK", 6.5),
        FlightLeg("BKK", "USM", 1.4),
        FlightLeg("USM", "BKK", 1.4),
        FlightLeg("BKK", "DOH", 6.5),
        FlightLeg("DOH", "LHR", 6.75),
    ),
    stays=(
        HotelStay("Koh Samui beach resort "
                  "(Melati Beach Resort & Spa / Garrya Tongsai Bay / Kimpton Kitalay)",
                  "Koh Samui", 14, (3, 2), board="bed and breakfast", total_gbp=5_800.0),
    ),
    total_gbp=10_200.0,
    notes="Koh Samui 14n; USM has no long-haul, so the Bangkok hop keeps every sector short.",
)

MALDIVES_ECONOMY = PackageOption(
    key="maldives_economy",
    label="Maldives: luxury atoll escape (Economy, via Doha)",
    option="maldives",
    cabin=ECONOMY,
    adults=5,
    nights=14,
    legs=(
        FlightLeg("LHR", "DOH", 6.75),
        FlightLeg("DOH", "MLE", 4.6),
        FlightLeg("MLE", "DOH", 4.6),
        FlightLeg("DOH", "LHR", 6.75),
    ),
    stays=(
        HotelStay("Maldives all-inclusive beach/water villa "
                  "(Sun Siyam Iru Fushi / Angsana Velavaru / Villa Park)",
                  "Maldives atoll", 14, (3, 2), board="all inclusive", total_gbp=11_300.0),
    ),
    total_gbp=15_800.0,
    notes="Two rooms of all-inclusive villa, no single five-person unit; the luxury is the villa, not the cabin.",
)

SWITZERLAND_ECONOMY = PackageOption(
    key="switzerland_economy",
    label="Switzerland & the Italian Lakes (Economy, open-jaw Zurich in / Venice out)",
    option="switzerland",
    cabin=ECONOMY,
    adults=5,
    nights=16,
    legs=(
        FlightLeg("LHR", "ZRH", 1.6),
        FlightLeg("VCE", "LHR", 1.9),
    ),
    stays=(
        HotelStay("Hotel Schweizerhof Luzern", "Lucerne", 5, (3, 2),
                  board="bed and breakfast", total_gbp=3_048.0),
        HotelStay("Grand Hotel Villa Serbelloni", "Bellagio, Lake Como", 6, (3, 2),
                  board="bed and breakfast", total_gbp=9_194.0),
        HotelStay("Hotel dei Dragomanni", "Venice", 5, (3, 2),
                  board="room only", total_gbp=2_206.0),
    ),
    total_gbp=15_749.0,
    extras_gbp=586.0,
    notes=(
        "Lucerne 5n, Bellagio 6n, Venice 5n; ground-only Europe, so no stopover and no leg "
        "over two hours. The £715 is the live open-jaw Economy fare for five read on "
        "29 Nov 2026; hotel figures are the properties' own from-rates read 23 Oct 2026 "
        "(undated, so a July floor); rail, ferries and water transfers are £586."
    ),
)

SWISS_ALPS_ECONOMY = PackageOption(
    key="swiss_alps_economy",
    label="Swiss Alps: Zermatt, St Moritz and Venice (Economy, open-jaw)",
    option="swiss_alps",
    cabin=ECONOMY,
    adults=5,
    nights=16,
    legs=(
        FlightLeg("LHR", "ZRH", 1.6),
        FlightLeg("VCE", "LHR", 1.9),
    ),
    stays=(
        HotelStay("Riffelalp Resort 2222m", "Zermatt", 5, (3, 2),
                  board="bed and breakfast", total_gbp=6_188.0),
        HotelStay("Art Boutique Hotel Monopol", "St Moritz", 6, (3, 2),
                  board="room only", total_gbp=4_859.0),
        HotelStay("Hotel dei Dragomanni", "Venice", 5, (3, 2),
                  board="room only", total_gbp=2_206.0),
    ),
    total_gbp=16_335.0,
    extras_gbp=2_367.0,
    notes=(
        "Riffelalp 5n, St Moritz 6n, Venice 5n; the Glacier and Bernina Express are the "
        "point of the shape. GBP 2,367 is the Swiss Travel Pass, the St Moritz-Venice "
        "rail/coach and Venice water transfers (estimates; no fare page was readable). "
        "The same £715 live open-jaw fare applies."
    ),
)

JAPAN_BUSINESS = PackageOption(
    key="japan_business",
    label="Japan: Tokyo and Okinawa (Business, 11h40 nonstop each way)",
    option="japan",
    cabin=BUSINESS,
    adults=5,
    nights=12,
    legs=(
        FlightLeg("LHR", "HND", 11.7, cabin=BUSINESS),
        FlightLeg("HND", "OKA", 2.5, cabin=ECONOMY),
        FlightLeg("OKA", "HND", 2.5, cabin=ECONOMY),
        FlightLeg("HND", "LHR", 11.7, cabin=BUSINESS),
    ),
    stays=(
        HotelStay("Tokyo 5-star hotel (Shinjuku / Marunouchi)", "Tokyo", 5, (3, 2),
                  board="bed and breakfast", total_gbp=3_150.0),
        HotelStay("Okinawa beach resort (Onna / Chatan)", "Okinawa", 7, (3, 2),
                  board="bed and breakfast", total_gbp=3_850.0),
    ),
    total_gbp=27_378.0,
    extras_gbp=2_050.0,
    notes=(
        "Tokyo 5n, Okinawa 7n after the tsuyu, so the rainy-season warning is avoided where "
        "it matters. The 11h40 London-Tokyo nonstop is over eight hours, and no routing to "
        "Japan keeps an Economy sector under eight, so this is the one option priced in "
        "Business; the domestic hop has no business cabin. GBP 2,050 covers Haneda-Okinawa "
        "returns and rail/transfers. The £18,328 is the live Business fare for five read "
        "on 29 Nov 2026."
    ),
)

KENYA_ECONOMY = PackageOption(
    key="kenya_economy",
    label="Kenya: Masai Mara and Diani beach (Economy, via Doha)",
    option="kenya",
    cabin=ECONOMY,
    adults=5,
    nights=13,
    legs=(
        FlightLeg("LHR", "DOH", 6.75),
        FlightLeg("DOH", "NBO", 5.0),
        FlightLeg("NBO", "UKA", 1.2),
        FlightLeg("UKA", "NBO", 1.2),
        FlightLeg("NBO", "DOH", 5.0),
        FlightLeg("DOH", "LHR", 6.75),
    ),
    stays=(
        HotelStay("Masai Mara tented camp", "Masai Mara", 4, (3, 2),
                  board="full board, game drives included", total_gbp=4_200.0),
        HotelStay("Diani beach resort", "Diani", 9, (3, 2),
                  board="bed and breakfast", total_gbp=3_600.0),
    ),
    total_gbp=17_800.0,
    extras_gbp=3_100.0,
    notes=(
        "Mara 4n, Diani 9n; every sector is 6h45 or less via Doha, so no stopover is "
        "booked. GBP 3,100 is the Nairobi-Mara and Nairobi-Ukunda light aircraft plus "
        "conservancy fees and transfers. The £6,900 is the live Economy fare for five "
        "read on 29 Nov 2026."
    ),
)

MAURITIUS_ECONOMY = PackageOption(
    key="mauritius_economy",
    label="Kruger and Mauritius (Economy, 2 nights Accra each way)",
    option="mauritius",
    cabin=ECONOMY,
    adults=5,
    nights=9,
    legs=(
        FlightLeg("LHR", "ACC", 6.9),
        FlightLeg("ACC", "JNB", 6.33, stopover=_ACCRA),
        FlightLeg("JNB", "MRU", 4.2),
        FlightLeg("MRU", "JNB", 4.2),
        FlightLeg("JNB", "ACC", 6.33),
        FlightLeg("ACC", "LHR", 6.9, stopover=_ACCRA),
    ),
    stays=(
        HotelStay("Greater Kruger private reserve lodge", "Greater Kruger", 3, (3, 2),
                  board="full board, game drives included", total_gbp=5_190.0),
        HotelStay("Mauritius beach resort", "Mauritius", 6, (3, 2),
                  board="half board", total_gbp=3_900.0),
    ),
    total_gbp=17_340.0,
    extras_gbp=1_950.0,
    notes=(
        "Kruger 3n, Mauritius 6n; Accra splits the long sectors at 6h54 and 6h20 with the "
        "two-night stopover each way, and Johannesburg-Mauritius is 4h12. GBP 1,950 is "
        "transfers plus the four Accra stopover nights; the Johannesburg-Mauritius hop is "
        "inside the £6,300 airfare, which is a planning figure because the live £4,185 "
        "read prices a plain London-Mauritius return, not this stopover ticket."
    ),
)

#: Every catalogued package: African options in both cabins, Central Asia and the beaches in Economy only.
CATALOGUE: tuple[PackageOption, ...] = (
    TANZANIA_ECONOMY,
    TANZANIA_BUSINESS,
    SOUTH_AFRICA_ECONOMY,
    SOUTH_AFRICA_BUSINESS,
    UZBEKISTAN_ECONOMY,
    KAZAKHSTAN_ECONOMY,
    INDONESIA_ECONOMY,
    VIETNAM_ECONOMY,
    THAILAND_ECONOMY,
    MALDIVES_ECONOMY,
    SWITZERLAND_ECONOMY,
    SWISS_ALPS_ECONOMY,
    JAPAN_BUSINESS,
    KENYA_ECONOMY,
    MAURITIUS_ECONOMY,
)

_BY_KEY = {package.key: package for package in CATALOGUE}


def catalogued(option: Optional[str] = None, cabin: Optional[str] = None) -> tuple[PackageOption, ...]:
    """The catalogued packages, optionally for one option and/or one cabin."""
    return tuple(
        package for package in CATALOGUE
        if (option is None or package.option == option) and (cabin is None or package.cabin == cabin)
    )


def package(key: str) -> PackageOption:
    """The catalogued package with this key. Raises ``KeyError`` for an unknown one."""
    return _BY_KEY[str(key)]


def catalogued_errors() -> dict[str, list[str]]:
    """``validate_package`` for every catalogued package, keyed by package key (empty lists pass)."""
    return {p.key: validate_package(p) for p in CATALOGUE}


def options_summary(packages: Sequence[PackageOption] = CATALOGUE) -> list[dict]:
    """One row per option and cabin, for a report or a test: key, cabin, nights, total, validity."""
    return [
        {
            "key": p.key,
            "option": p.option,
            "cabin": p.cabin,
            "nights": p.total_nights,
            "total_gbp": float(p.total_gbp),
            "over_budget": p.budget_capped and float(p.total_gbp) > BUDGET_CAP_GBP,
            "errors": validate_package(p),
        }
        for p in packages
    ]
