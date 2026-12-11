# MIKROLET — Phase 1 prototype

Unity project for the browser-first mikrolet driving game.

## Open and build

Open this folder in Unity Hub using **6000.6.3f1** with **Web Build Support** installed.
The editor version is recorded for reproducibility; its fit with the PRD's LTS requirement must be settled before production.

- Active scene: `Assets/_Mikrolet/Scenes/CityPrototype.unity`.
- Menu: `MIKROLET > Phase 1 > Create Prototype`.
- Menu: `MIKROLET > Phase 1 > Build Web`.
- Command line: run `Tools/Build-Web.ps1 -Phase 1` in PowerShell. Use `-Phase 0` for the original spike.
- Web output: sibling folder `MIKROLET-Web-Phase1`.
- Preview: run `Tools/Start-Preview.ps1` or `node Tools/Serve-Web.cjs`, then open `http://127.0.0.1:8080`.
- Serve that folder over HTTP; do not open `index.html` using `file://`.

The user approved Phase 0 and requested three browser journeys for Phase 1, overriding the PRD's initial ten-journey test count for this phase. The original `WebSpike.unity` remains available as the technical validation scene.

## Driving and passenger prototype

W / Up accelerates. S / Down brakes and then reverses. A / D (or Left / Right) steers. Space is the handbrake. E interacts with a stop below 3 km/h, R recovers to the terminal, P / Esc pauses. Click the canvas to focus keyboard input.

The greybox has Terminal (z=0), School (z=24) and Market (z=-24), with marked 4.5 m interaction radii. Waiting capsule passengers have locked fares and unique trip IDs. The terminal has nine passengers for the school to exercise the eight-seat capacity; School has one for Market; Market has one for Terminal. Press E once for each boarding passenger. At a correct destination, one E drops off all matching onboard passengers. Target stops turn yellow while a matching passenger is onboard.

The placeholder minivan uses a kinematic Rigidbody, swept box checks against obstacle blocks, fixed upright orientation, and bounded movement. These are prototype arcade controls, not production wheel physics. Recovery preserves passengers, balance and receipts. Every valid completed passenger trip credits its fare once; an independent ledger also rejects duplicate trip IDs. Passengers transition through Waiting → Boarding → Onboard → Exiting → Despawned.

Balances and passenger state are in memory for Phase 1. Reload starts a fresh session at Rp10,000; persistent save/load and garage customization belong to Phase 3. HUD is English diagnostic text, not the final GPT Images workshop UI.

`node Tools/Phase1-Browser-Test.cjs` runs the three journeys with real browser keyboard events and read-only gameplay telemetry. It also checks moving pickup rejection, steering, full capacity, unique seats, wrong destination, pause, recovery, repeated interaction, resize and scene reload. `PhaseOneChecks.Run` validates transaction/state invariants before every Phase 1 Web build.

URP uses the template's lightweight Mobile pipeline, 2x MSAA, no depth/opaque camera textures and a 40 m shadow distance. Web build compression is disabled for the first local HTTP test; release transfer compression and production budgets remain future work.

## Approved direction

User-supplied vehicle sources are archived in `SourceAssets/Vehicles/UserDrop-2026-12-10/`. See `Documentation/VEHICLE-ASSET-INVENTORY.md` and `vehicle-source-manifest.json` for the phase plan, source mapping and verified checksums. These sources await Phase 2 model validation.

World references and the supplied base character are archived in `SourceAssets/World/UserDrop-2026-12-10/`. See `Documentation/WORLD-ASSET-INVENTORY.md` and `world-source-manifest.json` for the ten-complex/thirteen-stop masterplan mapping and Blender production plan. Most entries are reference images; they have not yet been modeled. The character FBX awaits validation.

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
