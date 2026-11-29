# Quickstart (042)

```sh
sh bin/studio deps learn --depth            # once: onnxruntime + Depth Anything V2 Small
sh bin/studio learn whole whatif-long       # back up the 3-min measurements, switch to whole videos
sh bin/studio learn measure whatif-long && sh bin/studio learn shots whatif-long
sh bin/studio learn strips whatif-long && sh bin/studio learn craft whatif-long && sh bin/studio learn camera whatif-long
sh bin/studio learn label whatif-long       # two passes on strips; agreement + review sheet
sh bin/studio learn transcribe whatif-long && sh bin/studio learn beats whatif-long --auto
sh bin/studio learn depth whatif-long && sh bin/studio learn palette whatif-long
sh bin/studio learn summary whatif-long && sh bin/studio learn save whatif-long --slug bright-suburb … --update
sh bin/studio qc depth lie-sense            # measured depth vs the new reference
```
Checks: SC-001 `summary.json → measured_seconds` ≈ 9,350; SC-002 agreement printed by `learn label`.
