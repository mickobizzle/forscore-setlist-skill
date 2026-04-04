<p align="center">
  <img src="./assets/forScore-setlist-wide.jpg" alt="forScore Setlist Skill" width="100%" />
</p>

<p align="center">
  <strong>Turn a rehearsal order and a remote score folder into an importable forScore® setlist.</strong>
</p>

<p align="center">
  <img alt="platform" src="https://img.shields.io/badge/platform-macOS-0f172a?style=flat-square" />
  <img alt="target" src="https://img.shields.io/badge/target-forScore-57C7FF?style=flat-square" />
  <img alt="source" src="https://img.shields.io/badge/source-Google%20Drive-1a73e8?style=flat-square" />
  <img alt="status" src="https://img.shields.io/badge/status-v1-blue?style=flat-square" />
</p>

## The problem

Choirs and ensembles often distribute updated PDFs in a shared folder, then send rehearsal order by email a few hours before call time. The musician still has to figure out what is new, what has already been renamed inside forScore, what belongs in tonight's order, and how to get that order into a clean importable setlist without missing anything.

`forscore-setlist-skill` packages that workflow into a reusable, auditable skill for Codex-style agents.

> `forScore®` is a trademark of forScore, LLC. This project is independent and is not affiliated with or endorsed by forScore, LLC.

## What it does

- Reads a rehearsal order from a YAML file or Mail.app.
- Performs a live recursive Google Drive inventory for today-and-future dated folders.
- Detects new folders that were not present on the previous run.
- Matches remote scores against the local forScore library with rename tolerance.
- Imports missing files into forScore's local documents folder.
- Builds an importable `4ss` setlist file in the intended order.
- Optionally repairs imported setlist order in the forScore database after import.

## What v1 covers

- macOS
- local forScore install
- Google Drive as the remote source
- dated Google Drive folders
- manual order YAML input
- Mail.app parsing for structured rehearsal emails
- hard failure when live Drive listing is unavailable

## What v1 does not try to cover

- Windows
- direct iPad-only workflows
- flat-folder Google Drive profiles
- Dropbox, OneDrive, or iCloud adapters
- non-forScore score managers
- perfect free-text piece disambiguation in every repertoire

## Repo layout

```text
forscore-setlist-skill/
├── README.md
├── assets/
│   ├── forScore-setlist.jpg
│   └── forScore-setlist-wide.jpg
└── forscore-setlist-skill/
    ├── SKILL.md
    ├── agents/openai.yaml
    ├── assets/sample-config.json
    ├── references/
    │   ├── configuration.md
    │   └── workflow.md
    └── scripts/
        ├── forscore_sync_common.py
        ├── drive_sync.py
        ├── build_4ss.py
        ├── mail_to_order.py
        └── repair_setlist_order.py
```

## Quick start

1. Put the skill folder somewhere Codex can discover it.
2. Copy [`sample-config.json`](./forscore-setlist-skill/assets/sample-config.json) and fill in your paths and Google Drive folder id.
3. Run a live Drive sync:

```bash
python3 forscore-setlist-skill/scripts/drive_sync.py --config /path/to/config.json
```

4. Build an importable `4ss` from a rehearsal order YAML:

```bash
python3 forscore-setlist-skill/scripts/build_4ss.py \
  --config /path/to/config.json \
  --order /path/to/order.yaml
```

5. Open the resulting `4ss` in forScore.
6. If import order is scrambled, use the optional order-repair helper.

## Safety

- The skill expects a live Google Drive listing for each run. It does not treat stale cached inventory as good enough.
- The order-repair script touches only setlist-link rows and creates a backup first.
- Ambiguous matches are surfaced instead of silently forced.

## License

MIT
