"""One wheels-up ESC test using the Car 83 receiver and its referee interlock."""
import argparse
import time
from vision_serial import UsbSerial, encode

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--port", default="/dev/ttyACM0")
args = parser.parse_args()
if input("Raise drive wheels, release referee stop, then type TEST: ") != "TEST":
    raise SystemExit("Cancelled")
link = UsbSerial(args.port)
sequence = 0
try:
    # Allow a previous sender's sequence window to expire.
    time.sleep(.5)
    for route, frames in (("lost", 5), ("test", 10)):
        for _ in range(frames):
            link.write(encode(sequence, ("unknown", route, 0, 0)))
            sequence += 1
            time.sleep(.1)
            print(link.read_available().decode("ascii", errors="replace"), end="", flush=True)
finally:
    try:
        link.write(encode(sequence, ("unknown", "lost", 0, 0)))
    finally:
        link.close()
print("Neutral requested. Verify the wheels stop.")
