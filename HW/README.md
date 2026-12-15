# Hardware: board revisions

One folder per board revision. The case that fits each board is in
`ENCLOSURE/` (same table there).

| Board | Status | Case | Where |
|---|---|---|---|
| rev B | built 2026-11-19; works (activity-LED bodge on the back) | none | `REVB/README.md` |
| rev C | built 2026-11-26; current, in PROD | case rev A (fitted, works) | `REVC/NOTES.md` |

In each board folder: `NOTES.md`/`README.md` (record + build commands),
schematic SVG, renders and photo, `source/` (Python generators), `out/`
(build output, incl. `model.json` that the case generator reads),
`fab/` (exactly what was ordered).
