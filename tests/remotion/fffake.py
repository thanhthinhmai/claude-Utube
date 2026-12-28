"""Fakes of the fframes path (specs/082), run as scripts:
  python3 fffake.py frames <a> <b> <out>    : tiny SVG frames (colour from FF_FAKE_COLOR, default red); with
                                            FF_FAKE_UNSUPPORTED=<frame> it answers an unsupported element there
  python3 fffake.py probe | run <job.json>  : studio-ff: a GPU named "Fake GPU" (STUDIO_FF_FAKE_DEVICE=cpu → llvmpipe),
                                            one ffmpeg clip per clip of the job, coloured by the SVG of its first frame; with
                                           encoder png (specs/084) a .mov of PNG frames, each in its own SVG's colour
FF_FAKE_BY_FRAME=1 colours a frame of a stills batch by its number (red = 10 x the frame).
FF_FAKE_HREFS=<json file {film frame: [href]}> (specs/085): the pictures the frames show, as hrefs.json; studio-ff logs
the pictures of each clip and stops with exit 2 when one is missing or its first bytes are "bad".
Every run of studio-ff appends a line to $FF_FAKE_LOG."""
import gzip
import json
import os
import subprocess
import sys
from pathlib import Path


def frames(a, b, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    bad = os.environ.get("FF_FAKE_UNSUPPORTED")
    if bad and a <= int(bad) <= b:
        print(json.dumps({"error": "foreignObject cannot be drawn by fframes", "frame": int(bad),
                          "unsupported": {"element": "foreignObject"}}))
        return 1
    c = os.environ.get("FF_FAKE_COLOR", "red")
    lst = out.parent / "frames.json"                          # specs/084: the batch of a stills job
    nums = json.loads(lst.read_text()) if os.environ.get("FF_FAKE_BY_FRAME") and lst.is_file() else None
    for f in range(a, b + 1):
        if nums:
            c = f"#{nums[f] * 10:02x}0000"
        (out / f"f{f:06d}.svg.gz").write_bytes(gzip.compress(f'<svg fill="{c}"/>'.encode()))
    if os.environ.get("FF_FAKE_HREFS"):
        want = json.loads(Path(os.environ["FF_FAKE_HREFS"]).read_text())
        nums = json.loads(lst.read_text()) if lst.is_file() else None
        seen = {str(f): want[str(nums[f] if nums else f)] for f in range(a, b + 1) if str(nums[f] if nums else f) in want}
        if seen:
            (out / "hrefs.json").write_text(json.dumps(seen))
    print(json.dumps({"frames": b - a + 1, "ms": 1, "width": 320, "height": 180}))
    return 0


def probe():
    dev = os.environ.get("STUDIO_FF_FAKE_DEVICE")
    if dev == "none":
        print(json.dumps({"error": "no Vulkan device"}))
        return 3
    if dev == "cpu":
        print(json.dumps({"gpu": "llvmpipe", "type": "cpu", "vulkan": "1.3"}))
        return 3
    print(json.dumps({"gpu": "Fake GPU", "type": "discrete", "vulkan": "1.4"}))
    return 0


def run(job_file):
    job = json.loads(Path(job_file).read_text())
    if os.environ.get("FF_FAKE_LOG"):
        with open(os.environ["FF_FAKE_LOG"], "a") as f:
            row = {"clips": [[c["from"], c["to"]] for c in job["clips"]], "encoder": job.get("encoder")}
            if any(c.get("images") for c in job["clips"]):
                row["images"] = [[i["name"] for i in c.get("images", [])] for c in job["clips"]]
            f.write(json.dumps(row) + "\n")
    if probe():
        return 3
    fr = Path(job["frames"])
    for c in job["clips"]:
        for i in c.get("images", []):
            if not Path(i["path"]).is_file() or Path(i["path"]).read_bytes()[-3:] == b"bad":
                print(json.dumps({"error": f"{i['name']}: not a picture", "image": i["name"], "frame": c["from"]}))
                return 2
        left = Path(os.environ.get("FF_FAKE_FAILS") or "/nonexistent")     # a file: the outcomes to come, "x" = this clip fails
        if left.is_file() and left.read_text():
            now, rest = left.read_text()[0], left.read_text()[1:]
            left.write_text(rest)
            if now == "x":
                print(json.dumps({"error": f"clip {c['name']}: No capable devices found", "frame": c["from"]}))
                return 1
        print(json.dumps({"done": c["out"]}))
        if job.get("encoder") == "png":
            w, h = round(job["width"] * job.get("scale", 1)), round(job["height"] * job.get("scale", 1))
            pipe = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "30",
                                     "-i", "-", "-c:v", "png", "-compression_level", "1", "-pred", "none", c["out"]], stdin=subprocess.PIPE)
            for f in range(c["from"], c["to"] + 1):
                col = gzip.decompress((fr / f"f{f:06d}.svg.gz").read_bytes()).decode().split('fill="')[1].split('"')[0]
                rgb = bytes.fromhex(col[1:]) if col.startswith("#") else bytes([254, 0, 0])
                pipe.stdin.write(rgb * (w * h))
            pipe.stdin.close()
            assert pipe.wait() == 0
            continue
        n = c["to"] - c["from"] + 1
        svg = gzip.decompress((fr / f"f{c['from']:06d}.svg.gz").read_bytes()).decode()
        color = svg.split('fill="')[1].split('"')[0]
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                        f"color=c={color}:s={job['width']}x{job['height']}:r={job['fps']}", "-frames:v", str(n),
                        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                        "-color_trc", "bt709", "-color_primaries", "bt709", c["out"]], check=True)
    print(json.dumps({"done": len(job["clips"]), "frames": sum(c["to"] - c["from"] + 1 for c in job["clips"]),
                      "seconds": 0.1}))
    print(json.dumps({"ok": True}))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "probe":
        sys.exit(probe())
    if a[0] == "run":
        sys.exit(run(a[1]))
    if a[0] == "frames":
        sys.exit(frames(int(a[1]), int(a[2]), a[3]))
    # called as STUDIO_FF_FRAMES_FAKE: <a> <b> <out>
    sys.exit(frames(int(a[0]), int(a[1]), a[2]))
