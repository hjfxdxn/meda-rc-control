**English** · [简体中文](SERIAL_RECOVERY_ZH.md)

# Serial recovery update

Date: 2026-11-27. Local changes only; not deployed to Jetson.

## Firmware compatibility

The competition runner requires checksum-validated `car2` telemetry. The
neutral-only diagnostic sketch emits `NEUTRAL_ONLY` text and deliberately ignores
all incoming commands. The runner now reports `FIRMWARE_MISMATCH` when it receives
that text, including when the line arrives in multiple reads. This is not evidence
that the USB device is missing. The diagnostic firmware must not be used for driving.

## Handshake and recovery

A RESET handshake must receive a matching sequence and DISARMED telemetry within
five seconds. Otherwise the session latches `HANDSHAKE_TIMEOUT` and requests STOP.
Receiving no data and receiving an unsupported protocol are not successful handshakes.

An I/O exception latches FAULT and retains its cause. It clears the motion request
and attempts STOP, but a disconnected link cannot guarantee delivery. The worker
stays alive without repeatedly reopening the device. The UNO command watchdog is
still responsible for neutral output when valid host commands stop arriving.

After checking the connection, press R to explicitly retry the port. The worker
closes the old handle and invokes the supplied transport factory, using the same
configured path. Use `/dev/serial/by-id/...` to tolerate ttyACM renumbering. If the
device is still absent, the session remains FAULT and reports the reopen error;
another R can retry. No automatic reconnect or automatic motion resume is performed.

Successful fault recovery resets telemetry and sequence acknowledgement state and
stays DISARMED. Press A to begin fresh sound calibration. This differs from normal
initial startup, which still supports automatic calibration. If an unexpected
worker termination occurs outside the handled transport path, restart the program;
R retains the original cause instead of replacing it with a generic message.

Status-file write errors are reported separately as `status_error` and printed as
`Status file warning`. They do not terminate serial service. A saved JSON file is
not live telemetry when the process has exited; check its timestamp.

## Verification

All 45 Python tests passed locally, including new checks for fragmented diagnostic
reports, handshake timeout, failed status writes, explicit I/O recovery with no
automatic ARM, and failed reconnect followed by a successful retry. Existing runner
tests exercise camera failure cleanup and telemetry-loss stop behavior.

No Jetson connection, hardware test, or firmware upload was performed for this update.
The last intentionally flashed UNO sketch is the neutral-only 1515 us diagnostic.
The local 1515 us neutral / 1615 us cruise competition candidate still requires
physical neutral validation before deployment. These host fixes do not establish
that an ESC pulse produces physical stopping or explain USB enumeration failures.
