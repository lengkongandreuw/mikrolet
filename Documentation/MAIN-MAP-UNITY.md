# Main map Unity integration

`Assets/_Mikrolet/Scenes/MasterMap.unity` is the main scene, enabled build index 0
and the editor's Play start scene. `CityVehicle`, `CityPrototype` and `WebSpike`
remain available for earlier phase checks.

## Content and gameplay

The prepared Blender MasterMap v2 is imported at 400 × 400 metres with 10
districts, 52 buildings, 123 vegetation placements and 13 passenger bays.
VEH-01 replaces the static spawn display. Its wheel/bumper variants, eight-seat
passenger session and one-time economy ledger remain connected. There are 21
seeded trips, including the original terminal–school–market test sequence.

Driving uses 551 obstacle boxes, four mesh ground surfaces and three garage
floor boxes. Open garage entries retain separate jamb/wall colliders. The
land polygon prevents driving over the coastline. Recovery returns to the
terminal road at Unity (58, 0.06, 10), preserving session economy.

Vehicle prefab overrides are explicitly recorded and the saved scene is reopened
before validation; the old ±37 m prototype limit must not return after reload.
The authoring FBX maps Blender (x,y,z) to Unity (-x,z,-y), verified with three
anchors. Render geometry is combined by material and 40 m cell: 4,863 source
renderers become 691 render chunks, with 1,593,599 placed triangles. Generated
mesh assets use binary serialization and Git LFS. This is an initial integration;
LOD, broader device profiling and download optimization remain future work.

## Reproduce

1. Export metadata with Blender 4.2 using `Tools/Export-Unity-World.py`.
2. In Unity 6000.6.3f1 choose `MIKROLET > Main Map > Import and Set as Main Scene`.
3. Choose `MIKROLET > Main Map > Build Main Web`. With Unity closed, the equivalent
   default command is `Tools/Build-Web.ps1` (`-Phase Main`).
4. Run `Tools/Start-Preview.ps1` and open http://127.0.0.1:3300.
   `Serve-Web.cjs` prefers the sibling `MIKROLET-Web-Main` output when present.
5. Run `node Tools/Main-Map-Browser-Test.cjs` for keyboard-driven browser checks.

## Evidence

- `main-map-unity-validation.json`: saved scene configuration, map size, anchors,
  bay/spawn clearance, garage opening/walls, surface raycasts and coast boundary.
- `main-map-build-result.json`: native Unity WebGL build result, size and warnings.
- `main-map-browser-test.json`: browser driving, passenger and economy checks.
- `main-map-browser.png`: actual browser capture after the journey test.

Build warnings are recorded rather than hidden; the current output is an
uncompressed local development build. Passenger capsules and English diagnostic
HUD remain placeholders. Final workshop UI artwork and fictional branding
still follow the approved GPT Images direction. Garage purchases, persistent
saves, traffic, interiors and final optimization are separate increments.
