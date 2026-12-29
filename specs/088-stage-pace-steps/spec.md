# Feature Specification: a pace of their own for 3D-set films, and a step bar that shows the running step

**Created**: 2026-12-28 · **Status**: Implemented, uncommitted · **Level**: Light (Nhẹ)

**Input**: The owner, watching "Bánh cô Ba" on the app: "tại sao tao thấy đang ở voice?", "đang lẽ khi đang ở Animatic thì phải đúng tiến trình chứ", "OK làm đi nhưng có vẻ cần sửa cho chạy đúng step tránh bị hiểu nhầm".

## User story (P1)

The owner follows a film with flat characters in 3D sets (specs/086, 087) through the full workflow on the app. The page shows the step that really runs; a step approved once is not asked again when nothing they judged has changed; and the rhythm check does not block a rhythm the owner accepted.

## Requirements

- **FR-001** A Remotion film with `"look": "stage"` is measured with its own pace: at most 30 % silence, shots of 0.8 s or more, a cut may land on the end of a line, no minimum hold for a paragraph's last shot. The other rhythm rules stay (a cut inside a sentence, a long pause inside a paragraph, the tail). Other films are measured as before.
- **FR-002** While a job runs, "Working now", the Now panel and the open tab follow the step the job runs, as long as that step has not passed; else the first step that has not passed. A step that went stale behind it shows as stale.
- **FR-003** The Voice stays approved when the sound, the word times and the voice settings are the same and `episode.json` only gained the lines that are spoken, or another paragraph mark. Another word, sound or setting makes it stale, as before. Approvals given before still hold.
- **FR-004** The Animatic of a film shorter than its voice file is accepted when only the silence after the last word is cut; a cut word is refused, as before.

## Success criteria

- **SC-001** `qc plan` on "Bánh cô Ba", sound and scenes unchanged: 44 blocking problems before, 4 after (three pauses inside a paragraph, one tail), all four fixable without sound.
- **SC-002** With Voice stale and Animatic running, the page says Animatic.
- **SC-003** The film goes on past Animatic without the voice being made again.

## Out of scope

The autopilot may still follow a reviewer's advice to make a free voice again (seen on this film, 2026-12-28; the handoff now rules it out). Proposed as its own change.
