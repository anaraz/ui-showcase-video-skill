# Sub-skill: live site → calm showcase

Use when the source is a **deployed or local website** (no Figma), and the user wants a calm "screen on a stage" video:
the real site scrolls, hovers and clicks inside a rounded screen on a coloured backdrop (ref style: Eloqwnt / Behance
"framed screen" covers). The site itself is filmed, never redrawn.

Files here: `shim.js` (deterministic time), `capture.py` (story → PNG frames), `composite.py` (stage + overlays → MP4).
`capture.py`/`composite.py` are the ar-portfolio example (home full scroll → Who am I with sport figures running in →
Skills); copy and edit the `SCENES` list and the overlay block for a new site.

## 1. Kickoff
Ask (one message): site URL (or repo to serve locally), scene order (pages, which interactions to show), length
(default ≤30 s), backdrop colour, any element that should break out of the screen (figures, logo, product). Confirm, then build.

## 2. Serve and survey
- Serve the site locally with `rserve.py <dir> <port>` (Range requests). `python3 -m http.server` has no Range support:
  `<video>` can't seek, every site video stays frozen on its first frame in the capture. Web fonts still need network.
- Viewport 1440×900, DSF 1. Get page heights and section tops (`getBoundingClientRect().top + scrollY`), take a few
  screenshots per page to pick scroll stops and hover targets. Note sticky/scroll-driven sections: they need more scroll per second of story.

## 3. Deterministic capture (the important part)
A screen recording judders and misses frames. Instead render every frame on a paused clock:
- `ctx.new_cdp_session(pg)` → `Animation.enable` + `Animation.setPlaybackRate {playbackRate:0}`: CSS animations and
  transitions stop running in real time (persists across navigations of the same page).
- `pg.clock.install(); pg.clock.pause_at(...)` **before** `goto`: Date, timers, rAF, performance.now advance only via
  `pg.clock.run_for(ms)`. Without `pause_at` the fake clock still runs in real time.
- `shim.js` (init script):
  - `window.__sync()` sets every `document.getAnimations()` item's `currentTime` from the fake `performance.now()`,
    finishes ended ones; animations first seen start from ≤34 ms, so page-load reveals play on camera instead of finishing during load.
  - `<video>`: `play/pause/paused` are faked; `__sync` seeks each "playing" video to its clock time (awaits `seeked`),
    fires `timeupdate`; it never reaches `ended` (sites that auto-scroll on `ended` would fight the script).
  - `scroll-behavior:auto!important`.
- Per frame: `scrollTo({top, behavior:'instant'})` + dispatch `scroll` → `mouse.move` → `clock.run_for(1000/fps)` →
  `__sync()` → `screenshot`. ~12 frames/s on 2 cores (1800 frames ≈ 2.5 min); frames with playing videos are slower (a seek per video per frame),
  so run long captures in the background (`setsid nohup … &`) and poll the frame count.
- Scroll: PCHIP through keyframes `(t, y)` (monotone, flat holds, no overshoot). Calm = holds of 0.5–1.5 s on each
  section, ≤800 px/s through plain sections; sticky stacks need ~900 px per card.
- Mouse: keyframes are points or **CSS selectors** resolved live every frame (centre of the first client rect), eased
  between. Hover-driven layouts (folders opening, cards moving) shift targets; fixed coordinates miss them.
- Clicks that animate before navigating (JS `setTimeout` → `location.href`): `soft=True` — click, keep filming frames
  until `pg.url` changes (catch the context-destroyed error), then wait for load. Mouse selectors accept `sel@i` for the i-th match.
- Clicks that navigate: `with pg.expect_navigation(): pg.mouse.click(...)`, wait `networkidle`; the clock stays paused,
  so the next frame is the new page at its own t=0 (hard cut, like real navigation).
- The site's own custom cursor is filmed as part of the page (real hover states). Without one, draw a cursor in composite.
- Dry run first: `python3 capture.py 30` saves every 30th frame → contact sheet → fix scroll stops and targets.

## 4. Stage composite
- 1920×1080. Screen = capture scaled 0.9 (1296×810), centred, radius 16, soft shadow; backdrop = brand colour with a
  light vignette (no busy gradients). No camera moves, no zooms: the calm comes from the steady screen.
- Elements breaking out of the screen (ex. pixel sport figures): hide them on the page during the entrance
  (`opacity:0` via a class), record their per-frame canvas/element image and rect in `meta.json`, and draw them in
  composite: start big outside the screen (on the backdrop), run in, shrink into their real rect; pixels outside the
  screen in a backdrop-contrast colour (white), inside in their page colour, outside part fades as they settle;
  at the landing frame the page shows the real ones (same pixels, no visible handover).
  Position eases out, size lags (smoothstep 0.25→1) so they are still big when crossing the edge.
- Pipe RGB to ffmpeg: `libx264 -preset veryfast -crf 14 -pix_fmt yuv420p` (HD preview). 4K: capture at DSF 2 and
  scale 1.8 on a 3840×2160 stage, only after HD approval.

## 5. QA
Contact sheet of the whole video (every 30th frame) plus a dense sheet for each special moment (entrance, clicks,
hovers). Check: reveals play (not already finished), hovers land on targets, no frame shows a half-loaded page,
handovers between overlay and page are invisible, total length.
