# Manuela robot — instructions for Claude

This file is the project memory. It lives in git, so Mariam reviews and commits every change.
When Mariam decides something new, add one dated line to `docs/decisions.md`, and update this file if a fact below changes.
Don't keep project facts anywhere else (auto memory is off for this project).

## What Manuela is
- A ~30 cm grandmother-shaped robot, based on the Manuela character from Mariam's Fab Academy work, built at Fab Lab Armenia.
- Goal: show her to Neil Gershenfeld during the Fab Academy instructors' visit to Armenia, 11–15 January 2027.
- She follows black tape on the lab floor. NFC tags under the tape next to each machine tell her where she is, and she gives that machine's safety rules.
- Each bootcamp participant has a unique QR code. The camera reads it so she knows who they are.
- Face detection turns her head toward people. Her speech is AI-generated, not fixed phrases.
- Drives on 2 wheels + 1 self-adhesive caster. She spins left/right in place and never drives backward.
- Separate project: not part of the self-balancing robot or the maze game.

## Hardware — 3 boards
- **Main body board** (`hardware/main-board/`): ESP32-C6-LCD-1.47 controls driving. Motor drivers built from discrete MOSFETs (NDS355AN + P-channel). RC522 NFC reader connects by header + wires. 96 × 78 mm, 2-sided, back GND plane joined with vias. No power switch on the board.
- **Line board** (`hardware/line-board/`): ATtiny3216 reads the 5-channel BFD-1000 line sensor. 2-sided, back GND plane joined with vias.
- **Head board** (`hardware/head-board/`): XIAO ESP32-S3 with camera (original Fab-library symbol/footprint, mounted on the copper side, no camera window). Single-sided FR1. Own voltage regulator, fed from the battery through a 2-pin header.
- Power: 2S Li-ion (2 × 4.2 V) with BMS. LM2940 5 V regulators (SOT-223). No fuse.
- Motors: 12GA-N20, 3 V, 660 RPM.
- Audio: MAX98357A amplifier + the speaker from the VC-02 kit (the VC-02 module itself is not used).
- Front distance sensor: GP2D12.
- Not used: TCS3472 colour sensor, KY-038 sound sensor, any touch system.
- PCB design and milling rules: `.claude/rules/pcb.md` (loads automatically when you work in `hardware/`).

## Firmware
- Arduino sketches. Each board has one sketch folder in `firmware/`; the folder name and the `.ino` name must match.
- Code rules: `.claude/rules/firmware.md` (loads automatically in `firmware/` and `tests/`).

## How to work with Mariam
- Ask about any missing fact. Don't guess, and don't leave placeholder text.
- KiCad files: Mariam has the final say. When reviewing, read the files, list the problems and ask her. Change them only when she asks in that conversation.
- Keep tests apart: a test for one part goes in `tests/`, the real program goes in `firmware/`.
- Never create copies like `v2`, `v3`, `last`, `final`, `new`. Versions are git commits and tags.
- One task = one branch. Run `git status` first; don't do experiments on `main`.
- Commit in small steps using the message format in `docs/workflow.md`. Ask before `git push`.
- Read `docs/decisions.md` before changing the hardware or firmware design.
- Never write WiFi passwords or API keys into code files; they go in `secrets.h`, which git ignores.

@docs/knowledge.md
