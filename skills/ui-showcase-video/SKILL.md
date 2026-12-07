---
name: ui-showcase-video
description: Build a dynamic UI showreel / product motion video (MP4, HD preview then 4K) from Figma frames, matching reference videos' pacing, with clicks, zooms, whips and motion blur.
---

# UI showcase video

Turn real product screens (Figma) into a polished motion showreel: logo intro/outro loop, camera pushes, whip transitions, scripted cursor clicks, state changes, component showcases, motion blur. Output: MP4, HD preview first, 4K final.

Core rule: **never redraw or alter the UI**. Animate exported pixels only. Extra states (selected, collapsed, filtered, dark) are created in Figma first, then exported.

**Default camera: smooth.** Unless the user attaches a reference or asks for fast, snappy, whip-style cuts, every zoom and pan is a slow keyframed move: one continuous PCHIP path, zoom interpolated in log space, moves 1.1–1.65 s, then a hold with a slow drift (+3–8% zoom) while the UI acts. Never chase targets with springs or snap between elements. Zoom hard on the thing being chosen (a filter, a checkbox, a menu item), keep the crop inside the screen where possible.

**Approved zoom preset (Tessera cover v3, signed off by the user: use it as the default).** Zoom depth by what is on screen:

| Shot | Zoom | Hold + drift |
|---|---|---|
| Opening / before→after reveal | 1.00 → 1.10 | ~4 s slow push while the slider runs |
| Hero metric / KPI card | 2.00 → 2.06 | ~0.7 s |
| Section after a page scroll (cards row) | 1.65 → 1.70 | ~0.7 s |
| Sheet / drawer being read | 2.35 → 2.45 | ~1 s |
| Table + the sheet it opens, in one frame | 1.72 → 1.82 | ~2.7 s |
| Gauge / single chart | 1.90 → 2.20, slow push | ~1.2 s |
| Page with navigation (list + sidebar) | 1.15 | ~0.5 s |
| Filter panel | 2.05 → 2.12 | ~1 s |
| Select-all row + bulk bar + toast, one frame | 1.70 → 1.85 | ~2.7 s |
| End | pull to 1.10 | — |

The preset's rhythm:
- **Count:** 7 moves in 26 s, about one every 3.7 s; never more than one per ~2 s.
- **Speed:** each move takes 1.1–1.65 s, with a peak corner speed of 300–1050 px/s at 1080p. A push that also doubles the zoom may reach ~1300 px/s.
- **Page scroll:** it runs in the same window as a camera move, so the viewer sees one motion, not two.
- **Page change:** when the page changes under the camera (results → risk), keep gliding in one long slow push (~3.8 s, ≤700 px/s) instead of stopping and starting again.
- **Motion blur:** adaptive. Sub-samples = ceil(travel over a 270° shutter / 1 px), at most 11. There is visible soft blur on pans while zoomed in, and none on holds.

Reference implementation: `live-site/composite_flow.py` (CAM table) + `live-site/capture_flow.py`.

**No jitter, ever (hard rule).** Shaky or stepping motion comes from rounding, not from the camera curve. Every layer that sits on the screen (UI frame, slider, chips, cursor, highlights, rounded-corner mask) is drawn into the source frame first; the screen is then placed with ONE resample using a fractional source box, and the backdrop with one more. Never `round()` an overlay position, mask edge or paste offset to output pixels while the camera moves. Precompute antialiased alpha masks once; pad the source with transparent pixels so the box never goes negative. The camera is one continuous path (PCHIP through keyframes, zoom in log space), not stop-and-go segments; add light motion blur (3 sub-samples, 180° shutter). QA: measure frame-to-frame motion with phase correlation; mean |acceleration| should be ≲0.1 px/frame² at 1080p.

**Camera direction (hard rules).** The camera chooses one focus and stays on it. If the next point of interest (the next click, the next metric) is already inside the current frame, the camera does not move — no "re-centring" nudges. It moves only when the next focus is outside the frame (e.g. the opposite side of the screen). One deliberate move at a time, at most about one move per 2 s, each 1–1.6 s, followed by a hold with a slow drift (+3–8% zoom). Zoom deep on what is being read or chosen (drawers, sheets, filters, a gauge: 2–2.5×). Prefer one framing that contains a whole interaction (a table and the sheet it opens; a select-all row and the bulk bar) over several small reframes. Pans while zoomed in get motion blur scaled to the camera speed (adaptive sub-samples, 270° shutter), none on holds. Check with `live-site/camcheck.py`: list of moves, duration and peak corner speed; aim ≤ ~1000 px/s at 1080p.

**Metrics build in on the new UI.** When a redesigned screen is revealed (before/after slider, cut, or first appearance), its data animates in: numbers count up from 0 with fade-up (keep format: decimals, thousands, %), bars grow from the baseline in sequence, progress fills grow left→right, rings/donuts sweep segment by segment, dot/waffle grids fill in reading order. Time each element to the moment it is revealed (e.g. when the divider passes its centre). The legacy/before screen never animates. Charts animate too, not only numbers: segmented bars and line/area charts wipe in, chips and points pop in, gauge arcs sweep. Elements below the fold, in drawers/sheets that open later, or on pages navigated to later build in the first frame they become visible. Implementation: `live-site/metrics_in.js` (WAAPI + rAF, deterministic under the paused clock).

**Source is a live website, not Figma?** Follow `live-site/LIVE-SITE.md` instead of sections 3–5: deterministic frame-by-frame capture of the real site, scripted scroll/hover/click story, calm stage with slow keyframed camera close-ups, elements running out of the screen, 16:9 or 4:5 (feed) up to 4K. Sections 6–8 still apply.

Requirements: Figma MCP connector, Python (Pillow, numpy, scipy), Node + Playwright with Chromium, ffmpeg.

## 1. Kickoff — ask before building

Ask in one message (AskUserQuestion where it fits), then wait for answers:
1. **Figma links** for the flows to show and for the UI components / design-system parts to showcase (and the logo).
2. **Video references for this particular video** — does the user have any? (screen recordings, links). If none, use the default style below.
3. **Story order and content** — propose the default order and ask the user to confirm or change it:
   logo → intro collage settling on the main screen → clicking through the main dashboards/pages → main flow (e.g. setup wizard started from its entry button) → success notification zoom → light/dark mode transition → UI & design-system component showcase → logo (same frame as start, so it loops).
   If the user gives nothing else, use this default.
4. Length (default 30–45 s), output format (MP4 default; transparent ProRes 4444 / WebM on request).

Do not start building until links and the order are confirmed.

## 2. Analyze references

For every reference video: `ffprobe` duration, then a contact sheet `ffmpeg -i ref.mov -vf "fps=N/dur,scale=480:-1,tile=4x3" -frames:v 1 sheet.png` and read it. Note transition types (whip pan, circle reveal, diagonal sweep, card stack lift+blur, pill wall highlight, and the launch presets in section 5: card rush, wheel, prompt send, integration flow, expand & fill, snap board, chart morph, page tour, stack & build, ui unfold, spin cut, hover drop, desk reveal, horizon title), camera behaviour and timing per scene, and map each to a scene of the story.

## 3. Make the design data realistic (in Figma, from the provided links)

Before exporting, review the linked frames and fix them (edit originals unless the user asks for copies; tell the user what was changed):
- No duplicate names (unique machine/device/site names with a naming scheme, e.g. `BTF-MP-01`).
- Filter pill counts must equal table contents and summary cards (All = sum of statuses; card totals add up).
- Add statuses that filter pills mention but tables lack (e.g. Draft) using **existing** status components only — never invent new statuses.
- Countries/sites consistent across pages; notification texts identical between light and dark variants of the same moment.
- Replace placeholders ("Text", "TagNumber1", "Small text") with real content.
- Create missing states the story needs (collapsed sidebar, selected filter, row selected, collapsed group) as new frames next to the originals.

Figma editing notes (use_figma): load figma-use skill; `setCurrentPageAsync` first; load fonts before text edits; prefer `setProperties` on instances; to change a status cell, clone an existing cell/pill with the wanted state from the file and swap it in (detached frames can't take variant props); return ids.

## 4. Export assets

- Use `use_figma` with `await node.screenshot({scale:2})` — the PNG is saved to tool-results. Only reliably ONE large image per call; images wider than ~3000 px may silently fail → export separately or build a temporary atlas frame (clone nodes into a temp frame at known x/y, screenshot, `remove()`), record coordinates.
- Full screens: 2x (1440×900 → 2880–2902 px). Components: 2–3x.
- Remove drop-shadow effects on clones before export (`c.effects=[]`) — Figma shadows export as grainy alpha; add CSS `drop-shadow` instead.
- Background-blur layers can break 2x export: export the content group at 2x + full frame at 1x and composite in PIL.
- Need a frame without toasts: hide → screenshot → restore in the same call.
- Copy blobs from tool-results into a working folder with clear names; verify sizes/alpha with PIL.

## 5. Build the animation (single HTML page, deterministic)

One `index.html` at 1920×1080 built on the engine — do not rewrite helpers. Copy `engine/runtime.js` and `engine/runtime.css` next to the page (or link them), then:

```html
<link rel="stylesheet" href="runtime.css">
<div id="stage"><div id="bg"></div><div id="grid"></div></div>
<script src="runtime.js"></script>
<script>
SR.install();                                   // helpers become globals
SR.setup({W:1440,H:900,fit:0.86,base:'assets/',ext:'.webp'});
const s=sscene('flow','home');                  // screen + overlay + cursor
addPress(s,3.35,[8,118,136,28,8]);              // darkening inside the button shape
const CAM=path([[0,720,450,1.0],[0.5,720,450,1.0],     // smooth default camera: PCHIP, log zoom
  ...shots([{t:2.0,x:1150,y:205,z:'kpi'},{t:4.4,x:1060,y:400,z:'section'}]),[6.5,720,450,1.1]]);
window.render=t=>{ only('flow'); runScene(s,t,{imgs:[[0,'home'],[3.5,'next']],cam:CAM,cur:[[0.2,[700,600]],[3.2,[69,131],oc]]}); };
</script>
```

Screens are 2x exports shown at 1x on a W×H plane (1440×900 for desktop). Everything is driven by `window.render(t)` — no CSS transitions or timers — so any frame renders exactly. Examples: `examples/smooth-camera/index.html` (14 s, the default smooth style: preset zooms, metrics build-in, adaptive blur) and `examples/inteletravel/index.html` (52.5 s, dynamic style with whips; use it only when the user asks for fast cuts).

Engine API (`SR.*`, globals after `install()`):
- Time: `P(t,a,b)`, `K(t,keys)` keyframes `[[t0,[v..]],[t1,[v..],ease]]`; easings `io` (camera), `ioq` (whips, sweeps), `oc` (cursor, reveals), `oq` (drawers), `ox`, `ic` (logo zoom in), `ob` (pops), `lin`.
- Camera (default, smooth): `path(keys,{clamp})` → one continuous PCHIP path through `[t,cx,cy,z]` keys, zoom in log space, `scale = cfg.fit*z` (z = 1 shows the whole screen on the stage). `shots([{t,x,y,z:'kpi'|'section'|'sheet'|'tableSheet'|'gauge'|'nav'|'filter'|'bulk'|'open'|'end'}])` turns preset shots into arrive + hold-with-drift keys (`ZOOM` holds the preset table). `clamp:[x0,y0,x1,y1]` keeps the crop inside the stage. Pass the path as `runScene(...,{cam:CAM})`.
- Camera (manual): `cam(el,[cx,cy,s])`, `K()` keyframes; `cam3(el,[cx,cy,s,rotX,rotZ])` for tilted collages.
- Metrics build-in: `countBuild(s,cover,bg,style,textBox)` + `countUpd(n,t,t0,t1,'$36,370',active)` (counts from 0 with fade-up, keeps prefix, thousands, decimals, %), `barsBuild/barsUpd`, `ringBuild/ringUpd`, `wipeUpd` (progress fills, segmented bars, line/area charts left → right), `popUpd` (chips, points). Start each at the moment the element first becomes visible.
- QA: `SR.camcheck(t0,t1)` in the page lists every camera move with duration, zoom ratio and peak frame-corner speed (same measure as `live-site/camcheck.py`) and flags moves that are too fast (>1050 px/s, >1350 when the zoom doubles), shorter than 1 s, or closer than 2 s to the previous one.
- DOM: `scr`, `crop(parent,src,[x,y,w,h])` (cut from any export at the same plane position), `box`, `vis`, `el`, `url`.
- Scenes: `scene(id)`, `sscene(id,first)`, `addPress`, `runScene(s,t,{imgs,cam,cur,upd})`, `only(...ids)`, `whip(a,b,t,t0)`.
- Recipes: `rowsBuild/rowsUpd`, `popUpd`, `badgeUpd`, `drawer/drawerUpd`, `typeUpd`, `sweep`, `barsBuild/barsUpd`, `ringBuild/ringUpd`, `logo/logoUpd`, `preload`.
- Tools in `scripts/`: `stills.js` (frames at timestamps), `sheet.py` (contact sheet), `segments.py` (render segment list), `runseg.sh` (resumable segment render), `render.js`.

### Launch presets (`engine/fx.js`)

Load `fx.js` after `runtime.js`. There are 14 scene-level techniques, analysed from launch reels; `examples/launch-presets/` shows all of them in 39 s.
- Each builder takes `(scene, opts)` and returns `f(t)`. Call it from `window.render`.
- Pieces are cut from exports with `{src, size, r, k}`, so the UI is still never redrawn.
- `size` is the export's plane: desktop `[1440,900]`, mobile `[390,893]`.

| Preset | What happens | Use it for (story block) |
|---|---|---|
| `fx.cardRush` | Screens on a ring spinning around Y decelerate, then the hero screen pushes to full frame | Opener / logo-in that lands on the main screen; UI library intro |
| `fx.wheel` | The same ring, spinning around X | Opener or outro; it can land on the first screen of the loop |
| `fx.prompt` | Oversized input over a blurred screen: I-beam click, focus glow, typing, send | AI features, search, chat, first step of a happy path |
| `fx.flow` | Node cards joined by curves that draw in; a dot runs the line and the camera follows node to node | Integrations, automations, multi-step pipelines, secondary flows |
| `fx.expand` | A tilted screen where a card or button opens into its panel (the clip grows) and the panel rows fill in | Opening a detail, drawer or modal from a list (editorial / dynamic camera) |
| `fx.board` | Cards fly in scattered and snap into a grid with overshoot; an accent pops | Feature grid, compliance / security badges, bento summary, UI library |
| `fx.morph` | Element A collapses to a pill, then a dot, then travels and opens into element B | Dashboard showcase: one metric or chart leads to the next |
| `fx.tour` | A frosted glass panel grows over the page, the page changes under it, the glass shrinks onto the next focus; optional caption | Secondary pages tour, feature pages with one-line captions |
| `fx.stack` | Layout guides draw in, then rows or blocks build into them, then the guides fade | Table / list pages, a new page loading, layout-system moments |
| `fx.unfold` | Cards stand up from the floor one by one, with a reflection | Content cards, templates, listings, a row of mobile screens |
| `fx.spin` | Layered UI spins in from edge-on and its layers separate in depth (`out:true` spins away) | Section transition, "how it is built" / component breakdown |
| `fx.drop` | A card hovers above a tilted dark plane and drops onto it; the shadow tightens and the camera slides | Single feature or release note, dark-mode block |
| `fx.device` | The full-frame screen pulls back into a monitor: a desk photo with `bg` + `quad` corners, or a built-in frame | Desktop showcase in context, outro, "Device frame" look |
| `fx.horizon` | A big title over a glowing planet horizon; tracking tightens and the blur clears | Text block: product name, launch line, outro title |

Rules:
- **Fast presets are transitions, not camera moves.** `cardRush`, `wheel` and `spin` exceed the smooth-camera speed limits. Use them only:
  - once, as an opener or a section cut;
  - or when the character is Bold or the camera is Dynamic.

  For a calm video, slow them down: `turns ≤ .75`, `d ≥ 2.4`. `camcheck` flags them; that is expected only for these.
- **One hero preset per story block.** Use at most 4 different presets in a 30 s video, and never two 3D spins in a row.
- **Match the preset to the user's motion preferences** (Builder → Motion preferences). If a preference has no place in the design, say so instead of forcing it.
- **Typing, morph targets, opened panels and device quads come from real states.**
  - `prompt.typed` is a typed-state export from Figma; `text` is a draft-only fallback.
  - `expand.panel` is the full-screen export of the opened state.
  - A desk photo needs a licence and its 4 screen corners.
- **Motion blur works out of the box.** Presets set `scene.motionRef`, so `__motion` measures the moving element and `render.js sub=auto` blurs the spins.

Patterns that worked:
- **Intro collage**: frames/components on a tilted plane (rotX ~44°, rotZ ~-24°, scale .34) easing to flat full screen; floating components fly outward.
- **Whip transition**: outgoing `translateX(-1920*ioq(p))`, incoming `1920-1920*ioq(p)`, ~0.55 s (0.45 s felt too fast).
- **Camera**: use `path` + `shots` with the approved preset (see the top of this file). Manual `K()` pushes with whips only when the user asks for a fast, snappy style.
- **Click**: cursor eases to target, then a short darkening overlay *inside the button shape* (`pressFx`, sin pulse) + cursor scale 0.9. Never scale the button image (doubled edges).
- **Counters rising**: cover the number with a patch of the card colour and draw text in the product font (font/size/colour/box via use_figma; font woff2 from npm @fontsource).
- **Rows appearing**: cover table body with white strips, reveal cropped row strips one by one (translateY 26→0, ~70 ms stagger). Row y positions from pixel analysis.
- **Page/tab switch**: hard cut + rows build in (real navigation feel), not a crossfade.
- **Modal/hint**: show the whole screen with backdrop (blur + dim) and the highlighted area, not a floating component.
- **Drag & drop**: lift a cropped row with shadow, ghost the origin, cut to the "after" frame and pop the resulting badge.
- **Light ↔ dark**: dark frame on its own layer revealed with a diagonal clip-path polygon sweep; notifications must be identical in both frames.
- **Accordion collapse**: slice the expanded export into header / body / footer at exact pixel rows; clip body height, translate footer up, swap header to collapsed export at 50%. All slices from the same atlas at identical x.
- **Component showcase**: card stack — components on white cards, front card shows state changes (filter selected, row selected, collapse/expand, dropdown open/close with container height animating), then lifts (-100 px, scale 1.08, blur 14 px) revealing the next; hide cards deeper than 1.
- **Status wall**: transparent pill exports only (no screen crops), rows at 25% opacity, sequential highlight (opacity→1, scale 1.18).
- **Logo loop**: zoom from logo icon (scale 1→14, ease in) into the collage; reverse at the end; same start/end frame.

## 6. Check before rendering

Render stills with a small Playwright script (`window.render(t)` → screenshot) at 12–24 timestamps, tile into a contact sheet with PIL, read it. Check: crops aligned, no white boxes, cursor on targets, no overlaps, counts/text identical across transitions. Fix, re-check only affected times.

## 7. Render — HD first, 4K after approval

0. **Draft (optional, fast)**: `node scripts/render.js page.html draft.mp4 30 1 0 <frames@30fps>` — no motion blur, for approving the story and timing before the slow renders.
1. **HD preview (1920×1080, 60 fps, motion blur)** of the full video → send to the user for review. Iterate in HD; for changes to one section, render that section as a separate clip for approval, then merge.
2. **Only after the user confirms the HD version**: render the full video in **4K** (3840×2160: run the same segments with `SCALE=2`, same motion-blur settings). Optionally offer a ~7 s 4K test first. 4K full blur takes ~20 min per 7 s on 2 cores (~2–2.5 h for 45 s) — tell the user the estimate.

Use `scripts/render.js` (Playwright + ffmpeg): renders sub-frames per frame across a shutter, averages with `tmix`, writes H.264. With `sub = auto` the blur is adaptive, as the preset asks: samples = ceil(frame-corner travel over a 270° shutter / 1 px), at most 11, one sample on holds (needs the engine's `window.__motion`). Measured: ~5.5 samples per frame on average for the smooth example, so it is also faster than a fixed 6.

`node scripts/render.js page.html out.mp4 fps sub startFrame endFrame [shutter]`

- Argument order: `html out fps sub f0 f1 shutter` — double-check when calling by hand.
- Split the timeline into segments (≤300 frames). Smooth style: `auto` everywhere. Fixed counts for the dynamic style: SB=6, shutter 1; fast moves (whips, logo zoom): SB 12–16, shutter 0.5–0.6. Generate the list with a small Python script from the fast intervals.
- `python3 scripts/segments.py <seconds> "a-b,c-d"` writes `segs.txt`/`list.txt` from the fast intervals.
- Run 2 in parallel: `export PAGE=/abs/index.html; cat segs.txt | xargs -P 2 -I{} scripts/runseg.sh "{}"`, then `ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4`. Run in background, monitor with an until-loop.
- Fixing one part: re-render only the segments covering it and re-concat.
- Background jobs stop at 2 h: on restart, check which segments have the full frame count (`ffprobe -count_packets`) and render only missing ones.
- Transparent output on request: PNG frames with `omitBackground:true` + transparent body; encode ProRes 4444 (`prores_ks -profile:v 4444 -pix_fmt yuva444p10le`) and VP9 WebM (`yuva420p`); verify alpha by decoding a frame.

## 8. Deliver

Send the MP4; reply with a short timeline (mm:ss) of what happens, what was changed in Figma, and any compromises (upscaled areas, created states).
