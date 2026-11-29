# Showreel — Knowledge Base

The three prompts from [`prompts/motion-design/`](../prompts/motion-design/README.md), applied to this repository.
Every video is rendered from code: one HTML file per piece, a pure `seek(t)` function, captured frame by frame with Playwright.

| # | Piece | Prompt | Output |
|---|-------|--------|--------|
| 1 | **One Shape** — a single element morphs through 13 UI states | [UI Morph Showreel](../prompts/motion-design/01-ui-morph-showreel.md) | [`01-ui-morph/one-shape.mp4`](01-ui-morph/one-shape.mp4) · 1440×1440 · 60 fps · 14 s loop |
| 2 | **Gallery** — 2,800 posters on walls that are the letters KNOWLEDGE BASE | [Prompt Motion 3D Gallery](../prompts/motion-design/02-prompt-motion-3d-gallery.md) | [`02-3d-gallery/gallery.mp4`](02-3d-gallery/gallery.mp4) · 1920×1080 · 30 fps · 20 s |
| 3 | **Hash to Library** — a `#` becomes a heading becomes a library | [Concept Showreel](../prompts/motion-design/03-concept-showreel.md) | [`03-concept/hash-to-library.mp4`](03-concept/hash-to-library.mp4) · 1920×1080 · 60 fps · 15 s loop |

All three use real data from this repo: the 282 note names, the size of the biggest notes
(`mac.md` 89 KB, `travel.md` 80 KB, `git.md` 39 KB …), the first lines of `git.md`,
and the O RLY? parody covers from [`images/`](../images).

## 1 · One Shape

`Button → loader → check → dynamic island → player (play/pause morph) → scrub → volume slider
(stretches past max) → toggle → liquid tab indicator → chart with tooltip → ⌘K → type "kube" → enter → toast → button`

- 7 bars at 120 BPM, one event per beat; the last frame flows into the first (springs are cyclic sums).
- Springs are closed-form step responses; a property that changes target N times is the sum of N springs.
- Toggle knob and tab indicator: left and right edges on different springs, so the leading edge stretches.
- Drags are direct manipulation: the value is computed from the cursor while held, then springs back from wherever it was released.
- Soundtrack: an original 120 BPM track composed in numpy ([`audio.py`](01-ui-morph/audio.py)),
  analysed with numpy only (spectral flux → autocorrelation tempo → comb phase → downbeat, refined to the sample),
  UI sounds placed by their measured peak.
- Motion blur: 4 subframes per frame, blended with ffmpeg `tmix`.

## 2 · Gallery (three.js)

Signature shot: the camera pulls back from a single card until the corridors of posters resolve, seen from above,
into the letters **KNOWLEDGE BASE**, while an orange light traces the **O**.

1. **Rack focus** — macro on a card's edge, focus pulls onto the poster.
2. **Dolly** back — one of hundreds on a curved wall; an orange wave runs along it, each card tilts as it passes (spring impulse response computed in the vertex shader).
3. **Crane** up and over the wall — the corridors behind.
4. **Push-in** — one card unhinges and falls toward the camera with weight; the note printed on its back lifts off as 3D Geist type, line by line.
5. **Pull back** — far back and up; the O is traced in light.
6. **Settle** on the wordmark and the repo address.

MeshPhysicalMaterial everywhere, PMREM `RoomEnvironment`, key/fill/rim with PCF soft shadows whose frustum follows the subject
(bias from texel size), fog, ACES, bokeh only on shots 1 and 4, near/far fitted every frame, seeded randomness.
`index.html` is self-contained (atlas, wordmark plan and Geist are inlined; three.js from jsDelivr). Open it to preview at 60 fps;
`?render` drives it from time only, `?t=12.5` shows one frame.

## 3 · Hash to Library

| Bar | Technique | What happens |
|-----|-----------|--------------|
| 1 | Hook | a caret becomes a `#`, it spins, its four strokes become baselines |
| 2 | Kinetic type | `kubernetes`, `terraform`, `git rebase`, `282 notes` slam in on the beat |
| 3 | Shape morph | words → pills → circles → squares → 12 squares |
| 4 | 2D → 3D | the grid tilts isometric, extrudes into blocks sized by real notes, lines up |
| 5 | Data | front view: the blocks are a bar chart; `mac.md · 89 KB` |
| 6 | UI | bars become rows, type `git`, filter, enter → the real `git.md` |
| 7 | Strongest | the 282 note names stream through a tunnel and converge into the wordmark (riser) |
| ½ | End title | *Knowledge Base*, then it folds back into the caret: last frame = first frame |

Soundtrack written with the Web Audio API in an `OfflineAudioContext` (kick on every beat, riser into bar 7,
a hit on every scene change), exported to WAV by [`tools/audio.mjs`](tools/audio.mjs).
Directional motion blur from velocity (per-element SVG filters) plus 3 subframes blended with `tmix`.

## Re-render

```shell
# one frame per beat to check, then the full render
node tools/render.mjs stills 01-ui-morph/index.html /tmp/stills 1440 1440 0.25,0.75,1.25
node tools/render.mjs video  01-ui-morph/index.html video.mp4 1440 1440 60 4 14 render 0.5
python3 01-ui-morph/audio.py /tmp          # song + soundtrack.wav

./02-3d-gallery/build.sh <Geist-Bold.ttf> <node_modules/opentype.js>   # from npm: geist, opentype.js
node tools/render.mjs video 02-3d-gallery/index.html gallery.mp4 1920 1080 30 1 20 render
# (set LOCAL_LIBS=<node_modules dir> if the jsDelivr CDN is not reachable)

./03-concept/build.sh
node tools/audio.mjs 03-concept/index.html soundtrack.wav
node tools/render.mjs video 03-concept/index.html video.mp4 1920 1080 60 3 15 render 0.5
```
