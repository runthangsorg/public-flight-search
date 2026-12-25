# Security: the threat model

For anyone who changes this repository. It says what is protected, what is untrusted and what is already decided.
Each line points to the file that holds the fact. The rules themselves are in [`AGENTS.md`](../AGENTS.md).

## What we protect

- Personal data: names, addresses, contact details, party and trip details (`AGENTS.md`, "Never commit").
- The encrypted Actions secrets: mail login, recipient, private configuration and the deploy key for the private data
  repository (`README.md`, "Runtime configuration"). The deploy key can write.
- The truth of a price. The engine never invents one (`README.md`, "Evidence semantics").

## From whom

- Anyone on the internet. The code, the history, the pull requests and the Actions logs are public for good.
- A pull request from a fork, or a changed third-party action, that tries to reach a secret.
- A page that we read. It can hold wrong prices, hostile text or a hostile link.

## What enters from outside, and is untrusted

| Input | Where it enters | How it is held |
| --- | --- | --- |
| Google Flights pages | `google_flights.py`, `business_deals.py` | A challenge page is a wall and gives no price. A run stops after repeated walls (`docs/business-deals.md`) |
| Curator pages and their redirects | `curated_leads.py` | `https` only, size limit, redirects read but not followed. Shown as an idea, never as a card |
| Evidence files from the private data repository | `live_verify.py`, `hotel_evidence.py`, `package_evidence.py` | Each record is checked again for party, dates, age and basis. A bad record is skipped with a reason |
| `--source` | `io.py` | A local file or `https`, with a time limit and a byte limit |
| Text and links in an e-mail | `holiday_digest.py`, `holiday_email.py` | Escaped before they reach the HTML |

## Controls that exist

- Workflows have `contents: read`. Actions are pinned to a commit. There is no `pull_request_target`, no artifact
  upload and no browser install. `tests/test_repository_policy.py` fails on `contents: write`, `pull_request_target`, an artifact
  upload or a browser install in any workflow. It does not check each file for `contents: read` or pinned actions, and it
  checks triggers only for the two holiday planners. Read a changed workflow by eye.
- Production workflows have no pull request trigger. A pull request runs `ci.yml`, which has no secrets.
- The tests run before the first step that uses a secret.
- In Actions, with a private configuration, `business-deals --dry-run` prints only the count of deals in the public log
  (`docs/business-deals.md`).
- Private evidence and stopover files are in `.gitignore`. `.gitleaks.toml` keeps every default rule.
- A manual July dispatch sends only with `dry_run` false and `send_to_owner` true (`july-holiday-planner.yml`).

## Accepted, so do not argue it again

- The repository is public by design. A clean push needs no extra approval (`AGENTS.md`, "Before you push").
- The July and December example configurations are committed, and July is priced from the example when no secret exists
  (`README.md`).
- The `operator_key` match in gitleaks is a false alarm (`.gitleaks.toml`).
- The jobs run on free shared runners and read fares there at a slow pace. A wall is reported and never solved, and no
  account is used (`docs/business-deals.md`).

## Real blockers: stop and do not merge

- Any item from the "Never commit" list in `AGENTS.md`, in a file, a log, a test or an artifact.
- A write permission or a pull request trigger on a workflow that has secrets (see "Controls that exist"), or a
  self-hosted runner (`AGENTS.md`).
- A test or a preview that can send. Always pass `--dry-run` (`AGENTS.md`, "Acting for the owner").
- A blocked page that became a price, or a live price with no whole-party evidence (`README.md`, "Evidence semantics").

## Not decided yet

- How a stranger should report a security problem in private. No route is recorded.
- Whether a secret scan runs in CI. The gitleaks configuration exists, but `ci.yml` does not run it.
