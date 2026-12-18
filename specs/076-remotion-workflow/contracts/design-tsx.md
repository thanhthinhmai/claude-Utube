# Contract: `episode/design.tsx`

```tsx
import { Sheet, CastLineup, CastTurn, ExprRow, SetPlate, PropSheet } from '../../engine/design';
import { YOU, MOM } from './cast';
import { KitchenSet } from './set_kitchen';
import { Quarter } from './coin_cast';

export const DESIGN: Sheet[] = [
  { id: 'D1', group: 'cast',  name: 'Cast line-up', item: '*',          C: () => <CastLineup cast={[YOU, MOM]} /> },
  { id: 'D2', group: 'cast',  name: 'YOU: turn',     item: 'YOU',        C: () => <CastTurn who={YOU} /> },
  { id: 'D3', group: 'cast',  name: 'YOU: faces',    item: 'YOU',        C: () => <ExprRow who={YOU} faces={['happy', 'worried']} /> },
  { id: 'D4', group: 'sets',  name: 'Kitchen',       item: 'KitchenSet', C: () => <SetPlate set={KitchenSet} /> },
  { id: 'D5', group: 'sets',  name: 'Kitchen (night)', item: 'KitchenSet', variant: 'night', C: () => <SetPlate set={KitchenSet} night /> },
  { id: 'D6', group: 'props', name: 'Quarter',       item: 'Quarter',    C: () => <PropSheet prop={Quarter} scale={1} /> },
];
```

`index.tsx`:

```tsx
export default withDesign(defineEpisode(...), DESIGN);
```

Rules:
- Ids are unique and in order. The groups are only `cast`, `sets` and `props`.
- A sheet is a pure function: no time, no random. It is drawn at 1920×1080.
- A sheet draws with the film's own components. It never copies their code.
- A film without `design.tsx` has no `<Id>Design` composition. Old films do not change.
