# UI Showcase Video — Claude skill

A Claude skill that turns real product screens from Figma into a polished UI showreel video: logo intro/outro loop, camera pushes, whip transitions, scripted cursor clicks, state changes, component showcases and motion blur. HD preview first, 4K final.

The UI is never redrawn — only exported Figma pixels are animated. Missing states (selected, collapsed, filtered, dark mode) are created in Figma first.

## What it does

1. Asks for Figma links (flows + components), any reference videos, and confirms the story order.
2. Makes the design data realistic in Figma (unique names, counts matching filters, existing statuses only).
3. Exports frames and components, builds a deterministic HTML animation, checks it with contact sheets.
4. Renders an HD preview with motion blur; after approval renders the full video in 4K.

## Sub-skills

- `live-site/` — film a deployed website (no Figma) frame by frame on a paused clock: scripted scroll, hovers and clicks, a calm stage with slow camera close-ups, elements that run out of the screen, 16:9 or 4:5 for social feeds, HD preview → 4K. Two worked examples (multi-page overview, single-page close-up film). See `live-site/LIVE-SITE.md`.

## Requirements

- Claude with skills enabled and the **Figma connector** connected
- A code workspace where Claude can run: Python 3 (Pillow, numpy, scipy), Node.js + Playwright (Chromium), ffmpeg

## Install

**Claude app (claude.ai / desktop):** download `skills/ui-showcase-video` as a ZIP (zip the folder itself), then Settings → Capabilities → Skills → Upload skill.

**Claude Code:** copy the folder into your skills directory:

```bash
git clone https://github.com/anaraz/ui-showcase-video-skill
cp -r ui-showcase-video-skill/skills/ui-showcase-video ~/.claude/skills/
```

## Use

Ask Claude something like: *"Make a UI showcase video for our product from these Figma flows"* and share the Figma links.

## Structure

```
skills/ui-showcase-video/
  SKILL.md              instructions Claude follows
  engine/runtime.js     deterministic animation engine: smooth PCHIP camera + zoom preset, camera QA, metrics build-in, cursor, clicks, rows, drawers, sweeps, logo loop
  engine/runtime.css    stage and layer styles
  engine/fx.js          14 launch presets: card rush, wheel reveal, AI prompt send, integration flow, expand & fill, snap board, chart morph, page tour, stack & build, ui unfold, spin cut, hover drop, desk reveal, horizon title
  scripts/render.js     Playwright + ffmpeg renderer, fixed or adaptive (sub=auto) motion blur, SCALE=2 for 4K
  scripts/stills.js     frames at given timestamps for checks
  scripts/sheet.py      contact sheet from stills
  scripts/segments.py   render segment list (fast moves get more sub-frames)
  scripts/runseg.sh     resumable segment render
examples/smooth-camera/  14 s example of the default style: preset zooms on one PCHIP path, metrics build-in, adaptive blur
examples/launch-presets/ 39 s reel showing all 14 launch presets on the InteleTravel screens
examples/inteletravel/   52.5 s example of the dynamic style (whips, fast pushes): scene file, storyboard, WebP assets
```

## License

MIT
