// specs/086: flat figures who stand in a real set. A scene file (episode/stage/S12.tsx) says who, where and how the
// camera moves; `remotion stage` draws it, one picture per frame; a shot shows it: <Stage view={P.stage_S12} t={t} />.
export { Plate as Stage, at } from '../plate';
export * from './draw';
export * from './face';
export { BONE, STRETCH, hand } from './arms';
export type { HandKind } from './arms';
export type { Who, Side, Layer } from './cast';
export * from './scene';
export * from './acts';
