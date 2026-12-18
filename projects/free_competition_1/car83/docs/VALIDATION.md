**English** · [简体中文](VALIDATION_ZH.md)

# Repository packaging verification — 2026-11-18

- Compiled car 81, 82 and 83 dedicated 150 m sketches for UNO R4 WiFi using installed Renesas UNO core 1.5.3. Flash usage: 103256, 103272 and 103256 bytes respectively.
- Compiled the default car 83 vision firmware: 58072 bytes flash, 6992 bytes global RAM.
- Passed existing native controller and remote-command tests. Updated the stale car 82 custom-speed expectation from 1430 to the existing configured 1200 us.
- Passed vision replay of eight three-fork direction combinations, direction consumption, unsigned fork handling, line recovery, timeout and finish latch, plus intermittent sign-only observations.
- Checked local navigation links and copied source content before whitespace cleanup.

These checks cover compilation and software behavior. New-rule features and physical course acceptance remain pending. This publication does not flash the UNO or change the running Jetson installation.
