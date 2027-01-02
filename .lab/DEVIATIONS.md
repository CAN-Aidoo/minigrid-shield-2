# Deviation index (mirror of PROTOCOL.md ## Deviations, maintained by project-coordinator)
| Date | Deviation (short) | Affects | Commit |
|---|---|---|---|
| 2026-12-25 | DV1 CE-MPC planning horizon = min(96, remaining 15-min blocks of the day) | §4.4 MPC arm | PROTOCOL.md:669 |
| 2026-12-25 | DV2 fuel coefficient exactly 0.25/0.95 L/kWh (0.26316 was a rounding) | §6 V17 | PROTOCOL.md:670 |
| 2026-12-25 | DV3 nearest-30-days rule where a 30-day window has no qualifying day | §6 V9 | PROTOCOL.md:671 |
| 2026-12-25 | DV4 no change; V12(c) wall-time check documented as flaky | §6 V12(c) | PROTOCOL.md:672 |
| 2026-12-25 | Code freeze 694be8ff…; V9 documented FAIL at S14 (unused site) | D4 guard | PROTOCOL.md:675 |
| 2026-12-31 | Held-out preparation: loader (D1), record-only trace (D2-A), input hashes; code cc2cca5d…; re-validation 19/21 (V4 expected post-G2, V9 as G1) | held-out stage | PROTOCOL.md:677 |
