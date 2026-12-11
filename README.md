# Manuela — the talking grandmother robot

A ~30 cm robot built at Fab Lab Armenia. She follows a line through the lab, stops at machines (NFC tags), recognises participants (QR codes) and talks with people.

## Folders

| Folder | What goes here |
|---|---|
| `hardware/main-board/` | KiCad project: main body board (ESP32-C6-LCD-1.47, MOSFET motor drivers, RC522 header) |
| `hardware/line-board/` | KiCad project: line board (ATtiny3216 + BFD-1000) |
| `hardware/head-board/` | KiCad project: head board (XIAO ESP32-S3 + camera) |
| `hardware/lib/` | Custom KiCad symbols and footprints |
| `firmware/main_esp32c6/` | Main board program |
| `firmware/head_esp32s3/` | Head board program |
| `firmware/line_attiny3216/` | Line board program |
| `tests/` | Small sketches that test one part each |
| `docs/` | Decisions log, workflow, photos |

There are no version folders. Versions are git commits and tags: see `docs/workflow.md`.
