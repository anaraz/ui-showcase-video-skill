# Example: InteleTravel advisor platform

A 52.5 s desktop + mobile showreel built only with the engine (`skills/ui-showcase-video/engine`). Open `index.html` in Chromium and call `render(t)` from the console, or render it:

```bash
cd examples/inteletravel
# draft: 30 fps, no motion blur
node ../../skills/ui-showcase-video/scripts/render.js index.html draft.mp4 30 1 0 1575
# HD with motion blur, split into segments, 2 in parallel
python3 ../../skills/ui-showcase-video/scripts/segments.py 52.5 "0.8-2.65,7.3-7.95,18.65-19.3,35.85-36.5,41.75-42.4,46.55-47.2,49.55-51.7"
export PAGE=$PWD/index.html
cat segs.txt | xargs -P 2 -I{} ../../skills/ui-showcase-video/scripts/runseg.sh "{}"
ffmpeg -f concat -safe 0 -i list.txt -c copy showreel_hd.mp4
```

Assets are 2x Figma exports (2880×1800) saved as WebP q90 and shown at 1x on a 1440×900 plane.

## Storyboard

| Time | Scene | Recipes |
|---|---|---|
| 0:00–0:03 | Logo, zoom into the icon, tilted collage settles on Home | logo-zoom, collage-settle |
| 0:03–0:07 | Planner → Flights: search, results build in, View offer, Add, cart badge | click-press, rows-build, badge-bump |
| 0:07–0:12 | Whip to Stays: typing, city dropdown, calendar, guests, Search | whip, typing, dropdown-reveal |
| 0:12–0:16 | Stays list with map, pin popover, hotel, cart drawer | rows-build, pop, drawer |
| 0:16–0:22 | Event, ride, cart drawer, Create proposal | rows-build, badge-bump, drawer |
| 0:22–0:26 | Success modal, map markers on the proposal | modal-pop |
| 0:26–0:32 | Management chart bars grow, proposals rows, Clients rows, client card | bars-grow, rows-build |
| 0:32–0:36 | Reporting: goal ring, insight bars, reports rows, Generate report drawer | ring-fill, bars-grow, drawer |
| 0:36–0:42 | Learning tabs, light → dark → high-contrast sweep | theme-sweep |
| 0:42–0:47 | Resources, profile menu, Settings dialog, Help center | menu-pop, dialog-backdrop |
| 0:47–0:50 | Three phones slide up | phones-row |
| 0:50–0:52 | Collage tilts away into the logo (same frame as 0:00, loops) | collage-settle, logo-zoom |
