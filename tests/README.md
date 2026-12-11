# Tests

One folder per part. Each folder is a small Arduino sketch that tests only that part.

The folder name and the `.ino` name must match: `tests/test_rc522/test_rc522.ino`

Possible tests: `test_motors`, `test_rc522`, `test_line_sensor`, `test_speaker`, `test_camera_qr`, `test_gp2d12`

When a test works, commit it and keep it here. It is useful later for checking the hardware.
Then copy only the working piece into `firmware/`, in a separate commit.
