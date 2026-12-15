# Tasks: Parallel Remotion render and fast self-check (069)

- [X] T001 [US2] `_entry(…, now)` + `pass_all`/`set_point` compute `sigs` once in tools/remotion/selfcheck.py; test counting `sigs` calls in tests/remotion/test_workers.py
- [X] T002 [US1] `engine.workers()` + `DEFAULT_WORKERS` in tools/remotion/engine.py, `set_render_workers()` in tools/filmcheck/editor.py; `config render-workers [<n>]` in tools/filmcheck/cli.py
- [X] T003 [US1] `engine.run_parallel` (bundle first, a browser per group, stage lock) in tools/remotion/engine.py; render.mjs unchanged (tabs gave no speed)
- [X] T004 [US1] render parts and fix shot groups through `run_parallel`, `split_jobs`, `workers N` in the log lines of tools/remotion/fixer.py
- [X] T005 [US1] tests in tests/remotion/test_workers.py: env/config/clamp, bundle first, at most N at once, error after others, split balance
- [X] T006 [US1] measure tabs 1/2/3/4 and browsers 2/3/4 on 3 parts of ifn-full (GPU, after its draft): time, PSNR vs 1 tab, black/freeze; set DEFAULT_TABS; write specs/069-render-parallel/research.md
- [X] T007 docs: tools/remotion/CLAUDE.md, .claude/skills/film-make/SKILL.md, root CLAUDE.md line if needed
- [X] T008 run sh tests/remotion/run.sh, sh tests/filmcheck/run.sh, sh tests/run.sh; check SC-001..003
