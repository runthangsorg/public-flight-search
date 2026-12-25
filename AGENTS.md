# Agent instructions — public-flight-search

**This repository is PUBLIC.** Everything here is world-readable, permanently,
including anything you commit by accident and later delete. That single fact
drives every rule below.

## Never commit, to this repository, in any form

- Credentials, tokens, API keys, cookies, session or browser-state files.
- PII: real names, email addresses, phone numbers, home addresses, postcodes,
  passport or ID numbers, customer or donor records.
- Tax, financial, health or benefits data.
- Private URLs, captured provider HTML, logs, screenshots, browser profiles.
- Personalised reports, raw provider data, runtime databases, archived media —
  and never upload any of these as workflow artifacts.

Refer to secrets by NAME only (`SMTP_USER`, `REPORT_RECIPIENT`); the values
live in encrypted GitHub Actions secrets. GitHub *variables* are not secret and
may hold only generic booleans and operating limits.

## What this repo is for

Recurring GitHub-hosted compute for the December and July package-holiday planners (July: 2x weekly,
Thursday and Sunday 08:00 UTC, the twice-weekly holiday e-mail: cards, this week's live economy and business fares for every
destination, and the week's best business fares) and the daily business-class deal watch (business-deals.yml; since
9 Nov 2026 it records daily and e-mails on its own only for a fare at least 40% under its route median), on free standard runners (holiday-planner.yml, july-holiday-planner.yml). Keep it that way: no self-hosted
runners, no credentials in the repo, no personalised output committed. The paired flight digest
(flight-digest.yml) was deleted on 2026-09-28 at the owner's instruction — do not reintroduce it
without an owner decision.

## Acting for the owner

The owner's request is the authority to run a job live, send its email or
publish, through the workflow's own inputs. There is no `--send` flag; `--force-send` exists and
is for a send the owner asked for. Manual
workflow dispatches default to `dry_run` true, but the Python commands
`holiday-planner`, `july-holiday-planner` and `business-deals` are live and can
send unless you pass `--dry-run`, so always pass it in a test.

Agents preview a layout with dry runs and screenshots, and never dispatch a live send: a `july-holiday-planner.yml`
dispatch e-mails the owner only with `dry_run` false and `send_to_owner` true, which is the owner's own choice
(three test e-mails reached him on 8 Nov 2026).

## Before you push

- Run the tests and say what actually happened, including failures. The `verify` skill (`.agents/skills/verify/SKILL.md`) has the checks.
- Read `docs/threat-model.md` (threat model, accepted risks) and, for an e-mail change, `docs/DESIGN.md`.
- Stage only the files you changed; never `git add -A` over someone else's
  work-in-progress.
- Scan the diff for the payload list above. The gate is the CONTENT, not the
  destination — pushing to a repo that is public by design is normal and
  pre-authorised, provided the payload is clean.
