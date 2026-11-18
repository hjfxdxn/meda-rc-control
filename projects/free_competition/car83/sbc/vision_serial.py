"""USB frame for the Car 83 perception preview."""


def encode(sequence, request):
    arrow, route, steer, speed = request
    payload = f"v1,{sequence},{arrow},{route},{steer},{speed}".encode("ascii")
    checksum = sum(payload) % 256
    return payload + f",{checksum:02x}\n".encode("ascii")

class UsbSerial:
    """Linux USB serial port at 115200 baud, with bounded writes."""

    def __init__(self, path):
        import os
        import termios
        import tty
        self.fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            tty.setraw(self.fd)
            settings = termios.tcgetattr(self.fd)
            settings[4] = settings[5] = termios.B115200
            termios.tcsetattr(self.fd, termios.TCSANOW, settings)
        except Exception:
            self.close()
            raise

    def write(self, frame):
        import os
        import select
        if not select.select([], [self.fd], [], .2)[1] or os.write(self.fd, frame) != len(frame):
            raise OSError("Incomplete vision frame write")

    def read_available(self):
        import os
        try:
            return os.read(self.fd, 4096)
        except BlockingIOError:
            return b""

    def close(self):
        import os
        os.close(self.fd)
