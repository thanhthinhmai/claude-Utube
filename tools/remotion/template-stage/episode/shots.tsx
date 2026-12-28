import React from 'react';
import { Stage } from '../../engine/stage';
import * as P from './plates';

// One line per scene of episode/stage/. `sh bin/studio remotion stage <film>` draws the scenes and writes plates.ts.
export const S1: React.FC<any> = ({ t }) => <Stage view={P.stage_S1} t={t} />;
export const S2: React.FC<any> = ({ t }) => <Stage view={P.stage_S2} t={t} />;
