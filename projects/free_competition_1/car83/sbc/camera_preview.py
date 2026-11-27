"""Capture a camera frame and display a dark-line estimate on a separate image."""

import argparse
from pathlib import Path

import cv2
from time import monotonic
from race_state import RaceState
from track_vision import analyze_request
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
    parser.add_argument("--prediction-px", type=int, default=80,
                        help="Maximum display-only path extension in pixels (0 disables)")
    parser.add_argument("--serial-port", help="Send vision requests to a UNO over USB")
    parser.add_argument("--speed-mm-s", type=int, default=0, help="Requested speed for a valid path")
    parser.add_argument("--yolo-model", type=Path, help="Local course-trained YOLO .pt or TensorRT .engine")
    parser.add_argument("--yolo-conf", type=float, default=0.5)
    parser.add_argument("--yolo-imgsz", type=int, default=640)
    parser.add_argument("--yolo-device", default=None, help="For example 0 or cpu")
    args = parser.parse_args()
    if not 0 <= args.prediction_px <= 160:
        parser.error("--prediction-px must be between 0 and 160")
    if not 0 <= args.speed_mm_s <= 1000:
        parser.error("--speed-mm-s must be between 0 and 1000")
    if args.serial_port and not args.live:
        parser.error("--serial-port requires --live")
    detector = None
    if args.yolo_model:
        from yolo_signs import YoloSigns
        try:
            detector = YoloSigns(args.yolo_model, args.yolo_conf, args.yolo_imgsz, args.yolo_device)
        except (ImportError, ValueError) as exc:
            parser.error(str(exc))
    link = None
    if args.serial_port:

        link = UsbSerial(args.serial_port)
    sequence = 0
    next_send = 0
    race = RaceState(preview=link is None)
    requested_speed = 0
    key_speed = args.speed_mm_s or 1000
    title = "Car 83 camera | R: reset | F: start | Space: stop | S: save | Q: quit"
    camera = cv2.VideoCapture(args.camera, cv2.CAP_V4L2)
    try:
        for _ in range(8):
            ok, frame = camera.read()
            if not ok:
                raise SystemExit("Camera did not return a frame")
        if not args.live:
            detections = detector.detect(frame) if detector else None
            marked, status, _ = analyze_request(frame, sign_detections=detections,
                                               prediction_pixels=args.prediction_px)
            if detections is not None:
                from yolo_signs import draw_detections
                draw_detections(marked, detections)
            print(status)
            save(args.output, frame, marked)
            return
        cv2.namedWindow(title, cv2.WINDOW_NORMAL)
        while ok:
            started = monotonic()
            detections = detector.detect(frame) if detector else None
            marked, _, request = analyze_request(frame, requested_speed, race, detections,
                                                  prediction_pixels=args.prediction_px)
            if detections is not None:
                from yolo_signs import draw_detections
                draw_detections(marked, detections)
                cv2.putText(marked, "YOLO signs: arrow control; other signs display only",
                            (6, 102), cv2.FONT_HERSHEY_SIMPLEX, .45, (0, 130, 255), 1)
            # Never transmit a motion request calculated from a slow inference.
            if monotonic() - started > 0.25:
                request = ("unknown", "lost", 0, 0)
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
            if key in (ord('r'), ord('R')):
                requested_speed = 0
                if link:
                    link.write(encode(sequence, ('unknown', 'lost', 0, 0)))
                    sequence = (sequence + 1) % 65536
                race = RaceState(preview=link is None)
                next_send = 0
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
