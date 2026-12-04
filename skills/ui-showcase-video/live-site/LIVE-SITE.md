# Sub-skill: live site → calm showcase video

Use when the source is a **deployed or local website** (no Figma) and the user wants a calm product film: the real
site scrolls, hovers and clicks inside a rounded screen on a coloured backdrop, optionally with slow camera close-ups
and elements that run out of the screen. The site is filmed frame by frame, never redrawn and never screen-recorded.

Two worked examples (ar-portfolio, Dec 2026):

| Files | Film | Output |
|---|---|---|
| `capture_overview.py` + `composite_overview.py` | multi-page overview: home full scroll → Who am I → Skills → a folder page; no camera moves | 16:9, 1920×1080, 60 fps, ~40 s |
| `capture_flow.py` + `composite_flow.py` | product flow cover (NDA redesign): static legacy screen → Arc UI image-compare slider reveals the new product → filters, bulk select, request modal; studio backdrop with rainbow light, frosted glass frame, drawn cursor, hard zooms | 16:9, 1920×1080 (scale 2 → 4K), 60 fps, ~21 s |
| `capture_closeup.py` + `composite_closeup.py` | one page with camera close-ups on figures and photos, figures running in from outside the screen | 4:5, 2160×2700 (4K), 60 fps, ~18 s |

Shared: `rserve.py` (static server with Range requests), `shim.js` (deterministic time). Copy an example, edit its
`SCENES` list (capture) and `CAM` / overlay block (composite).

## 1. Kickoff (one message, then build)
Ask only what changes the build:
- URL or repo to serve, and the scene order: which pages, which hovers/clicks, what to linger on.
- Length (social clips: 15–20 s; overviews: ≤40 s) and **format**. For a LinkedIn/Instagram feed default to **4:5
  (1080×1350, 4K 2160×2700)**; 16:9 only for site/YouTube/desktop. Say why in one line if they asked for 16:9 for a feed.
- Backdrop colour (default: the brand colour), elements that should break out of the screen, sound (default none).
- Reference videos, if any: read them as pacing and camera language, not as layouts to copy.
Then: HD preview first, 4K only after the user approves the HD.

## 2. Serve and survey
- Serve the repo locally: `python3 rserve.py <site dir> 8766`. **Never `python3 -m http.server`**: it has no Range
  support, `<video>` can't seek and every site video stays frozen on its first frame (it looks like a dark poster).
- Background servers die between chat turns: check `curl -s -o /dev/null -w "%{http_code}" localhost:8766/…` before
  each capture and restart if needed.
- Viewport 1440×900. Survey with plain Playwright: page heights, section tops (`rect.top + scrollY`), rects of hover
  targets, sticky sections (they eat ~900 px of scroll per card), what each hover does, which clicks animate before
  navigating. Take a few screenshots per page.

## 3. Deterministic capture
Screen recordings judder and drop frames. Render every frame on a paused clock instead:
- `cdp = ctx.new_cdp_session(pg)`; `Animation.enable`; `Animation.setPlaybackRate {playbackRate: 0}` → CSS animations and
  transitions stop running in real time (persists across navigations of the page).
- `pg.clock.install(); pg.clock.pause_at(1000)` **before** `goto`. Without `pause_at` the fake clock runs in real time.
- `shim.js` as init script:
  - `__sync()` sets every `document.getAnimations()` item's `currentTime` from the fake `performance.now()` and finishes
    ended ones; an animation first seen starts from ≤34 ms, so load reveals play on camera instead of during load.
  - `<video>`: `play/pause/paused` faked; `__sync` seeks each playing video to its clock time (awaits `seeked`), fires
    `timeupdate`, never reaches `ended` (sites that auto-advance on `ended` would fight the script).
  - `scroll-behavior: auto !important`.
- Per frame: `scrollTo({top, behavior:'instant'})` + dispatch `scroll` → `mouse.move` → `clock.run_for(1000/fps)` →
  `__sync()` → screenshot.
- **Capture density = the zoom you need.** DSF 1 for a fixed stage (16:9 overview), DSF 2 for HD with close-ups up to
  ~2.4×, DSF 4 for 4K with close-ups (save JPEG q95; PNG at 5760×3600 is slow). Speed on 2 cores: DSF 1 ≈ 12 fps,
  DSF 4 ≈ 1.5 fps; frames with playing videos are slower (one seek per video per frame; sticky stacks keep earlier
  cards' videos playing). Run long captures detached (`setsid nohup … &`) and poll the frame count.
- Record what the composite needs in `meta.json` per frame: mouse position, rects of things the camera frames
  (hover photos, a strip), and the per-frame image + rect of any element that will break out of the screen.
- Dry run: `python3 capture_overview.py 30` saves every 30th frame → contact sheet → fix stops and targets.

## 4. Scripting the story
- **Scroll**: PCHIP through `(t, y)` keyframes (monotone, flat holds, no overshoot). Calm = 0.5–1.5 s holds per
  section, ≤800 px/s through plain sections.
- **Mouse**: keyframes are points or CSS selectors resolved live every frame (`sel@i` = i-th match), eased between.
  Hover-driven layouts move their targets; fixed coordinates miss them.
- **Clicks**: navigating click → `with pg.expect_navigation()`, wait `networkidle`, next frame is the new page at its
  t=0 (hard cut). Click that animates first (`setTimeout` → `location.href`) → `soft=True`: keep filming until the URL
  changes, then wait for load.
- The site's own custom cursor is filmed as part of the page; draw one in the composite only if the site has none.
- **Pacing the user asked for repeatedly**:
  - show each hover result ≥0.6 s, photos ~0.6–1 s each;
  - when a card plays a video, hold it until its first ~4 s are visible; the following cards can swipe at the normal pace;
  - start a hover only after the page reveal has finished.

## 5. Stage and camera (composite)
- **Stage**: screen = capture scaled to ~90% (16:9) or ~96% of the width (4:5), centred, rounded corners, soft shadow;
  backdrop = brand colour + light vignette.
- **Camera = keyframed shots**: `(t, centre x CSS, centre y CSS, zoom)`, one PCHIP path through all keyframes, zoom in log space (see 6a).
  - Moves are slow: 1.1–1.65 s, then a hold with a slow drift (zoom +3–8%) while things happen. Zoom depths: the approved preset in SKILL.md.
  - Never let the camera chase targets with a spring or snap between items: that reads as "fast drags".
  - For a run of hovers (four photos), frame one region that contains all of them and drift across it.
- **Framing rules**:
  - No half-cut words or heading fragments at the crop edge: move the frame or widen it.
  - Clamp the crop to the stage; showing the screen edge with clean backdrop below is fine.
  - Lean the zoom on the screen content, never on blank page.
- **4K efficiently**: don't build a giant stage. For each output pixel region compute the crop box, resize the backdrop
  crop, resize the matching region of the high-DSF site frame (`Image.resize(size, box=…)`), paste with a rounded mask
  drawn in output coordinates, draw overlays in output coordinates. ~0.25 s/frame at 2160×2700.
- Encode: preview `libx264 -preset veryfast -crf 14`; 4K final `-preset medium -crf 14`, `yuv420p`, `+faststart`.

## 6. Elements breaking out of the screen (ex. pixel sport figures)
- On the page: hide the real elements during the entrance (class → `opacity:0`), record their per-frame canvas
  image + rect; at the landing frame remove the class, so the page shows the same pixels (invisible handover).
- In the composite each element starts huge outside the screen (on the backdrop) and runs to its real rect. Defaults
  the user signed off:
  - 7× size at the start;
  - 2.1 s run per figure, with ease-out-back on x (overruns the slot by a few % and settles);
  - size shrinks fast (smootherstep 0→0.8);
  - a running bob of 10% of their height that dies out as they land.
- **Spacing**: stagger the starts so they enter one by one (~0.4 s apart). At 0.1 s apart, big figures pile into one blob.
- Colour: inside the screen in their page colour, outside in a backdrop-contrast colour (white); the outside part fades
  out as they settle.

## 6a. Smoothness rules (non-negotiable)
- Subpixel compositing: draw slider, chips, cursor, highlights into the captured site frame (site px), give the site
  frame its own antialiased rounded alpha (computed once) and a transparent pad, then place it with a single
  `resize(size, box=fractional)`; crop the 2× stage the same way. Integer-rounded pastes/masks/overlays = visible jitter.
- Camera: PCHIP through `(t, cx, cy, log zoom)` keyframes → one continuous move with no stops between keyframes and no
  overshoot. Holds are repeated keyframes. Smootherstep per segment looked fine on paper but stops every second.
- Motion blur: average 3 renders at t ± 1/4 frame (180° shutter). Cost ×3 (~0.45 s/frame at 1080p on 2 cores).
- Measure before sending: phase-correlation shift between consecutive frames (480×270 grey, Hann window); report
  mean and p95 of |Δshift|. Target mean ≲0.1, p95 ≲0.3 px/frame² (1080p). The stop-go + rounded version measured 0.30 / 1.73.
- Opening is a per-film choice: an intro from an empty stage is fine. `OFF` in the composite trims the timeline start if a film should open on an already-composed shot.

## 6e. Camera direction
- Write the shot list first: for every click/metric, which framing contains it. Merge framings that can share one frame.
- A move happens only when the next focus is outside the current frame; never re-centre on something already visible.
- Moves 1–1.6 s, holds ≥0.7 s with slow drift; zoom 2–2.5× on drawers, sheets, filters, gauges.
- Verify every click lands ≥15 CSS px inside the frame at its time, and run `camcheck.py composite.py END` for move list and
  peak speeds (≤ ~1000 px/s at 1080p; a push that also zooms 2× can reach ~1300).
- Adaptive motion blur: sub-samples per frame = ceil(camera travel over a 270° shutter / 1 px), 1 on holds, max 11.
- Approved reference (Tessera cover v3, `composite_flow.py`). camcheck output for that film:
  ```
  move  4.40– 6.05  1.65s  peak   853 px/s   push 1.10→2.00 onto the hero metric
  move  6.67– 7.92  1.25s  peak   292 px/s   pull to 1.65 while the page scrolls (same window)
  move  8.55–10.05  1.50s  peak   816 px/s   push 1.70→2.35 into the Age sheet
  move 10.78–12.17  1.38s  peak   681 px/s   pull to 1.72 with the second scroll: findings + Workload sheet
  move 14.92–18.72  3.80s  peak   662 px/s   one slow push across the page change onto the gauge (2.20)
  move 19.27–20.82  1.55s  peak  1321 px/s   1.16→2.05 into the filter panel
  move 21.67–22.78  1.12s  peak  1044 px/s   pull to 1.70: select-all, bulk bar, toast in one frame
  ```
  Everything between those moves is a hold. The Age sheet's close button, the Workload sheet's rows and the drawer's
  Show button were already inside their frames, so the camera did not move for them.
- Write a new film's CAM table as one line per shot (move-in keyframe + end-of-hold keyframe), with a comment naming
  what the frame contains, then run camcheck and compare against the numbers above.

## 6c. Metrics build-in (redesigned screens only)
- `metrics_in.js`, injected after the clock is paused: `__metricsIn({ when, numbers, bars, barsX, dots, rings, fades })`.
  `when(el)` returns the start time in seconds; for a before/after slider, solve the divider curve for the element's
  centre x so each metric builds just after the divider uncovers it (elements already uncovered start ~0.5 s in).
- Inject with `pg.evaluate('() => { ' + src + '; return 1; }')`: a bare function string would be called with `null`.
- Durations: count-up 1.0 s ease-out-cubic with a 0.45 s fade-up; bars 0.8 s, 70 ms stagger; progress 1.0 s; rings 0.9 s,
  150 ms per segment; dots 0.3 s, 6 ms stagger. Use `tabular-nums` while counting so digits don't jitter.
- Groups: numbers (count-up), bars (grow up), barsX (grow right), wipes (clip-path reveal: segmented bars, stacked bars,
  balance bars, chart SVGs), dots (6 ms stagger), pops (80 ms stagger: chips, chart points, legend items), rings (circle dash),
  arcs (path dash via getTotalLength: gauges), fades. A rAF scan builds anything new the first frame it is visible.
- Never animate the legacy/before screen.

## 6d. Shortening a real flow on camera (hidden steps)
When the story needs one click where the product has a menu + multi-step modal (e.g. Request → menu → 3-step modal → toast):
inject `opacity:0` for the menu, modal and overlay right before the click, then on the following frames click through the
steps with JS (`FLOW_JS`, one step per frame once its target exists), and remove the style when no overlay/modal is left.
The product's own result (toast, updated rows) shows, nothing fake is drawn. Cosmetic patches to the UI for the film (e.g. a
chevron on a button that now acts directly) are applied by a small rAF loop in the page. Tell the user both are film-only.

## 6b. Product flows in an app (lessons from the Tessera film)
- Get to the start screen in real time before pausing the clock (pre-roll), then film from there.
- Resolve click targets live and only accept the element actually on top at its centre (`elementFromPoint`): stale dialogs,
  backdrops and off-screen duplicates otherwise steal the cursor. Match text on the element's own text nodes (labels with badges).
- If a target isn't on screen yet, keep the cursor where it is; a click into nothing closes modals and derails the flow.
- Screenshots don't include the OS cursor: draw one in the composite from the recorded mouse + press state (scale 0.9 on press).
- Before → after: a static "before" screen and the live "after" capture split at the divider, Arc UI image-compare look
  (2 px white line, 40 px pill handle that morphs to 56×36 while dragged, chevrons spread, frosted Before/After chips that fade
  as the divider reaches them). Drag with the drawn cursor, then let the divider finish off the edge as the chrome fades.
- Glass stage: light wall + bluish floor, a soft blurred spectrum band as the light, the screen in a frosted bezel (blurred,
  milky backdrop + white rim), contact shadow on the floor. Prerender the stage at 2× and crop it per frame.

## 7. QA before sending
- Contact sheet of the whole film (every 24–30th frame) plus dense sheets (every 6–12th) for each entrance, push and
  click.
- Check that:
  - reveals play rather than appearing already finished;
  - videos actually play (they are not stuck on their first frame);
  - hovers land on their targets;
  - no frame shows a half-loaded page or a half-cut word at a crop edge;
  - text is sharp at the deepest zoom (crop a 1:1 detail);
  - the length is right.
- Send the MP4 with a short list of what changed. Mention any trade-off the user did not ask for, for example a
  section dropped to stay within the length.
