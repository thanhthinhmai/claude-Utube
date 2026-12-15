# Contract: out/camera.json and .check/camera.json

## out/camera.json
```json
{
  "film": "bright-life-cam", "fps": 30, "total": 534, "film_hash": "…",
  "shots": { "S95": { "first": 0, "n": 132, "len": 132, "probe": true, "room": "CAFE", "path": null } },
  "frames": [
    { "f": 0, "shot": "S95",
      "cam": { "pos": [0.31, 1.42, -4.8], "yaw": 0.0, "pitch": -2.1, "fov": 48, "focus": 5.6 },
      "set": { "kind": "room", "box": [[-3, 0, 0], [3, 2.9, 9.7]] },
      "cards": [ { "i": 0, "at": [-0.6, 0, 5.8], "facing": 160, "h": 1.6, "yaw": 0.3, "back": 0 } ] }
  ]
}
```
- `first`/`n`: the shot's first frame and frame count in the film; `len`: its clock length; `path`: the scene path keys
  (`{keys: [{t, pos}], t0}`) once per shot, not per frame.
- One entry per frame of each 3D-camera shot. Shots without a probe are listed in `shots` with `"probe": false` and have no frames.
- The film hash ties the file to the code, so `camcheck` reuses it while the hash is unchanged.

## .check/camera.json
```json
{ "ok": false, "film_hash": "…", "frames_checked": 534,
  "rules": [ { "rule": "cam_orbit", "shot": "S12", "frame": 37, "detail": "41° round card 2", "fix": "shorten the orbit or split the shot" } ],
  "edge": { "S95": 0.0, "S100": 0.2 } }
```
