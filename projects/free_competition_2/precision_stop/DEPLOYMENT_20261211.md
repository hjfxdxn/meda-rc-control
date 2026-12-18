**English** · [简体中文](DEPLOYMENT_20261211_ZH.md)

> For the current Car 83 build, use the [unified firmware and launch guide](../../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Sound-start integration deployment, 2026-12-11

- Target: the existing Jetson precision-stop directory.
- Program: `precision_run.py` and its local dependencies; 12 deployed source/header/document files matched their local SHA-256 hashes.
- Firmware: `firmware/car83_precision/car83_precision.ino`, protocol `ps1/pstop1`.
- Compiled binary SHA-256: `7d3026b86f857afe14f5b5dd4ddfdcb0aed7ad5a6e488c89a2a363269018063f`.
- Motor power was confirmed disconnected before upload.
- BOSSA completed writing the binary; runtime telemetry then identified the expected protocol.
- Two serial open/close cycles returned 60 and 61 valid reports, all DISARMED,
  D5=1822 us and D6=1515 us. The microphone reported RMS around 6 during the last samples.
- Only RESET and IDLE commands were sent. No ARM or RUN command was sent.
- The host integration tests passed on Jetson and the program's `--help` loaded successfully.
- No physical PWM measurement, steering-centre confirmation, sound-start validation,
  powered drive or stopping-distance validation was performed.
- No saved `steering_trim.json` was present. The default drive entry refuses unconfirmed trim; the later explicit `--auto-trim` option permits supervised temporary compensation starting from the reported firmware centre.

Private detailed verification records are stored in `output/precision-deploy-20261211/`
under the MEDA workspace. Existing remote source files were backed up before replacement.
The newly flashed UNO no longer runs the earlier cap1/cap2 capture protocol; use a
matching host program. The full vision/control loop has not been started by this deployment.

## Later updates on the same day

Temporary auto-trim and bounded asynchronous photo capture were uploaded after the sound-start integration. The photo update matched four local file hashes and passed 13 related tests on Jetson. Full local competition-2 discovery later passed 28 tests. Neither update reflashed UNO or started motion.

The final local firmware recompile was blocked by a missing `bits/c++config.h` in the Windows Arduino toolchain (after an initial sandbox DLL-loading error). No new binary was claimed from this check; the earlier successful flash and telemetry checks above remain the deployment evidence.
