"""TCP transport for the virtual UNO; sends the same v2 frames as USB."""
import socket
import select


class SimulatorLink:
    def __init__(self, address):
        host, port = address.rsplit(':', 1)
        self.socket = socket.create_connection((host, int(port)), timeout=3)
        self.socket.settimeout(.2)

    def write(self, frame):
        self.socket.sendall(frame)

    def read_available(self):
        if not select.select([self.socket], [], [], 0)[0]:
            return b''
        data = self.socket.recv(4096)
        if not data:
            raise ConnectionError('Virtual UNO disconnected')
        return data

    def close(self):
        self.socket.close()
