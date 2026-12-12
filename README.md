# MIKROLET — main diorama map

Unity project for the browser-first mikrolet driving game.

## Open and build

Open this folder in Unity Hub using **6000.6.3f1** with **Web Build Support** installed.
The editor version is recorded for reproducibility; its fit with the PRD's LTS requirement must be settled before production.

- Main scene and build index 0: `Assets/_Mikrolet/Scenes/MasterMap.unity`.
- Menu: `MIKROLET > Main Map > Import and Set as Main Scene` rebuilds the scene from the prepared Blender export.
- Menu: `MIKROLET > Main Map > Build Main Web` (use this while the project is already open in Unity).
- Command line: run `Tools/Build-Web.ps1` with this project closed in Unity. Main is the default; explicit `-Phase 2`, `-Phase 1` and `-Phase 0` retain the earlier scenes.
- Web output: sibling folder `MIKROLET-Web-Main`.
- Preview: run `Tools/Start-Preview.ps1` or `node Tools/Serve-Web.cjs`, then open `http://127.0.0.1:3300`. The port is fixed in `Tools/preview-config.cjs`; do not use another port.
- Serve that folder over HTTP; do not open `index.html` using `file://`.

The user approved Phase 0 and requested three browser journeys for Phase 1, overriding the PRD's initial ten-journey test count for this phase. The original `WebSpike.unity` remains available as the technical validation scene.

## Imported vehicle

The selected source is `microlet_1.fbx` (VEH-01). Five FBX files were inspected and previewed in Blender. The selected asset has 10,057 triangles, UVs, one texture atlas and four separable wheel components. The untextured `microlet 1.fbx` has the same geometry statistics but no material image reference on import.

Prepared FBX, original atlas and URP material: `Assets/_Mikrolet/Art/Vehicles/VEH01/`. Connected vehicle prefab: `Assets/_Mikrolet/Prefabs/Vehicles/Mikrolet_VEH01.prefab`. Editable packed Blender source: `SourceAssets/Vehicles/Prepared/VEH-01/Mikrolet_VEH01.blend`. Preparation can be repeated with Blender using `Tools/Prepare-Vehicle-VEH01.py`.

The model is normalized to 3.6 m long, ground-level placement and Unity +Z forward. The original chassis collider and driving rules remain in place. Four wheel pivots support steering and rolling; the rear bumper and roof are separate meshes. The stock front bumper is now separated. Two alternate wheel sets (sport/retro) and two front bumpers (classic/sport) are wired into the prefab. The recorded Phase 2 browser regression includes variant cycling and three passenger journeys.

The 4096 px source atlas is retained; Unity limits its imported size to 1024 px. Material uses URP Lit. The source glass appearance is baked into the opaque atlas; it is not a separate transparent-window material.

To test this build on a running local server, set `MIKROLET_TEST_PHASE=2` and run `node Tools/Phase1-Browser-Test.cjs`. Phase-specific artifacts are written without replacing the earlier Phase 1 evidence. The new test additionally requires VEH-01 and its expected triangle count in player telemetry.

## Garage, economy and save (Phase 3)
- Fares follow the PRD formula and are locked when a passenger boards. All prices and fares live in `Assets/_Mikrolet/Resources/MikroletEconomy.json`.
- Stop at a yellow garage marker (Player Home or Upgrade Workshop) and press **G**. Q/E switch tabs, W/S choose, Enter buys or fits, A/D or mouse drag rotates, Esc returns to the road. Previews are free.
- Progress saves in browser storage on drop-off, purchase and garage exit. A damaged save shows a recovery screen: **B** restores the backup, **N** starts a new game.

## Swappable parts

In the main map, parts are bought and fitted in the garage. In the Phase 2 scene only, **1** cycles wheels (stock, sport, retro) and **2** cycles the front bumper (stock, classic, sport). Parts are modeled in Blender by `Tools/Make-Parts-VEH01.py` (run after `Prepare-Vehicle-VEH01.py`); it also separates the stock front bumper from the body. Unity wiring is in `Assets/_Mikrolet/Editor/VehiclePartsSetup.cs`. Swapping only toggles visuals, so the collider and driving rules do not change.

## Driving and passenger prototype

W / Up accelerates. S / Down brakes and then reverses. A / D (or Left / Right) steers. Space is the handbrake. E interacts with a stop below 3 km/h, R recovers to the terminal, P / Esc pauses. Click the canvas to focus keyboard input.

The main map has 10 districts, 52 buildings, 13 passenger bays and 21 passenger trips. Waiting capsule passengers have locked fares and unique trip IDs. The terminal has nine passengers for the school to exercise the eight-seat capacity; School has one for Market; Market has one for Terminal. Additional districts each have a terminal-bound trip. Press E once for each boarding passenger. At a correct destination, one E drops off all matching onboard passengers. Target stops turn yellow while a matching passenger is onboard. See `Documentation/MAIN-MAP-UNITY.md` for integration and validation details.

The placeholder minivan uses a kinematic Rigidbody, swept box checks against obstacle blocks, fixed upright orientation, and bounded movement. These are prototype arcade controls, not production wheel physics. Recovery preserves passengers, balance and receipts. Every valid completed passenger trip credits its fare once; an independent ledger also rejects duplicate trip IDs. Passengers transition through Waiting → Boarding → Onboard → Exiting → Despawned.

In the Phase 1 and 2 scenes, balances are in memory and a reload starts again at Rp10,000. The main map saves progress (see Phase 3 above); passengers still reset on reload. HUD is English diagnostic text, not the final GPT Images workshop UI.

`node Tools/Phase1-Browser-Test.cjs` runs the three journeys with real browser keyboard events and read-only gameplay telemetry. It also checks moving pickup rejection, steering, full capacity, unique seats, wrong destination, pause, recovery, repeated interaction, resize and scene reload. `PhaseOneChecks.Run` validates transaction/state invariants before every Phase 1 Web build.

URP uses the template's lightweight Mobile pipeline, 2x MSAA, no depth/opaque camera textures and a 40 m shadow distance. Web build compression is disabled for the first local HTTP test; release transfer compression and production budgets remain future work.

## Approved direction

User-supplied vehicle sources are archived in `SourceAssets/Vehicles/UserDrop-2026-12-10/`. See `Documentation/VEHICLE-ASSET-INVENTORY.md` and `vehicle-source-manifest.json` for the phase plan, source mapping and verified checksums. VEH-01 has completed import validation; the other source candidates remain archived.

World references and the supplied base character are archived in `SourceAssets/World/UserDrop-2026-12-10/`. See `Documentation/WORLD-ASSET-INVENTORY.md` and `world-source-manifest.json` for the ten-complex/thirteen-stop masterplan mapping and Blender production plan. The first BLD-01/VEG-01 increment now contains 18 building modules and 12 vegetation variants modeled in Blender; see `Documentation/ENVIRONMENT-AGILE-BACKLOG.md`. Additional district architecture now models BLD-02 through BLD-06. The character FBX awaits validation. The latest 400 m Blender master map is v2: 47 former proxy buildings replaced with reference-based architecture plus two new buildings (52 total), using 43 new district modules from BLD-02 through BLD-06. Roads, thirteen bays and gameplay anchors retain their v1 layout. Open `SourceAssets/World/Prepared/MasterMap-v2/MIKROLET_MasterMap_400m.blend`; see `Documentation/MasterMap-v2/README.md` and `Documentation/District-Buildings/README.md`. This map is now the main Unity gameplay scene; see `Documentation/MAIN-MAP-UNITY.md`.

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
4. Ten-complex world following MAP-01, content, traffic and recovery systems.
5. Audio, final UI and first-session playtesting.
6. Browser optimization, regression checks and release.

Remaining Phase 4 work is specified in `Documentation/PROMPT-FASE-4.md`.

Passenger gameplay integration (4D) now connects the four prepared character
prefabs to all 21 trips, with walking transfers, seated cabin poses, pedestrian
collision and one-time fare settlement. See
[`Documentation/Passengers-Gameplay/README.md`](Documentation/Passengers-Gameplay/README.md)
for the setup, build and acceptance evidence. Other Phase 4 systems remain separate.

The driving HUD, minimap and city map (4A, **M** opens the map) are described in
[`Documentation/PHASE-4A-REPORT.md`](Documentation/PHASE-4A-REPORT.md).

MasterMap v3 completes all ten districts with 109 buildings/facilities, 1,083
plants across all twelve vegetation variants, three fuel-station grades and
street furnishings. Blender sources, Unity integration and validation are in
[`Documentation/MasterMap-v3/README.md`](Documentation/MasterMap-v3/README.md).
All twelve traffic prefabs are now parked in their districts; the eleven
previously unused building/fuel module types are also placed. See
[`Documentation/RemainingAssets/README.md`](Documentation/RemainingAssets/README.md).

Complete and review one phase before proceeding. Phase 0 does not demonstrate final visual quality, production performance or a completed game.

## Technical references

- [Unity custom build scripts](https://docs.unity.com/en-us/engine/6000.6/manual/building-and-publishing/build-customize-build-pipeline/build-script-build)
- [Unity Web deployment and compression](https://docs.unity.com/en-us/engine/6000.0/manual/platform-specific/webgl/building-distribution/deploying)
