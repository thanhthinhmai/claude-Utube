# Video (parts)
## Tech
- [video-fresh] Each part sent has its video and it is newer than its shots' code (`video status`).
- [video-frames] Run `sh $STUDIO reviewer frames <part video> --every 2` and look at all the pictures: no black frame,
  no frozen stretch, no software-render look (blurry, missing shadows), no missing text glyph.
## Craft
- [video-motion] Something moves in every shot; nothing stands still for more than ~1 s.
- [video-cuts] Continuity at every cut between the pictures (walk direction, props, positions).
- [video-camera] The camera does what the approved Camera said; calm, no jitter.
