# Enclosure: case revisions

One folder per case revision. Each case is generated from one board's
`model.json` (`HW/REVx/out/`), so a case fits exactly one board revision.

| Case | Fits board | Status | Where |
|---|---|---|---|
| rev A | rev C | JLC3DP 2026-12-03; fitted 2026-12-15, works (minor trimming) | `REVA/NOTES.md` |

In each case folder: `NOTES.md` (design record, measurements, build
commands), `PRINTING.md` (for the print service), placement map PNG,
`source/` (generator + scripts), `out/` (STL/3MF, previews, 1:1 PDF),
`fab/` (exactly what was ordered).
