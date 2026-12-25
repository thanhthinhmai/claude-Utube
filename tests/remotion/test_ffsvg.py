"""specs/082 T008: the frame markup → SVG converter (tools/remotion/svg/tosvg.mjs, research R3, R5)."""
import json
import shutil
import subprocess
import unittest
import xml.dom.minidom
from pathlib import Path

HARNESS = Path(__file__).resolve().parent / "ffsvg_harness.mjs"
WRAP = ('<div style="position:relative;width:1920px;height:1080px;overflow:hidden;opacity:0">'
        '<div class="__remotion-player" style="position:absolute;inset:0"><div style="position:relative;'
        'width:1920px;height:1080px">{}</div></div></div>')
SVG = '<svg width="1920" height="1080" viewBox="0 0 1920 1080"><rect width="10" height="10" fill="#f00"/></svg>'


def conv(inner, w=1920, h=1080):
    r = subprocess.run(["node", str(HARNESS), str(w), str(h)], input=WRAP.format(inner), capture_output=True, text=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


@unittest.skipUnless(shutil.which("node"), "node is missing")
class FFSvgTest(unittest.TestCase):
    def ok(self, inner, **k):
        out = conv(inner, **k)
        self.assertIn("svg", out, out)
        xml.dom.minidom.parseString(out["svg"])                # it parses as XML
        return out["svg"]

    def test_wrappers_dropped_and_background(self):
        s = self.ok(f'<div style="position:absolute;inset:0;background-color:#123456">{SVG}</div>')
        self.assertNotIn("opacity:0", s.replace(" ", ""))
        self.assertNotIn('opacity="0"', s)
        self.assertIn("#123456", s)
        self.assertIn("<rect", s)

    def test_transform_about_centre(self):
        s = self.ok(f'<div style="position:absolute;inset:0;transform:translate(10px, 5px) scale(1.02)">{SVG}</div>')
        self.assertIn("translate(960", s)
        self.assertIn("scale(1.02", s)

    def test_frame_size_from_composition(self):
        s = self.ok(f'<div style="position:absolute;inset:0;transform:scale(2)">{SVG}</div>', w=1080, h=1920)
        self.assertIn('viewBox="0 0 1080 1920"', s)
        self.assertIn("translate(540", s)

    def test_blend_opacity_filter(self):
        s = self.ok(f'<div style="position:absolute;inset:0;opacity:0.5;mix-blend-mode:multiply;'
                    f'filter:saturate(1.1) contrast(1.05)">{SVG}</div>')
        self.assertIn("0.5", s)
        self.assertIn("multiply", s)
        self.assertIn("saturate(1.1)", s)

    def test_drop_shadow_gets_srgb(self):
        f = ('<svg width="10" height="10"><defs><filter id="d"><feDropShadow dx="0" dy="2" stdDeviation="3"/>'
             '</filter><filter id="b"><feGaussianBlur stdDeviation="2"/></filter></defs></svg>')
        s = self.ok(f'<div style="position:absolute;inset:0">{f}</div>')
        self.assertEqual(s.count('color-interpolation-filters="sRGB"'), 1)
        self.assertRegex(s, r'<filter id="d"[^>]*color-interpolation-filters="sRGB"')

    # specs/084: the 3D camera board's boxes and lines of text
    def test_pixel_box(self):
        s = self.ok('<div style="position:absolute;left:20px;top:40px;width:200px;height:100px;background:#0b0f16;'
                    'border:2px solid #223344;border-radius:8px;overflow:hidden">'
                    '<div style="position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:0 0;'
                    f'transform:scale(0.1)">{SVG}</div></div>')
        self.assertIn('translate(20 40)', s)
        self.assertRegex(s, r'<rect x="1" y="1" width="198" height="98" rx="8" fill="#0b0f16" stroke="#223344"')
        self.assertRegex(s, r'<clipPath id="ffbox0"><rect width="196" height="96"')
        self.assertIn('translate(2 2)', s)                       # the content starts inside the border
        self.assertIn('scale(0.1 0.1)', s)
        self.assertNotIn('translate(960', s)                     # scaled about its own corner

    def test_line_of_text(self):
        s = self.ok('<div style="position:absolute;left:10px;top:10px"><div style="font-family:&#x27;DejaVu Sans&#x27;, '
                    'sans-serif;color:#fff;font-size:20px;font-weight:700">A &amp; B<span style="color:#888;'
                    'font-size:12px;margin-left:8px">small</span></div></div>')
        self.assertIn("A &amp; B<tspan", s)
        self.assertIn("font-family=\"'DejaVu Sans', sans-serif\"", s)
        self.assertIn('dx="8"', s)
        self.assertEqual(conv('<div style="position:absolute;left:1px"><div style="font-size:9px"><b>x</b></div></div>')
                         ["unsupported"]["element"], "text")

    def test_unsupported(self):
        for inner, what in ((f'<div style="position:absolute;border-radius:4px">{SVG}</div>', "border-radius"),
                            ('<img src="a.png"/>', "img"), ('<span>hi</span>', "span"),
                            (f'<div style="position:absolute">hello</div>', "hello"),
                            ('<svg><foreignObject><p>x</p></foreignObject></svg>', "foreignObject")):
            out = conv(inner)
            self.assertIn("error", out, inner)
            self.assertIn(what, out["error"])
            self.assertIsNotNone(out["unsupported"])


if __name__ == "__main__":
    unittest.main()
