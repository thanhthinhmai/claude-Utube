"""specs/066: pick the device for the learning models (torch: demucs, AST, CLAP, TransNetV2; CTranslate2: Whisper).

cuda when the GPU install (`sh bin/studio deps gpu-learn`) is in the venv, a GPU is visible, a tiny op runs on it and
enough memory is free; cpu otherwise, or when STUDIO_DEVICE=cpu. Each choice is said once on stderr, in one line.
"""
import ctypes
import glob
import os
import sys

MIN_FREE_GB = 1.5          # leave the GPU to a render that is already using it
_said = set()
_torch_dev = None


def say(line: str) -> None:
    if line not in _said:
        _said.add(line)
        print(line, file=sys.stderr, flush=True)


def forced_cpu() -> bool:
    return os.environ.get("STUDIO_DEVICE", "").strip().lower() == "cpu"


def torch_device(min_free_gb: float = MIN_FREE_GB) -> str:
    """'cuda' or 'cpu' for torch models, decided once per process."""
    global _torch_dev
    if _torch_dev:
        return _torch_dev
    _torch_dev, why = _pick_torch(min_free_gb)
    say(f"device: {_torch_dev}" + (f" · {why}" if why else ""))
    return _torch_dev


def _pick_torch(min_free_gb):
    if forced_cpu():
        return "cpu", "STUDIO_DEVICE=cpu"
    try:
        import torch
    except ImportError:
        return "cpu", "torch not installed"
    try:
        if not torch.cuda.is_available():
            build = getattr(torch.version, "cuda", None)
            return "cpu", ("no NVIDIA GPU visible" if build else "CPU build of torch (sh bin/studio deps gpu-learn)")
        free, _total = torch.cuda.mem_get_info()
        if free < min_free_gb * 2**30:
            return "cpu", f"GPU busy ({free / 2**30:.1f} GB free)"
        # Full fp32: TF32 (on by default for convolutions) moves the separated layers enough to shift ~1/3 of the
        # sure sound events; with it off the GPU agrees with the CPU (specs/066 SC-003)
        torch.backends.cudnn.allow_tf32 = False
        torch.backends.cuda.matmul.allow_tf32 = False
        x = torch.ones(8, 8, device="cuda")
        float((x @ x).sum().item())
        return "cuda", torch.cuda.get_device_name(0)
    except Exception as e:  # driver, arch (no kernel image), out of memory
        return "cpu", f"GPU failed: {str(e).splitlines()[0][:120]}"


def fallback(why: Exception) -> str:
    """A model failed on the GPU mid-run: the rest of the process uses the CPU."""
    global _torch_dev
    _torch_dev = "cpu"
    say(f"device: cpu · GPU failed: {str(why).splitlines()[0][:120]}")
    return "cpu"


def preload_cuda_libs() -> bool:
    """Load cuBLAS and cuDNN from the nvidia-* wheels so CTranslate2 finds libcublas.so.12 without LD_LIBRARY_PATH."""
    ok = False
    for p in sys.path:
        base = os.path.join(p, "nvidia")
        if not os.path.isdir(base):
            continue
        for pat in ("cublas/lib/libcublasLt.so.*", "cublas/lib/libcublas.so.*", "cudnn/lib/libcudnn*.so.*"):
            for f in sorted(glob.glob(os.path.join(base, pat))):
                try:
                    ctypes.CDLL(f, mode=ctypes.RTLD_GLOBAL)
                    ok = True
                except OSError:
                    pass
    return ok


def whisper_device() -> tuple:
    """(device, compute_type) for faster-whisper: cuda float16, else cpu int8."""
    if forced_cpu():
        say("device: cpu · STUDIO_DEVICE=cpu")
        return "cpu", "int8"
    try:
        import ctranslate2
        n = ctranslate2.get_cuda_device_count()
    except Exception:
        n = 0
    if n < 1:
        say("device: cpu · no CUDA device for Whisper")
        return "cpu", "int8"
    if not preload_cuda_libs():
        say("device: cpu · cuBLAS not installed (sh bin/studio deps gpu-learn)")
        return "cpu", "int8"
    say("device: cuda · Whisper float16")
    return "cuda", "float16"


def whisper_model(name: str):
    """WhisperModel on the chosen device; a load failure on the GPU builds it on the CPU."""
    from faster_whisper import WhisperModel
    dev, ct = whisper_device()
    if dev == "cuda":
        try:
            return WhisperModel(name, device="cuda", compute_type=ct), "cuda"
        except Exception as e:  # noqa: BLE001 — missing library, no kernel for this GPU
            say(f"device: cpu · Whisper on GPU failed: {str(e).splitlines()[0][:120]}")
    return WhisperModel(name, device="cpu", compute_type="int8"), "cpu"
