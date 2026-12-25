"""Save the holiday e-mail of a dry run as HTML files, so that it can be looked at.

    PYTHONPATH=src python3 .agents/skills/verify/preview.py july OUTDIR
    PYTHONPATH=src python3 .agents/skills/verify/preview.py december OUTDIR

A dry run builds the whole e-mail and then discards it. This script runs the same job with
``dry_run=True`` and keeps a copy of each page. It never sends and never writes history.
OUTDIR must be outside the repository: reports are never committed.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CONFIGS = {"july": "july_holiday_config.json", "december": "dec_holiday_config.json"}
#: The page each planner puts in the body of its e-mail, and the full page it attaches.
PAGES = {
    "july": {"render_digest_html": "body.html", "render_holiday_report_full": "attachment.html"},
    "december": {"render_holiday_report_compact": "body.html", "render_holiday_report_full": "attachment.html"},
}


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in CONFIGS:
        raise SystemExit("usage: preview.py july|december OUTDIR")
    season, out = argv[0], Path(argv[1]).resolve()
    if out == ROOT or ROOT in out.parents:
        raise SystemExit("OUTDIR must be outside the repository")
    out.mkdir(parents=True, exist_ok=True)

    from public_flight_search import jobs

    def keep(name: str, file: str) -> None:
        render = getattr(jobs, name)

        def wrapped(*args, **kwargs):
            html = render(*args, **kwargs)
            (out / file).write_text(html, encoding="utf-8")
            return html

        setattr(jobs, name, wrapped)

    for name, file in PAGES[season].items():
        keep(name, file)
    jobs.run_holiday_planner(dry_run=True, config_path=str(ROOT / "examples" / CONFIGS[season]),
                             expect_season=season)
    for file in PAGES[season].values():
        print(f"{out / file}: {(out / file).stat().st_size} bytes", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
