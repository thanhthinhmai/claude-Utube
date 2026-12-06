# Quickstart: 058-bulk-delete

Automated:
```bash
sh tests/online/run.sh -p "test_bulk_delete.py" -v
```
Expected: films page and styles page tests pass (2 of 3 deleted, the in-use one named; cancel keeps all).

By hand:
```bash
sh bin/studio app start
```
1. Films → point at a film, tick its box → tick a second film → Delete 2 → OK → page shows "Deleted 2." and the films are gone from `~/.local/share/claude-utube/.../films/`.
2. My styles → tick one box → Select all → Delete → Cancel in the dialog → nothing changes.
