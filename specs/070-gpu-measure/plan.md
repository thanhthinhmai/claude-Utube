# Plan 070: learning steps on the GPU

Python in `tools/style-learn/sl/`, torch from the 066 GPU install, device from `sl/device.py`.

| File | Change |
|---|---|
| `sl/cuts2.py` | frames `.to(model device)` before `predict_frames` |
| `sl/gpustats.py` (new) | `Batcher`: per-frame stats for a batch on a torch device, float32/float64 like the CPU code |
| `sl/measure.py` | `_frames()` yields per-frame numbers from the batch path (cuda) or the CPU path |
| `sl/shots.py` | scene-score thread beside the model; `ThreadPoolExecutor` for stills |
| `sl/camlib.py` | `ThreadPoolExecutor(JOBS)` for transitions and shots; `no_shots` list |
| `learn.py` | `cmd_camera` returns 2 on `no_shots` |
| `tests/learn/test_070_gpu.py` | batch == CPU (torch CPU), measure rows equal, cuts2 device, camera exit 2 |

Constitution: no `lib/` change; numbers checked against the CPU path (evidence before style); no paid calls.
