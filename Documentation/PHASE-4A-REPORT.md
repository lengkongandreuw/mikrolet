# Phase 4A: driving HUD, minimap and city map

Branch `fase-4-penumpang`, 12 December 2026. Main map only; the Phase 0 to 2 scenes keep their diagnostic text.

## What the player gets

- Style B ("Angkot Window Decals") HUD: money, seats, fuel, condition, speed, controls bar, short messages and a prompt that appears only when it applies (E at a stop, G at a garage).
- Round minimap, 75 m radius. Up on the minimap is up on screen. Destinations of passengers on board stay on the rim as a direction pointer when they are out of range.
- City map on **M**. It shows the 10 districts, 13 stops, garage, workshop, fuel station, recovery point, and who is on board. The game stands still while it is open; **M** or **Esc** closes it.
- Stops with nobody waiting are faded on both maps.
- Garage and damaged-save screens use the same artwork. Their rules are unchanged.
- The web page now fills the browser window. Unity's default page had a fixed 1280 x 720 canvas that cut the HUD off in smaller windows.

Fuel is shown but nothing uses it up yet, and the fuel station is only a map icon. Both belong to 4B.

## How it fits together

| File | Purpose |
| --- | --- |
| `Tools/Export-Map-Data.cjs` | Writes `Resources/MikroletMap.json` from the master map layout. Rerun it when roads or districts change. |
| `Scripts/UI/HudController.cs` | HUD, minimap and city map. Reads game state, never changes it. |
| `Scripts/UI/MapData.cs`, `RoadMapGraphic.cs`, `DiscGraphic.cs` | Map data, position maths and drawing. |
| `Scripts/UI/HudSkin.cs`, `UiKit.cs` | Sprite set, colours and shared UI builders. |
| `Editor/PhaseFourHudSetup.cs` | Creates the skin, wires the HUD into MasterMap and selects the web page. Safe to rerun. |
| `Editor/PhaseFourHudChecks.cs` | 50 checks before every main build. |
| `Assets/WebGLTemplates/Mikrolet` | The full-window web page. |

`MasterMapBuild.BuildWeb()` runs the setup and the checks.

## Evidence

- `node Tools/Passengers-Browser-Test.cjs` uses real keys in headless Chrome. It passed all checks. Results: `Passengers-Gameplay/main-map-browser-test.json`.
- The new checks compare HUD values with game state, compare every marker with positions calculated separately in the test, confirm the van and game keys are inactive while the city map is open, and confirm the canvas fills the window without scrollbars.
- Screenshots at 1280 x 720 and 1024 x 768: `Phase4-HUD/`.

## Known limits

- Two stops near the school are close together, so their icons overlap on the city map.
- There is no touch layout. Keyboard and a window about 1024 px wide or larger are assumed.
