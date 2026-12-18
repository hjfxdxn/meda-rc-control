**English** · [简体中文](CAR83_BENCH_MANUAL_ZH.md)

> For the current Car 83 build, use the [unified firmware and launch guide](../../../car83_unified/README.md). Earlier settings apply only to their respective builds.

# Car 83 | Steering, creep and stop bench test

Use this procedure with the wheels clear of the bench. The acceptance condition is physical: the front wheels turn in the indicated direction, the drive wheels turn slowly only during an authorized branch test, and they come to rest when the indication disappears. Record wheel behavior separately from the on-screen route. ESC neutral can allow coasting.

## 1. Identify the hardware and establish neutral

With the drive battery disconnected, check the ESC model, throttle signal connector and pinout. On this project the ESC signal goes to D6, the steering signal to D5, and both use UNO ground as their signal reference. Use the vehicle's approved servo supply and wiring. Keep the drive power disconnect within reach. Close other serial monitors before changing tools.

If the ESC repeats an alarm, switch off drive power. Verify neutral and signal period from the original working receiver or the ESC manual. Resolve the alarm before attempting creep. Preserve the previous sketch and settings so it can be restored after testing.

## 2. Measure small steering deflections and creep

Open the standalone sketch `examples/pwm_bench_test/pwm_bench_test.ino` in Arduino IDE. Select Arduino UNO R4 WiFi and the identified USB port. Car 83 has a measured steering center of 1822 us. ESC neutral (1530 us) and frequency (100 Hz) remain course defaults. With these settings, t50 produced reverse rotation at 1480 us. Forward creep is unmeasured. Set them to the verified values for this car before uploading. Give only the servo its approved supply for the initial steering test. Open Serial Monitor at 115200 baud with Newline selected.

| Send | Check and record |
|---|---|
| `n` | Both channels request neutral. Verify wheel center. |
| `s-20`, then `n`, then `s20` | Observe each small deflection. Record the printed **absolute** pulses for physical left and right. If needed, adjust in small steps within verified mechanical travel. |
| `n` | Center steering. With wheels raised, enable drive power at verified neutral. The ESC must arm normally and the drive wheels must remain still. |
| `t1`, then `n` | Only when smaller pulses are verified as forward: test 1 us below neutral. For a verified larger-pulse forward direction, use `t-1`. Increase the absolute offset in small steps within the verified range until the wheels just rotate steadily. Send `n` between trials. Record the printed absolute ESC pulse and observed rotation direction. |

Manual motion commands return to neutral after two seconds without another control command. Cut drive power if the direction or speed is unexpected, or the wheels keep turning under power at neutral. Disconnect drive power before uploading again.

## 3. Install image-driven bench firmware

Open `firmware/meda_car/meda_car.ino`. In the adjacent `VisionBenchConfig.h`, enter your measured ESC period, ESC neutral, ESC creep pulse, servo center, small left and small right pulses in microseconds. Set `CAR83_VISION_BENCH` to 1. Verify and upload to the identified UNO with drive power off. The default is 0. Missing calibration values intentionally fail the bench build. This mode runs a dedicated bench loop and has no obstacle detector or competition start logic.

Connect the UNO to the Jetson via USB. In the Jetson remote desktop terminal run:

```bash
cd ~/car83-vision
ls -l /dev/serial/by-id/
python3 camera_preview.py --live --camera 0 --output snapshots --serial-port /dev/ttyACM0
```

Substitute the actual UNO port. Open `sbc/trainning/index.html` on the Windows screen and point the camera at it. Press Space to pause the slideshow and use the arrow keys to select a single target. An `ok,<sequence>` reply confirms receipt only.

## 4. Test one outcome at a time

1. **Steering only.** The command above requests zero speed. Show the left-arrow fork, then the right-arrow fork. Verify the displayed route and that the front wheels turn to the corresponding side. The drive wheels should remain still. Deflection scales with the requested angle. A zero or conflicting angle returns both channels to neutral.
2. **Creep.** Press Q to close the preview. Start on an empty target with the wheels raised. Run the same command with `--speed-mm-s 50` appended. Enable the ESC at neutral, then display a signed fork. A valid matching branch with a positive speed request selects the single measured creep pulse. The value 50 is a request; actual speed requires measurement. Pause on each sign long enough to observe the wheels.
3. **Remove the indication.** Switch from a moving signed fork to an empty-sign fork, an unsigned straight/curve, and a blank white screen in separate trials. The bench receiver must command centered steering and ESC neutral for each. An unsigned line can still display `Route: follow` on the Jetson. The bench receiver permits motion only for an explicit left/right branch. Check that the wheels physically come to rest and record the delay. A false arrow or a wheel that keeps driving fails this trial.
4. **Check loss of updates.** With the UNO independently powered as intended, interrupt the Jetson sender while creep is active. A clean Q exit sends a stop frame. To test the watchdog specifically, pause the sender with Ctrl+Z in its launching terminal. After 350 ms without a valid frame the UNO must request neutral. Remove drive power before resuming the sender (`fg`), since new valid frames can re-enable motion. Verify the wheels actually stop.

Record the measured pulses, sign shown, displayed route, observed steering direction, wheel rotation and time to rest. End by cutting drive power. Restore the intended firmware before floor testing.

Wheel direction keys: start with zero requested speed, focus the preview and show a valid signed fork. F requests forward (1580 us), B reverse (1480 us), and Space neutral (1545 us). Manual drive clears when the sign or matching route is lost. Opposite directions have at least one second at neutral. Wait for wheel standstill before reversing. D6 telemetry reports the commanded pulse, not measured speed.
