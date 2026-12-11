# Manuela — decisions log

Newest at the bottom. One line per decision: what was decided (and why, if known).
Claude adds a line when Mariam decides something. Mariam reviews it in the commit.

## November 2026
- Manuela is a new robot, separate from the self-balancing robot and the maze game. AI is at its core.
- Drives on 2 wheels + 1 self-adhesive caster. Spins left/right in place; never drives backward.
- Head board with ESP32-S3 and camera, wired to the ESP32-C6-LCD-1.47 main board that controls driving.
- Follows black tape on the floor. NFC tags under the tape near machines: she says where she is and gives that machine's safety rules.
- Every bootcamp participant gets a unique QR code that the camera reads.
- Motors: 12GA-N20, 3 V, 660 RPM.
- Power: 2S Li-ion (2 × 4.2 V) with BMS. LM2940 5 V regulators instead of a buck module (the lab has none). No fuse.
- Head board gets a 2-pin header and its own voltage regulator, fed from the same battery.
- Motor drivers built from MOSFETs, because the lab has no DRV8833 or TB67H451.
- VC-02 module not used. Only its speaker is used, on a MAX98357A, so speech can be AI-generated instead of fixed.
- GP2D12 as the front sensor. No touch system.
- PCB milling rules: clearance 0.4, track 0.5, minimum connection 0.5, copper-to-hole 0.25, copper-to-edge 0.5 mm. Through-hole pads round 2.1 mm with 0.95 mm hole.
- Main body board size 96 × 78 mm is fine. RC522 connector turned 180°.

## December 2026
- TCS3472 colour sensor and KY-038 sound sensor dropped from all boards.
- Main board: power switch (SW1) removed from the schematic.
- Main board: Mariam places and routes it herself, using the pin-connection docs.
- Main board: RC522 connects by header + wires instead of sitting on the board. Wires preferred over 0 Ω resistors for GND.
- Main board: switched to 2-sided, with all GND pieces joined to a back-side GND plane through vias.
- Line board (2nd PCB): BFD-1000 5-channel sensor. Routed by Claude, then edited by Mariam and made 2-sided with a back-side GND plane and vias.
- Head board (3rd and last PCB): single-sided FR1. Original Fab-library XIAO ESP32-S3 symbol/footprint, mounted on the copper side. No camera window, because the camera faces away from the board.
