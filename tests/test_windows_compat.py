import isolation
import asyncio
import socket
import unittest


class WindowsCompatibility(unittest.TestCase):

    def test_asyncio_event_loop(self):
        async def probe():
            await asyncio.sleep(0)
            return "PASS"

        self.assertEqual(asyncio.run(probe()), "PASS")

    def test_socketpair_internal(self):
        left, right = socket.socketpair()
        try:
            right.settimeout(1)
            left.sendall(b"MOSI")
            self.assertEqual(right.recv(4), b"MOSI")
        finally:
            left.close()
            right.close()

    def test_external_connection_blocked(self):
        with socket.socket() as sock:
            with self.assertRaises(AssertionError):
                sock.connect(("192.0.2.1", 443))

    def test_direct_loopback_blocked(self):
        with socket.socket() as sock:
            with self.assertRaises(AssertionError):
                sock.connect(("127.0.0.1", 12345))


if __name__ == "__main__":
    unittest.main()
