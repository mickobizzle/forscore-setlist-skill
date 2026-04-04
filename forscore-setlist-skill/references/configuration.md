# Configuration

## Required paths

- `remote.root_id`
  - Google Drive folder id containing dated score folders.
- `local.forscore_documents`
  - Local forScore documents folder on macOS.
- `local.forscore_database`
  - Local forScore SQLite database path.
- `state.output_dir`
  - Where reports, inventories, YAML outputs, and `4ss` files are written.
- `state.tmp_dir`
  - Temporary download location for incoming scores.

## Current remote profile

v1 expects dated Google Drive folders such as:
- `4.2.26 Maundy Thursday 2026`
- `4.3.26 Good Friday 2026`
- `4.5.26 Easter 2026`

Folders dated earlier than today are skipped.

## Order YAML shape

```yaml
title: "ASE Rehearsal 2026-04-01"
items:
  - title: "O vos omnes"
    path: "O Vos Omnes Diego De Las Muelas.Pdf"
  - title: "Hymn 195 - Jesus Lives"
    path: "Hymn 195 Jesus Lives.Pdf"
```

Use the exact local forScore filename in `path`.
