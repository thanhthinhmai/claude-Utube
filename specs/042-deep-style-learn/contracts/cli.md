# CLI (042)

- `sh bin/studio learn fetch <set> … [--max-seconds N|whole]` — default whole for new sets.
- `sh bin/studio learn whole <set>` — back up, switch to whole, reset steps. Prints the backup path.
- `sh bin/studio learn strips <set>` — strips for every shot (resumable).
- `sh bin/studio learn label <set>` — two passes on strips when strips exist; prints agreement % and review sheet path.
  Exit 0 ok; 3 agreement under 85 % (still writes).
- `sh bin/studio learn depth <set>` — measured depth per shot. Exit 3 when the depth model is missing:
  `sh bin/studio deps learn --depth`.
- `sh bin/studio learn palette <set>` — palette, key, colour script.
- `sh bin/studio learn beats <set> --auto` (new) / `--check` (existing).
- `sh bin/studio learn cuts <set> [--set vNN:<t>=keep|drop]` — second detector and review. Exit 3 without the model.
- `sh bin/studio qc depth <film>` — unchanged interface; uses measured depth when the style has it.
