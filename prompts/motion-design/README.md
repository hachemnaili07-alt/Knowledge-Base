# Motion Design Prompts

Reusable prompts for building motion graphics videos and 3D web scenes
in code (HTML + Playwright + ffmpeg).

| # | Prompt | Output | Starts by |
|---|--------|--------|-----------|
| 1 | [UI Morph Showreel](01-ui-morph-showreel.md) | 15s square MP4, one shape morphing through UI states | Asking for inputs (UI states, colour, song) |
| 2 | [Prompt Motion 3D Gallery](02-prompt-motion-3d-gallery.md) | three.js HTML page + 20s 1080p MP4 | Describing the shot list, then building |
| 3 | [Concept Showreel](03-concept-showreel.md) | 15s 1080p MP4 with a code-generated soundtrack | Concept + beat storyboard, then building |

## Usage

Paste the whole prompt into Claude Code. Each prompt's `<start>` section
says whether it asks questions first or builds straight away.

Prompt 2 assumes the `html-demo` skill is installed:

```shell
npx skills add MengTo/Skills --skill html-demo
```

## Results

All three prompts applied to this repository: see [`showreel/`](../../showreel/README.md).
