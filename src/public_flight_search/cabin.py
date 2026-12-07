"""Cabin policy: any flight leg over 8 hours is BUSINESS; shorter legs may be ECONOMY.

**Rule 4, 2026-11-08, verbatim, the rule in force:**

> reject economy where a leg is more than 8hrs, has to be business.

``economy_allowed`` holds it: an Economy read is offered only when every leg is shown to be 8 hours or less, and a
priced itinerary whose only read has an economy leg over 8 hours is not offered at that price. It overrides the
earlier 8 Nov "business only when it is a deal" gate for legs over 8 hours; the quality-carrier list stays (Kenya
Airways and Ethiopian are on it). Rules 1-3 below are the history it supersedes.

Three owner rules, each narrowing the one before it.

**Rule 1, 2026-09-28:** no premium economy anywhere, and BUSINESS only for a
flight OVER 8 hours from London; everything else is ECONOMY. The boundary
lives here, in code, not in each config: a config can no longer price a
four-hour hop in Business (the July 2027 example did, for six destinations,
and put two more in premium economy).

**Rule 2, 2026-10-04, verbatim:**

> you should only quote business class for direct flights, else always quote
> economy for when its 1 stopover (and we are staying at the stopoever, e.g.
> stop at oman on way out 2d, go thailand, then return 2d oman or maybe doha
> 2d).

**Rule 2 added a necessary condition to rule 1: the flight must be NONSTOP.**
A one-stop journey was ECONOMY however long it took, a two-centre trip was
ECONOMY, a hub-stopover itinerary (two nights at the hub each way) was
ECONOMY, and so was any nonstop of 8 hours or less. The owner confirmed the
short end of the band in the same breath: "all under 8 hours is economy" and
"doha and muscat economy is fine" — which is what rule 1 already said, and
which rule 2 left standing. The 8.0 hour boundary stays a single constant,
``BUSINESS_FLIGHT_HOURS``.

**Rule 3, 2026-11-03, verbatim:**

> business class is only really needed if leg of flight is more than 8hr or
> the stopover is not overnight, else economy is fine (e.g. qatar airways
> stopover to CPE, indonesia, etc.)

**Rule 3 supersedes rule 2's "nonstop only" condition.** What matters is the
LONGEST SINGLE LEG and the STOPOVER, not the number of stops: a one-stop
journey whose legs are short and whose connection is a couple of hours is
BUSINESS (the traveller is in a seat for a long day with no night's rest),
while a hub-stopover itinerary whose legs are each 8 hours or less stays
ECONOMY even though the whole journey runs to 30 hours, because the night is
spent on the ground. ``business_justified`` holds the rule and
``OVERNIGHT_STOPOVER_HOURS`` the ground-time boundary; a leg must be over
``BUSINESS_FLIGHT_HOURS`` (strictly), so 8.0 exactly stays ECONOMY.

The destination-level derivation below still follows rule 2, not rule 3: a
destination carries one ``flight_hours`` figure and no leg or connection
data, so it cannot tell a two-hour change from a night at the hub. Rule 3 is
applied where the legs are actually known (the business-deals watcher, which
reads them off the card), and this file deliberately does not guess them from
a single total.

The cabin is derived from two facts per destination:

* ``nonstop_from_london`` — whether a London nonstop service exists **on the
  trip's dates**. This is a destination-level, SEASONAL fact (a route that
  flies October to April is not nonstop in July), which is why it lives in the
  config rather than only in a table here. ``nonstop_source`` records who said
  so and when it was read, so the claim is auditable.
* ``flight_hours`` — the nonstop block time where one exists, otherwise the
  fastest standard one-stop through journey (both flights plus a minimum
  connection), because that is the time actually spent getting there. Taking
  only the London leg would call Phuket-via-Doha a 6h45 "short haul".

**UNKNOWN MEANS NOT NONSTOP, therefore ECONOMY.** A destination whose config
says nothing about a nonstop is quoted as economy, never as business.
Guessing business is exactly how the old bug priced short hops in Business,
and "we did not check" is not evidence that a nonstop exists.

8.0 exactly is not OVER eight hours, so it is ECONOMY; the pinned boundary
tests are 7.9 -> ECONOMY and 8.1 -> BUSINESS, both with a nonstop stated.
"""

from __future__ import annotations

from typing import Any, Optional, Sequence

BUSINESS_FLIGHT_HOURS = 8.0  # strictly greater-than
#: Rule 3's stopover boundary: ground time this long counts as an overnight stopover, so the journey has had a
#: night's rest and needs no business seat. The owner said "overnight"; ground time is the test the code can make,
#: and eight hours is the same boundary the hour rule already uses.
OVERNIGHT_STOPOVER_HOURS = 8.0
LONG_HAUL_CABIN = "BUSINESS"
SHORT_HAUL_CABIN = "ECONOMY"
#: Banned outright by the same rule AS A DESTINATION'S HEADLINE/DERIVED CABIN.
#: Legacy configs that still name it load (the live December secret predates
#: the rule) but it is never priced as the headline. Owner direction
#: 2026-09-30 added a Premium Economy row to the per-card "Flight options"
#: comparison (holidays.py's _flight_options) alongside Business and Economy —
#: that is a reader-visible comparison line, never a destination's own
#: cabin_class/watch cabin, so it does not reopen the bug this rule fixed.
BANNED_CABINS = frozenset({"PREMIUM_ECONOMY"})

#: Built-in London flight hours per destination key, used when a config
#: destination carries no ``flight_hours`` of its own (legacy configs, such as
#: the live December secret until it is reloaded). Every committed example
#: carries its own hours and a ``flight_hours_source``; this table mirrors
#: them. Approximate scheduled times, rounded to the nearest few minutes.
DEFAULT_FLIGHT_HOURS_LHR: dict[str, float] = {
    # Nonstop short/medium haul from London
    "malta": 3.25,
    "taghazout": 3.75,       # AGA
    "madeira": 3.75,         # FNC
    "lanzarote": 4.0,        # ACE
    "fuerteventura": 4.25,   # FUE
    "tenerife": 4.5,         # TFS
    "gran_canaria": 4.5,     # LPA
    "antalya": 4.5,          # AYT
    "paphos": 4.75,          # PFO
    "cairo": 5.0,            # CAI
    "hurghada": 5.25,        # HRG
    "cape_verde": 6.0,       # SID
    "doha": 6.75,            # DOH
    "muscat": 7.33,          # MCT, the one near the line: 7h10-7h20 typical
    # Far East, nonstop from London
    "phuket": 12.17,         # Virgin Atlantic seasonal nonstop from 2026-10-18
    "singapore": 13.0,
    "japan": 14.25,          # Tokyo HND/NRT, routed around Russian airspace
    # Far East, no nonstop: fastest standard one-stop through journey
    "krabi": 14.5,           # via BKK
    "phu_quoc": 15.0,        # via BKK or SGN
    "da_nang": 15.0,         # via BKK/HAN/SGN; serves Hoi An
    "langkawi": 15.5,        # via KUL
    "penang": 15.5,          # via KUL
    "kota_kinabalu": 17.0,   # via KUL
    "bali": 17.25,           # via SIN
    # July long-haul beach keys: fastest protected one-stop journey Google
    # Flights listed for LHR 20 Jul 2027 (read 2026-09-29).
    "khao_lak": 14.5,        # HKT via BKK (THAI 14h30); then ~1h40 by road
    "koh_samui": 14.92,      # USM via BKK (EVA Air + Bangkok Airways 14h55)
    "koh_phangan": 14.92,    # USM as above, then the resort boat (~40 min)
    "lombok": 24.0,          # LOP via SIN (Singapore Airlines + Scoot, 24h)
    # Africa and Mexico (Google Flights, LHR, read 2026-09-29).
    "zanzibar": 11.67,       # ZNZ via ADD (Ethiopian 11h40 Dec; 11h55 Jul)
    "mauritius": 14.42,      # MRU via CDG (Air France + Air Mauritius 14h25); no nonstop listed
    "riviera_maya": 11.02,   # CUN nonstop (Virgin Atlantic 11h01) — that service
                              # ends 11 Apr 2027, so a July config states its own
                              # connected hours rather than inheriting this one
    "okinawa": 16.5,         # OKA via Tokyo: no London nonstop, 2h40 domestic
                              # hop, about 16h30 door to door (read 2026-10-04)
    # July 2027 owner list (brief 2026-10-17): safari, Kenya, South Africa,
    # Mauritius, Seychelles and Hokkaido. Same door-to-door convention.
    "serengeti": 11.0,       # JRO via DOH or ADD, then a light-aircraft hop to the lodge airstrip
    "masai_mara": 11.5,      # NBO nonstop, then a light-aircraft hop to the Mara
    "diani": 12.5,           # LHR-NBO nonstop, a hop to MBA, then the road south
    "kruger": 13.0,          # JNB nonstop, then a light aircraft or road to the lodge
    "cape_town": 11.5,       # CPT nonstop (BA 7 weekly, 10 later in 2027; Virgin Atlantic)
    "seychelles": 13.5,      # SEZ via DXB, DOH or CDG; no year-round London nonstop
    "hokkaido": 17.0,        # CTS via HND, then a 1h35 domestic hop
    "beijing": 16.5,         # PEK via AMM (Royal Jordanian): LHR-AMM about 4h50, AMM-PEK about 9h, plus the connection; estimate, not live-checked
    # Gili Islands (brief 2026-10-31): LOP flight only, the boat stated in
    # the config's flight_hours_source (koh_phangan precedent above).
    "gili_islands": 24.0,    # LOP via SIN (Singapore Airlines + Scoot, 24h), then the boat (~15 min private to Gili Trawangan, ~40 min by public fast boat)
}


#: Destination keys whose London service is a YEAR-ROUND nonstop, for configs
#: that carry no ``nonstop_from_london`` of their own. Deliberately small.
#:
#: This table may hold year-round facts only, because a nonstop that runs for
#: part of the year is not a year-round fact: a legacy config naming Phuket
#: without the field must price ECONOMY (the season is unknown, and unknown
#: means not nonstop), and one naming Cancun — whose Virgin Atlantic service
#: ends 11 Apr 2027 — must too. Every destination that needs business states
#: its own ``nonstop_from_london`` with a ``nonstop_source``.
#:
#: Everything in here is under 8 hours from London and therefore already
#: ECONOMY under the hour rule, so the set never changes an answer today. It
#: exists so a legacy config's nonstop claim stays TRUE rather than
#: accidentally inverted if the hour boundary ever moves.
YEAR_ROUND_NONSTOP_LHR: frozenset[str] = frozenset({
    "malta", "taghazout", "madeira", "lanzarote", "fuerteventura",
    "tenerife", "gran_canaria", "antalya", "paphos", "cairo", "hurghada",
    "cape_verde", "doha", "muscat",
})


def business_justified(leg_hours: Sequence[float], connection_hours: Sequence[float]) -> bool:
    """Rule 3: BUSINESS when any leg is over 8 h, or a long journey has no overnight stopover.

    ``leg_hours`` is each flight leg's block time and ``connection_hours`` the ground time at each connection
    (``len(connection_hours) == len(leg_hours) - 1`` for a complete journey). Callers with incomplete data must
    not call this: ``has_leg_data`` says whether they have it, and the fallback is the total-duration test.

    A nonstop over 8 h qualifies on its first leg. A journey over 8 h with a connection qualifies unless EVERY
    connection is an overnight stopover, which is the Qatar-to-Cape-Town shape the owner named — economy is fine
    when the stop is a night. A journey of 8 h or less is never business, and 8.0 h exactly is not over 8 h.
    """
    legs = [float(hours) for hours in leg_hours]
    connections = [float(hours) for hours in connection_hours]
    if any(hours > BUSINESS_FLIGHT_HOURS for hours in legs):
        return True
    if sum(legs) + sum(connections) <= BUSINESS_FLIGHT_HOURS:
        return False
    return any(hours < OVERNIGHT_STOPOVER_HOURS for hours in connections)


def economy_allowed(leg_hours: Sequence[Optional[float]]) -> bool:
    """Rule 4 (owner, 8 Nov 2026): Economy only when EVERY leg is shown to be 8 hours or less.

    "reject economy where a leg is more than 8hrs, has to be business." A leg whose length nobody could measure
    (``None``) is not shown to be short, an empty journey shows nothing, and 8.0 exactly is not over 8.
    """
    legs = list(leg_hours)
    return bool(legs) and all(hours is not None and float(hours) <= BUSINESS_FLIGHT_HOURS for hours in legs)


def has_leg_data(leg_hours: Any, connection_hours: Any) -> bool:
    """True when a journey's legs AND connections are known well enough to apply rule 3.

    Both are needed. Two legs with no connection time could be an overnight stop or a ninety-minute change, and
    guessing either way prices the wrong cabin, so incomplete data falls back to the total-duration test.
    """
    try:
        legs = tuple(float(hours) for hours in leg_hours)
        connections = tuple(float(hours) for hours in connection_hours)
    except (TypeError, ValueError):
        return False
    if not legs or any(hours <= 0 for hours in legs) or any(hours < 0 for hours in connections):
        return False
    return len(connections) == len(legs) - 1


def cabin_for_flight_hours(
    flight_hours: Any, nonstop_from_london: Any = None
) -> str:
    """Derive the cabin: BUSINESS only on a NONSTOP flight over 8.0 h.

    ``nonstop_from_london`` is the owner's second condition (2026-10-04). It
    defaults to ``None``, which is UNKNOWN, and unknown means NOT nonstop: a
    one-stop journey is ECONOMY however long it takes. That default is the
    safe direction on purpose — it is the failure this rule exists to stop.

    Rule 3 (2026-11-03) does not reach this function: a destination-level
    ``flight_hours`` is one number with no legs and no connection, so the
    nonstop condition stays the only safe reading here. Where legs are known,
    ``business_justified`` decides instead; see the module docstring.
    """
    if flight_hours is None:
        raise ValueError("flight_hours is required to derive a cabin")
    try:
        hours = float(flight_hours)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"flight_hours is not a number: {flight_hours!r}") from exc
    if hours <= 0:
        raise ValueError(f"flight_hours must be positive, got {hours}")
    if not _states_nonstop(nonstop_from_london):
        return SHORT_HAUL_CABIN
    return LONG_HAUL_CABIN if hours > BUSINESS_FLIGHT_HOURS else SHORT_HAUL_CABIN


def _states_nonstop(value: Any) -> bool:
    """True only when the value says YES, in the shapes a config may use.

    ``None`` and every non-boolean spelling are UNKNOWN, and unknown is
    False. ``True``/``"true"`` are the only answers that promote a route to
    business, so a typo reads as economy rather than as a claim nobody made.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() == "true"
    return False


def resolve_flight_hours(key: str, explicit: Optional[float]) -> Optional[float]:
    """The destination's own hours, else the built-in table, else None."""
    if explicit is not None:
        return float(explicit)
    return DEFAULT_FLIGHT_HOURS_LHR.get(str(key or "").lower())


def resolve_nonstop_from_london(key: str, explicit: Any) -> bool:
    """Whether a London nonstop exists for this destination. Unknown = False.

    A config's own ``nonstop_from_london`` wins whenever it says anything at
    all. Only when it says nothing does the year-round table apply, and that
    table carries year-round services only — so a seasonal nonstop has to be
    stated by the config that knows its season.
    """
    if explicit is not None:
        return _states_nonstop(explicit)
    return str(key or "").lower() in YEAR_ROUND_NONSTOP_LHR


def is_long_haul_route(hours: Any) -> bool:
    """True when the London journey is over 8 hours, whatever cabin it prices.

    Deliberately separate from the cabin. "Long haul" answers "is this a long
    flight?", and a one-stop Zanzibar at 11h40 is one; "Business" answers "what
    do we quote?", and the owner quotes Economy for it (2026-10-04). The report
    shows its flight-option comparison on long-haul ROUTES — the two-nights-at
    the-hub stopover rows are the point of that comparison, and the owner's own
    rule is to fly one — while the Business row appears only on the routes it
    quotes Business for.
    """
    if hours is None:
        return False
    try:
        return float(hours) > BUSINESS_FLIGHT_HOURS
    except (TypeError, ValueError):
        return False


def is_long_haul_destination(destination: Any) -> bool:
    """``is_long_haul_route`` for a loaded destination, using resolved hours."""
    return is_long_haul_route(
        resolve_flight_hours(
            getattr(destination, "key", ""),
            getattr(destination, "flight_hours", None),
        )
    )


def destination_cabin(destination: Any) -> str:
    """The one cabin the report prices for this destination.

    Follows rules 1 and 2, not rule 3: a destination says how long the journey
    is, never how long each leg is or where it changes, so it cannot be read
    under rule 3 without guessing (see ``business_justified``).

    Raises ``ValueError`` for a destination with no hours of its own and no
    built-in entry: guessing a cabin is how a short hop got priced in
    Business.
    """
    key = getattr(destination, "key", "")
    hours = resolve_flight_hours(key, getattr(destination, "flight_hours", None))
    return cabin_for_flight_hours(
        hours,
        resolve_nonstop_from_london(
            key, getattr(destination, "nonstop_from_london", None)
        ),
    )