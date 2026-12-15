"""specs/066: device choice for the learning models, with a fake torch and ctranslate2 (no GPU needed)."""
import contextlib
import io
import os
import sys
import types
import unittest
from unittest import mock

import helpers  # noqa: F401  (sys.path)
from sl import device


def fake_torch(available=True, free_gb=6.0, op_fails=None, cuda_build="12.8"):
    t = types.ModuleType("torch")
    t.version = types.SimpleNamespace(cuda=cuda_build)
    t.backends = types.SimpleNamespace(cudnn=types.SimpleNamespace(allow_tf32=True),
                                       cuda=types.SimpleNamespace(matmul=types.SimpleNamespace(allow_tf32=True)))

    class Cuda:
        @staticmethod
        def is_available():
            return available

        @staticmethod
        def mem_get_info():
            return int(free_gb * 2**30), int(8 * 2**30)

        @staticmethod
        def get_device_name(i):
            return "Fake RTX"
    t.cuda = Cuda

    class T:
        def __matmul__(self, o):
            if op_fails:
                raise RuntimeError(op_fails)
            return self

        def sum(self):
            return self

        def item(self):
            return 64.0
    t.ones = lambda *a, **k: T()
    return t


def fake_ct2(n):
    c = types.ModuleType("ctranslate2")
    c.get_cuda_device_count = lambda: n
    return c


class Device(unittest.TestCase):
    def setUp(self):
        device._torch_dev = None
        device._said.clear()
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("STUDIO_DEVICE", None)

    def tearDown(self):
        self.env.stop()
        device._torch_dev = None

    def pick(self, torch):
        err = io.StringIO()
        with mock.patch.dict(sys.modules, {"torch": torch}), contextlib.redirect_stderr(err):
            d = device.torch_device()
        return d, err.getvalue()

    def test_gpu_when_it_works(self):
        d, line = self.pick(fake_torch())
        self.assertEqual(d, "cuda")
        self.assertEqual(line.strip(), "device: cuda · Fake RTX")

    def test_full_precision_on_gpu(self):  # TF32 off, so the GPU agrees with the CPU
        t = fake_torch()
        self.pick(t)
        self.assertFalse(t.backends.cudnn.allow_tf32)
        self.assertFalse(t.backends.cuda.matmul.allow_tf32)

    def test_forced_cpu(self):
        os.environ["STUDIO_DEVICE"] = "cpu"
        d, line = self.pick(fake_torch())
        self.assertEqual(d, "cpu")
        self.assertIn("STUDIO_DEVICE=cpu", line)

    def test_cpu_build(self):
        d, line = self.pick(fake_torch(available=False, cuda_build=None))
        self.assertEqual(d, "cpu")
        self.assertIn("deps gpu-learn", line)

    def test_no_gpu(self):
        d, line = self.pick(fake_torch(available=False))
        self.assertEqual(d, "cpu")
        self.assertIn("no NVIDIA GPU", line)

    def test_gpu_busy(self):
        d, line = self.pick(fake_torch(free_gb=0.5))
        self.assertEqual(d, "cpu")
        self.assertIn("GPU busy", line)

    def test_op_fails(self):  # e.g. a torch build without kernels for this GPU
        d, line = self.pick(fake_torch(op_fails="no kernel image is available"))
        self.assertEqual(d, "cpu")
        self.assertIn("no kernel image", line)

    def test_one_line_once(self):
        d1, l1 = self.pick(fake_torch())
        d2, l2 = self.pick(fake_torch(available=False))
        self.assertEqual((d1, d2), ("cuda", "cuda"))   # decided once per process
        self.assertEqual(l2, "")

    def test_fallback_mid_run(self):
        self.pick(fake_torch())
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(device.fallback(RuntimeError("CUDA out of memory\nmore")), "cpu")
        self.assertEqual(device.torch_device(), "cpu")
        self.assertIn("CUDA out of memory", err.getvalue())

    def test_whisper_cpu_without_cuda(self):
        with mock.patch.dict(sys.modules, {"ctranslate2": fake_ct2(0)}), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(device.whisper_device(), ("cpu", "int8"))

    def test_whisper_cpu_without_cublas(self):
        with mock.patch.dict(sys.modules, {"ctranslate2": fake_ct2(1)}), \
                mock.patch.object(device, "preload_cuda_libs", return_value=False), \
                contextlib.redirect_stderr(io.StringIO()) as e:
            self.assertEqual(device.whisper_device(), ("cpu", "int8"))
        self.assertIn("cuBLAS", e.getvalue())

    def test_whisper_gpu(self):
        with mock.patch.dict(sys.modules, {"ctranslate2": fake_ct2(1)}), \
                mock.patch.object(device, "preload_cuda_libs", return_value=True), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(device.whisper_device(), ("cuda", "float16"))

    def test_whisper_model_falls_back(self):
        calls = []

        class WM:
            def __init__(self, name, device, compute_type):
                calls.append(device)
                if device == "cuda":
                    raise RuntimeError("Library libcublas.so.12 is not found or cannot be loaded")
        fw = types.ModuleType("faster_whisper")
        fw.WhisperModel = WM
        with mock.patch.dict(sys.modules, {"faster_whisper": fw}), \
                mock.patch.object(device, "whisper_device", return_value=("cuda", "float16")), \
                contextlib.redirect_stderr(io.StringIO()) as e:
            _m, dev = device.whisper_model("small.en")
        self.assertEqual((calls, dev), (["cuda", "cpu"], "cpu"))
        self.assertIn("libcublas", e.getvalue())


if __name__ == "__main__":
    unittest.main()
