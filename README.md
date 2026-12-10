# MIKROLET — Phase 0

Unity project for the browser-first mikrolet driving game.

## Open and build

Open this folder in Unity Hub using **6000.6.3f1** with **Web Build Support** installed.
The editor version is recorded for reproducibility; its fit with the PRD's LTS requirement must be settled before production.

- Scene: `Assets/_Mikrolet/Scenes/WebSpike.unity` (created by the build script).
- Menu: `MIKROLET > Phase 0 > Create Test Scene`.
- Menu: `MIKROLET > Phase 0 > Build Web`.
- Command line: run `Tools/Build-Web.ps1` in PowerShell.
- Web output: sibling folder `MIKROLET-Web-Phase0`.
- Serve that folder over HTTP; do not open `index.html` using `file://`.

The Phase 0 scene is a technical validation arena. WASD/arrows move the cube, R resets, P/Esc toggles pause. The camera follows the cube. The labels report position, input frames, reset count and approximate FPS. There is no passenger, economy or driving physics system yet.

URP uses the template's lightweight Mobile pipeline, 2x MSAA, no depth/opaque camera textures and a 40 m shadow distance. Web build compression is disabled for the first local HTTP test; release transfer compression and production budgets remain future work.

## Approved direction

- Miniature diorama world, rounded toy-like vehicle forms, matte materials, tropical pastel colors.
- Minimal, distinctive mechanic/workshop UI; English is the default language.
- Final UI artwork (cards, panels, buttons, icons and decorative frames) must be generated with GPT Images. Unity code handles interaction, layout and dynamic text. Phase 0 contains diagnostic text only, not final designed UI components.
- Fictional parody-inspired automotive and parts brands with original, distinct GPT Images logos. Apply consistently to vehicles, parts, garage signage and catalogues.
- No final 3D or UI artwork production before the relevant phase gate.

## Phase gates

0. Foundation and working browser spike.
1. Placeholder driving, passengers and one-time payouts; ten journey tests.
2. Modular diorama vehicle and two wheel/bumper variants.
3. Garage, economy and persistent customization.
4. Eight-zone world, content, traffic and recovery systems.
5. Audio, final UI and first-session playtesting.
6. Browser optimization, regression checks and release.

Complete and review one phase before proceeding. Phase 0 does not demonstrate final visual quality, production performance or a completed game.

## Technical references

- [Unity custom build scripts](https://docs.unity.com/en-us/engine/6000.6/manual/building-and-publishing/build-customize-build-pipeline/build-script-build)
- [Unity Web deployment and compression](https://docs.unity.com/en-us/engine/6000.0/manual/platform-specific/webgl/building-distribution/deploying)
