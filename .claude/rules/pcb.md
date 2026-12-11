---
paths:
  - "hardware/**"
---

# Working on Manuela's boards

## Rules for every board (milled in the lab)
- Minimum clearance 0.4 mm
- Track width 0.5 mm
- Minimum connection 0.5 mm
- Copper-to-hole 0.25 mm
- Copper-to-edge 0.5 mm
- Through-hole pads: round 2.1 mm, hole 0.95 mm
- KiCad 9

## Board specifics
- Main board and line board: 2-sided, back GND plane joined with vias.
- Head board: single-sided FR1.

## How to review
- Mariam has the final say on placement and routing. Read the files, list each problem with the part reference and position, and ask her. Don't edit unless she asks in this conversation.
- If a `.lck` file sits next to a board file, KiCad has it open: read only.
- Commit KiCad files only after they are saved in KiCad.

## Milling files
- Files for a board version that was actually milled go in that board's `milling/` folder.
- Commit them together with the KiCad files they came from, and tag that commit (for example `main-board-milled-2`).
