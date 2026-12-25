---
name: verify
description: Check a change in public-flight-search before you say that it works. Use after any edit to src, tests, examples, workflows or docs here, and before a push. It says which offline check fits the change, how to look at the holiday e-mail without sending it, and which commands must never run as a check because they send mail or read fare sites live.
---

# Verify a change

Run everything from the repository root. The package needs only Python 3.10 or newer. Start from the
quickest check that covers your change, then go down the list. Say what you ran and what it printed.

```bash
export PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1
```

## 1. Always (under a second)

```bash
python3 -m unittest discover -s tests -p "test_repository_policy.py"
```

This holds part of the public repository rules: no write permission, no uploads, and no e-mail address or postcode in
the README, `src`, `examples` or the workflows. It does not check each workflow for `contents: read` or pinned actions,
so read a changed workflow by eye. It does not read `docs`, `tests` or `tools`, so read your own diff there for the
payload list in `AGENTS.md`.

## 2. The change you made

| Change | Quickest check |
| --- | --- |
| One module | `python3 -m unittest discover -s tests -p "test_holiday_digest.py"`, with the test file for that module |
| Offer filter or command line | `python3 -m public_flight_search --source examples/offers.json --max-results 2` prints two synthetic offers |
| Business deal watch | `echo '[]' > /tmp/offers.json; python3 -m public_flight_search business-deals --dry-run --offers /tmp/offers.json --history /tmp/none.jsonl` prints a line that contains `mail not sent (dry run)`. `--offers` keeps it off the network |
| July fare plan | `python3 -m public_flight_search july-weekly-fares --plan-only` prints the searches and reads nothing |
| What the planners ask for | `python3 -m public_flight_search evidence-contract --config examples/july_holiday_config.json --hunt-config` prints airports, cabins and date pairs |
| Any planner change | `python3 -m public_flight_search july-holiday-planner --dry-run`, or `holiday-planner --dry-run` for December. The last line is JSON: check `"email_sent": false`, `config_season`, `deal_count` and that no `*_error` field has a value |

## 3. Look at the e-mail

A dry run throws the page away. This script keeps it. It never sends.

```bash
python3 .agents/skills/verify/preview.py july /tmp/pfs-july > /dev/null
playwright screenshot --viewport-size=420,900 --full-page file:///tmp/pfs-july/body.html /tmp/pfs-july/body.png
file /tmp/pfs-july/body.png
```

Use `december` for the other planner. Open the picture and read it. Pass: no clipped text, the figures say what
they cover, and the picture is 420 wide. A wider picture means that the page scrolls sideways on a phone.
On 25 Dec 2026 July was 420 wide and December was 620 wide, because of the 570 pixel photos: that is a known
fault, not your change. With no evidence files the July page has no priced card, so the card layout
is proved by `test_holiday_digest.py`. Keep the output outside the repository. The rules are in `docs/DESIGN.md`.

## 4. Before a push

```bash
python3 -m unittest discover -s tests
```

About 2,180 tests in one minute, with no network and no secrets. Pass is `OK`. The `hotel-evidence: skipping`
lines are normal. CI runs the same suite on Python 3.12 (`.github/workflows/ci.yml`).

## Never as a check

- `holiday-planner`, `july-holiday-planner` or `business-deals` without `--dry-run`. They are live and can send.
- `--force-send`, or a workflow dispatch with `dry_run` false. See "Acting for the owner" in `AGENTS.md`.
- `business-deals --dry-run` without `--offers`, `july-weekly-fares` without `--plan-only`, `beyond-fares`,
  `curated-leads` and `tools/hotel_research.py`. They read other people's sites live and slowly, and a site can refuse
  the address. No test needs them.
- Do not put a real configuration or a real evidence file on a command line or in this tree.

## Only a live run can prove

- That a fare page still parses, that the private evidence arrives, and that the mail is delivered. Not run in a cloud
  session: it needs the encrypted Actions secrets. The scheduled runs prove it. Read the run summary afterwards.
- A manual dispatch is the owner's choice. Ask for it. Do not start one to test a layout.
