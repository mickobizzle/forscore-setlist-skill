---
name: forscore-setlist-skill
description: Build an importable forScore setlist from a rehearsal order plus a live Google Drive score inventory on macOS. Use when the user wants to sync choir or ensemble scores, reconcile renamed local forScore files against remote titles, generate a 4ss setlist, or optionally repair the imported setlist order in the forScore database.
---

# forScore Setlist Skill

Use this skill when a musician has:
- a local forScore library on macOS
- a rehearsal or service order
- a Google Drive folder containing source scores
- a need to import a clean ordered setlist into forScore

## Workflow

1. Read the current configuration from `assets/sample-config.json` or a user copy of it.
2. Confirm live Google Drive access before doing anything else.
3. Run `scripts/drive_sync.py` to:
   - inventory today-and-future dated folders recursively
   - detect new folders since the previous run
   - match remote files against the local forScore library with rename tolerance
   - import only missing files
4. Build the ordered `4ss` using:
   - a YAML order file, or
   - `scripts/mail_to_order.py` if the order lives in Mail.app and fits the expected structure
5. Open the generated `4ss` in forScore.
6. If the imported order is scrambled, run `scripts/repair_setlist_order.py`.

## Important rules

- Require a live Drive listing. Do not use cached data as a substitute for the current run.
- Treat ambiguous score matches as unresolved until the user confirms them.
- Prefer the exact local filename that already exists in forScore when a remote file has been renamed.
- Back up the forScore database bundle before writing setlist order changes.
- Rewrite only setlist-link ordering fields. Do not mutate score records.

## Quick commands

```bash
python3 scripts/drive_sync.py --config /path/to/config.json
python3 scripts/build_4ss.py --config /path/to/config.json --order /path/to/order.yaml
python3 scripts/mail_to_order.py --sender "Tom Peterson" --subject "rehearsal" --output /tmp/order.yaml
python3 scripts/repair_setlist_order.py --config /path/to/config.json --setlist-title "ASE Rehearsal 2026-04-01" --order /path/to/order.yaml
```

## References

- Configuration details: `references/configuration.md`
- End-to-end operator flow: `references/workflow.md`
