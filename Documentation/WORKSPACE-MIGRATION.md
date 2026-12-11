# Workspace migration review — 2026-12-11

The active Unity project is the repository in `gamedev/mikrolet`. Unity MCP reports Unity 6000.6.3f1, WebGL, and this project root. Preview remains on port 3300. The MCP and AI Assistant packages are preserved.

## Preserved work

- The legacy project has no commits absent from origin/master. All legacy tracked paths exist in the new repository.
- All 33 archived vehicle/World source files were checked against the stored SHA256 manifests: zero missing files and zero mismatches.
- Legacy package changes are already represented by the new package configuration. A local safety patch is retained under ignored `Logs/Migration/legacy-uncommitted.patch`.
- The user confirmed Claude had finished and authorized review and saving its vehicle part changes: stock/sport/retro wheels, stock/classic/sport front bumpers, Blender source, Unity wiring, scene/prefab and regression artifacts.

## Recovered utilities

- `Tools/Import-Vehicle-Source.ps1`: existing vehicle archive and checksum utility; project root now resolves from the script directory. Existing differing files are rejected.
- `Tools/Archive-World-Assets.ps1`: existing World archive and checksum utility, with project-relative destination and obsolete inspection-thumbnail generation removed.
- `Tools/Inspect-Vehicle-Models.py`: Blender source inspection and renders, with scratch output under ignored `Logs/VehicleInspection`.
- `setup_project.py` was an obsolete template bootstrap. The legacy browser smoke script is already represented by `Tools/Browser-Smoke.cjs`. Neither requires a second copy.

## Validation

- Recovered PowerShell scripts parse successfully. Recovered Blender inspection and part generator pass Python AST parsing. The changed browser regression script passes Node syntax checking.
- Unity MCP console query returned zero error entries during this review.
- Claude's saved Phase 2 artifacts report a successful Web build, zero errors, 633 warnings, and a passing browser regression including part swaps, three journeys and duplicate-payment rejection. These artifacts were reviewed during migration; they are not a claim of a fresh browser test by this migration task.
- Earlier phase reports remain historical snapshots.

## Legacy cleanup gate

The legacy `bant` folder contains an empty Unity template (2,623,451,938 bytes), outputs (3,844,100,069 bytes), and scratch work (183,902,849 bytes). Its sibling zip is 1,523,606,313 bytes. Combined potential reclamation: 8,175,061,169 bytes, approximately 8.18 GB (7.61 GiB).

Deletion is pending the user's final confirmation after this audit. The original user source asset folders and the new repository are excluded from cleanup.