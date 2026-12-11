---
paths:
  - "firmware/**"
  - "tests/**"
---

# Working on Manuela's code

- Arduino sketches: the folder name and the `.ino` name must match, for example `firmware/main_esp32c6/main_esp32c6.ino`.
- `firmware/` holds the real program for each board. `tests/` holds one small sketch per part (motors, RC522, line sensor, speaker...).
- Never put test code into `firmware/`, and never copy the whole firmware into `tests/`.
- When a test proves a part works, move only the working piece into `firmware/`, in its own commit.
- Take pin numbers from the KiCad schematics in `hardware/`. If a pin isn't clear, ask Mariam.
- Driving: spinning left/right in place is fine; never drive backward.
- WiFi passwords and API keys go in `secrets.h` next to the `.ino` (git ignores it). Commit a `secrets.example.h` with empty values instead.
