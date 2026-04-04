# Workflow

## Live sync

Run:

```bash
python3 scripts/drive_sync.py --config /path/to/config.json
```

Outputs:
- `drive_sync_report.md`
- `drive_sync_inventory.json`
- `drive_sync_state.json`

## Build the setlist

Prepare an order YAML, then run:

```bash
python3 scripts/build_4ss.py --config /path/to/config.json --order /path/to/order.yaml
```

This writes a `.4ss` file into the configured output directory.

## Import into forScore

Open the generated `.4ss` in forScore.

## Repair order if needed

```bash
python3 scripts/repair_setlist_order.py \
  --config /path/to/config.json \
  --setlist-title "ASE Rehearsal 2026-04-01" \
  --order /path/to/order.yaml
```

This script:
- creates a DB bundle backup
- finds the imported setlist
- maps each requested score path to its setlist-link row
- rewrites only `ZCYLON.ZSHUFFLE`
