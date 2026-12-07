# Launch presets — 39 s reel

All 14 presets from `engine/fx.js`, one after another, on the InteleTravel screens (`../inteletravel/assets`).

| Time | Preset | Builder call |
|---|---|---|
| 0:00 | Card rush | `fx.cardRush` — 8 screens, lands on Home, pushes to full frame |
| 0:03.2 | AI prompt send | `fx.prompt` — mobile "Where?" input, I-beam click, glow, typing, send |
| 0:06.2 | Integration flow | `fx.flow` — 3 cards, curves draw, camera follows |
| 0:09.4 | Expand & fill | `fx.expand` — Generate Report button opens the sheet, rows fill in |
| 0:12.2 | Snap board | `fx.board` — 9 cards snap into a grid, chat icon pops |
| 0:14.8 | Chart morph | `fx.morph` — Total value chart → pill → dot → Bookings goal |
| 0:17.4 | Page tour | `fx.tour` — glass over Home → Reporting → Management, caption |
| 0:20.8 | Stack & build | `fx.stack` — table guides draw, 8 rows build in |
| 0:23.4 | UI unfold | `fx.unfold` — 3 cards stand up with reflection |
| 0:25.6 | Spin cut | `fx.spin` — Reporting split into 4 layers spins in |
| 0:27.6 | Hover drop | `fx.drop` — Commission goal card drops onto a dark plane |
| 0:29.6 | Desk reveal | `fx.device` — Management pulls back into a monitor |
| 0:32.4 | Horizon title | `fx.horizon` — "InteleTravel" over the horizon |
| 0:35.4 | Wheel reveal | `fx.wheel` — Planner screens on a wheel, lands on Home |

The typed prompt text is drawn as text here only because the example has no typed-state export; real videos use `typed:{src,r,at}`.
Render: `node ../../skills/ui-showcase-video/scripts/render.js index.html out.mp4 60 auto 0 2340`.
