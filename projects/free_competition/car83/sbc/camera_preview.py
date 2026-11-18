"""Capture a camera frame and display a dark-line estimate on a separate image."""

import argparse
from pathlib import Path

import cv2
from time import monotonic
from race_state import RaceState
from track_vision import analyze, analyze_request
from vision_serial import UsbSerial, encode


def save(output, frame, marked):
    output.mkdir(parents=True, exist_ok=True)
    for name, image in (("camera.jpg", frame), ("line-preview.jpg", marked)):
        if not cv2.imwrite(str(output / name), image):
            raise SystemExit(f"Could not save {name}")
    print(f"Saved images in {output.resolve()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--live", action="store_true", help="Open a live preview window")
    parser.add_argument("--serial-port", help="Send vision requests to a UNO over USB")
    parser.add_argument("--speed-mm-s", type=int, default=0, help="Requested speed for a valid path")
    args = parser.parse_args()
    if not 0 <= args.speed_mm_s <= 1000:
        parser.error("--speed-mm-s must be between 0 and 1000")
    if args.serial_port and not args.live:
        parser.error("--serial-port requires --live")
    link = None
    if args.serial_port:

        link = UsbSerial(args.serial_port)
    sequence = 0
    next_send = 0
    race = RaceState()
    requested_speed = 0
    key_speed = args.speed_mm_s or 1000
    title = "Car 83 camera | F: race start | Space: stop | S: save | Q: quit"
    camera = cv2.VideoCapture(args.camera, cv2.CAP_V4L2)
    try:
        for _ in range(8):
            ok, frame = camera.read()
            if not ok:
                raise SystemExit("Camera did not return a frame")
        if not args.live:
            marked, status = analyze(frame)
            print(status)
            save(args.output, frame, marked)
            return
        cv2.namedWindow(title, cv2.WINDOW_NORMAL)
        while ok:
            marked, _, request = analyze_request(frame, requested_speed, race)
            arrow, route, steer, speed = request
            valid = route == "follow" or (route in ("left", "right") and route == arrow)
            if not valid:
                if race.halt or route == "undecided":
                    requested_speed = 0
                request = (arrow, route, 0, 0)
            now = monotonic()
            if link and now >= next_send:
                link.write(encode(sequence, request))
                sequence = (sequence + 1) % 65536
                next_send = now + 0.1
                # Drain the UNO's periodic telemetry and acknowledgement stream.
                replies = link.read_available()
                if replies:
                    print(replies.decode("ascii", errors="replace"), end="")
            if link:
                cv2.putText(marked, f"TX request: {request[2]} deg, {request[3]} mm/s",
                            (6, 50), cv2.FONT_HERSHEY_SIMPLEX, .55, (0, 130, 255), 2)
            cv2.imshow(title, marked)
            key = cv2.waitKey(15) & 0xff
            if key in (27, ord("q"), ord("Q")) or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                return
            if key == 32:
                requested_speed = 0
            if link and key in (ord("f"), ord("F"), 32):
                if key == 32 or not valid or race.halt:
                    requested_speed = 0
                else:
                    requested_speed = key_speed
                next_send = 0
            if key in (ord("s"), ord("S")):
                save(args.output, frame, marked)
            ok, frame = camera.read()
        raise SystemExit("Camera stopped returning frames")
    finally:
        camera.release()
        if link:
            try:
                link.write(encode(sequence, ("unknown", "lost", 0, 0)))
            finally:
                link.close()
        if args.live:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
