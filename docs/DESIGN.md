# Design of the e-mails

The only screens here are the e-mails. This page collects the design decisions that are spread over the code and the
tests. Product rules (cabins, board, destinations, evidence) are in [`README.md`](../README.md) and
[`business-deals.md`](business-deals.md). To look at a page, use the `verify` skill in `.agents/skills/verify`.

## Every e-mail

- It must read well on a phone. The at-a-glance table is laid out for a screen 380 pixels wide (`holiday_email.py`,
  `_GLANCE_NOWRAP`).
- Every price says who it is for and what it covers, for example the trip total for the whole party or flights only
  (`tests/test_price_says_what_it_covers.py`, decided 8 Nov 2026).
- "Save" is used only against an earlier price that was really read. A comparison with our own estimate is not a
  saving (`tests/test_no_invented_savings.py`, decided 2 Oct 2026).
- Write "Nonstop" or "1-Stop via" and the city. Never write "Direct" alone (`holiday_email.py`).
- The list of price changes is not printed (`jobs.py`, decided 8 Oct 2026).
- The plain text part has the same order and the same numbers as the HTML (`holiday_email.py`, top of the file).
- Small print is said once, at the foot (`holiday_email.py`, decided 8 Nov 2026).
- Do not use `<details>` or styles on `<body>`. Gmail removes them (`holiday_email.py` and `holiday_digest.py`).
- Gmail cuts a page near 102 KB. The body limit is 96,000 bytes (`holidays.py`, `EMAIL_HTML_BUDGET_BYTES`). If
  a card is left out for size, the page says so (`tests/test_email_size_budget.py`). The full detail travels as one attached
  HTML file.

## The July e-mail (`holiday_digest.py`)

- Confirmed prices only. No estimate, no range and no "no reads loaded" line in the body (decided 8 Nov 2026).
- A holiday priced in full is a card. One with its flights and some of its stays priced is a card with the badge "Partly
  priced" (22 Nov 2026). One with no priced stay, or over the ceiling, is only a name in the list at the end.
- If every holiday is only partly priced, no e-mail goes out (`jobs.py`, "proper full or nothing").
- One card holds the total, what it is made of, the budget and the stays day by day, with a seller and a link for each
  (decided 14 Nov 2026).
- Cards are grouped by region in a fixed order. In a region, the ones inside the budget come first, then the cheapest.
- Light background with dark text. The colours are the constants above `_chip` in `holiday_digest.py`: grey text
  for detail, green for "fits", amber for a warning. The body stays under 90,000 bytes (tested).

## The December e-mail (`holiday_email.py`)

- One number per card: the door to door total for the whole party.
- At most three reasons, three links and two warnings on a card (`MAX_WHY_LINES`, `MAX_LINKS`, `MAX_WARNINGS`).
- An estimate is labelled as an estimate, and the age of a read is shown in words.
- The page is dark with light text. Amber is only for an estimate, an old read or a warning.

## The business deal e-mail

- Silence is the normal result. It goes out only for a real deal ([`business-deals.md`](business-deals.md)).

## Not decided yet

- Whether December should take the light July design. Each file states its own colours, and no file says which one wins.
