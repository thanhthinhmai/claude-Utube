import React from 'react';
import { Composition } from 'remotion';
import './engine/fonts';
import { STUDIO } from './studio.config';
import { EPISODES } from './episodes';
import { CastSheet } from './CastSheet';

// Every episode gets two compositions: <Id> (the film) and <Id>Board (one frame per shot, at its key frame, for the
// storyboard). Cast renders the cast sheet. Films with the 3D camera add <Id>Cam, <Id>CamData and <Id>CamEdge (specs/065);
// films with episode/design.tsx add <Id>Design, one frame per model sheet (specs/076).
//   npx remotion studio src/index.ts --port 3430

export const Root: React.FC = () => {
  const common = { width: STUDIO.width, height: STUDIO.height, fps: STUDIO.fps };
  return (
    <>
      {EPISODES.map((e) => {
        // specs/065: films with the 3D camera (withCam) also get <Id>Cam (the camera board) and <Id>CamData
        // an episode may set its own frame (width, height: a 9:16 short is 1080 x 1920); the camera board and its data
        // keep the studio size
        const c = e as typeof e & { Design?: React.FC; designCount?: number; Cam?: React.FC; CamData?: React.FC; CamEdge?: React.FC; camTotal?: number; width?: number; height?: number };
        const own = { ...common, width: c.width ?? STUDIO.width, height: c.height ?? STUDIO.height };
        return (
          <React.Fragment key={e.id}>
            <Composition id={e.id} component={e.Main} durationInFrames={Math.max(1, e.total)} {...own} />
            <Composition id={`${e.id}Board`} component={e.Board} durationInFrames={Math.max(1, e.shotCount)} {...own} />
            {c.Design ? <Composition id={`${e.id}Design`} component={c.Design} durationInFrames={Math.max(1, c.designCount ?? 1)} {...common} /> : null}
            {c.Cam ? <Composition id={`${e.id}Cam`} component={c.Cam} durationInFrames={Math.max(1, c.camTotal ?? e.total)} {...common} /> : null}
            {c.CamData ? <Composition id={`${e.id}CamData`} component={c.CamData} durationInFrames={1} {...common} /> : null}
            {c.CamEdge ? <Composition id={`${e.id}CamEdge`} component={c.CamEdge} durationInFrames={Math.max(1, e.total)} {...own} /> : null}
          </React.Fragment>
        );
      })}
      <Composition id="Cast" component={CastSheet} durationInFrames={1} {...common} />
    </>
  );
};
