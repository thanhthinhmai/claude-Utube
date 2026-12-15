# Tasks: Style learning on the GPU

- [X] T001 [US1] Add tools/requirements-gpu-learn.txt (torch, torchaudio from the cu128 index; nvidia-cublas-cu12, nvidia-cudnn-cu12 9.x)
- [X] T002 [US1] Add `deps gpu-learn` to bin/studio: refuse without an NVIDIA GPU (nvidia-smi), install through deps_tiers, verify CUDA works; help line
- [X] T003 [US1] Add tools/style-learn/sl/device.py: torch_device, whisper_device, preload_cuda_libs, STUDIO_DEVICE=cpu, one-line report
- [X] T004 [US1] tools/style-learn/sl/sfxlearn.py: Models on the chosen device (htdemucs apply_model, AST, CLAP inputs and models), CPU fallback on CUDA errors
- [X] T005 [US1] tools/style-learn/sl/speech.py: faster-whisper on the chosen device, rebuild on CPU on load/run error
- [X] T006 [US1] tools/style-learn/sl/cuts2.py: TransNetV2 on the chosen device
- [X] T007 [US1] tests/learn/test_device.py: device choice, STUDIO_DEVICE=cpu, fallback on errors, low memory (fakes, no GPU)
- [X] T008 Run the GPU install on the owner's machine; time learn sfx/transcribe GPU vs CPU on ifnation-reborn (SC-001, SC-002); GPU vs CPU agreement on a 2-min clip (SC-003)
- [X] T009 Run the 5 test suites; tools/CLAUDE.md line

## Results (2026-12-14, RTX 5060, ifnation-reborn v01, 18 min 16 s)
- SC-001: learn sfx CPU 29 min 02 s → GPU 2 min 24 s (12×). On a 2-min clip: 209 s → 25 s (8×). Whisper on the clip 26 s → 6 s; whole video on the GPU 52 s.
- SC-002: Whisper runs on the GPU (`device: cuda · Whisper float16`), no libcublas error.
- SC-003 (2-min clip, GPU vs CPU): events 168/168 within ±0.05 s, sure 38/38 with the same label, silences 6/6; words 98.6 % the same, 99.7 % of starts within 0.1 s.
- Found on the way: demucs `apply_model` shifts the input by a random amount (shifts=1), so even two CPU runs differed (~8 % of events, 1/3 of the sure ones). The shift is now seeded (`SEP_SEED`), GPU run twice = identical. TF32 turned off as well (no visible effect on its own).
- Tests: learn 176 (3 fake-torch failures after the TF32 change, test fixed: 13/13), run.sh 87/87, filmcheck, remotion, render all OK.
