# Implementation Plan: Style learning on the GPU

**Branch**: `066-gpu-learn` | **Date**: 2026-12-14 | **Spec**: [spec.md](spec.md) | Level: Light

## Summary
One optional install (`sh bin/studio deps gpu-learn`) puts CUDA builds of torch/torchaudio (cu128, needed for the
RTX 50xx Blackwell generation) and the NVIDIA cuBLAS/cuDNN wheels (for faster-whisper's CTranslate2) into
`tools/.venv`. A small module `tools/style-learn/sl/device.py` picks the device for each model: `cuda` when torch (or
CTranslate2) sees a GPU, a tiny test op runs and there is enough free memory; `cpu` otherwise, or when
`STUDIO_DEVICE=cpu`. It prints one line to stderr (`device: cuda · NVIDIA GeForce RTX 5060` or `device: cpu (why)`).
Callers: `sfxlearn.Models` (htdemucs, AST, CLAP), `speech.transcribe` (faster-whisper; the cuBLAS/cuDNN libraries
are preloaded from the wheels before the model loads; a load or run error rebuilds the model on the CPU and redoes
that segment), `cuts2` (TransNetV2).

## Technical Context
Python 3.12 (`tools/.venv`), torch 2.x, demucs, transformers, faster-whisper/CTranslate2 4.x, POSIX sh `bin/studio`.
Tests: `sh tests/learn/run.sh` (unittest, no GPU: torch/ctranslate2 are faked).

## Constitution Check
- VI (lib/ untouched): yes, only `tools/` and `bin/studio`.
- No paid services; no change to film output. Renders keep the GPU first: the learning step checks free GPU memory
  and falls back to the CPU instead of competing with a render.

## Files
- `tools/requirements-gpu-learn.txt` (new)
- `bin/studio`: `deps gpu-learn` (refuses without `nvidia-smi`; verifies `torch.cuda.is_available()` and a matmul after install)
- `tools/style-learn/sl/device.py` (new): `torch_device(min_free_gb)`, `whisper_device()`, `preload_cuda_libs()`, `say()`
- `tools/style-learn/sl/sfxlearn.py`, `speech.py`, `cuts2.py`: use it
- `tests/learn/test_device.py` (new)
- `tools/CLAUDE.md`, `bin/studio` help: one line each
