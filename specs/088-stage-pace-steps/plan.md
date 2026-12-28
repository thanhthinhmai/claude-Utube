# Plan: 088

Constitution: nothing in `lib/`, no new dependency, no exemption of a check by an agent: the owner approved the new limits on 2026-12-28.

| Requirement | Where |
|---|---|
| FR-001 | `tools/filmcheck/rhythm.py` `STAGE`; `tools/filmcheck/stylerefs.py` `is_stage`, `load` (as What If does, specs/048) |
| FR-002 | `tools/studio/studio/activity.py` `stage`; `tools/studio/studio/web/app.js` `wfAt` reads the job's `now.stage` |
| FR-003 | `tools/filmcheck/tiers.py` `_spoken`, `_voice_bytes`, `voice_fingerprints`; `tools/filmcheck/points.py` |
| FR-004 | `tools/filmcheck/rmanimatic.py` `_last_word`, `problems` |

The limits come from the accepted film of specs/086: 26.8 % silent, shortest shot 0.867 s. The app loads Python once: restart it when no Claude run is active.
