import socket
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "Server"), str(ROOT / "Client")]

import protocol  # noqa: E402
from client import build_message  # noqa: E402
from server import ChatServer  # noqa: E402


class ChatTest(unittest.TestCase):
    def setUp(self):
        self.server = ChatServer(port=0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.sockets = []

    def tearDown(self):
        for sock in self.sockets:
            sock.close()
        self.server.close()

    def connect(self, name, user_id):
        sock = socket.create_connection(self.server.address, timeout=3)
        self.sockets.append(sock)
        sock.sendall(protocol.encode(
            {"type": "join", "name": name, "id": user_id}))
        return sock, protocol.receive(sock)

    def join(self, name, user_id):
        sock, reply = self.connect(name, user_id)
        self.assertEqual(reply["type"], "welcome")
        self.read_until(sock, "has joined")
        return sock

    def read_until(self, sock, expected):
        seen = []
        while not seen or expected not in seen[-1]:
            seen.append(protocol.receive(sock)["text"])
        return seen

    def say(self, sock, line):
        sock.sendall(protocol.encode(build_message(line)))

    def test_arabic_broadcast_uses_the_server_side_name(self):
        ali, sara = self.join("ali", "111111111"), self.join("سارة", "222222222")
        self.say(sara, "ali: مرحبا")
        self.assertEqual(self.read_until(ali, "مرحبا")[-1], "سارة: ali: مرحبا")

    def test_duplicate_name_and_bad_id_are_rejected(self):
        self.join("ali", "111111111")
        for name, user_id in [("ali", "222222222"), ("bob", "111111111"),
                              ("bob", "abc"), ("a b", "333333333")]:
            self.assertEqual(self.connect(name, user_id)[1]["type"], "error")

    def test_private_message_reaches_only_its_target(self):
        a, b, c = (self.join(n, i * 9) for n, i in
                   [("a", "1"), ("b", "2"), ("c", "3")])
        self.say(a, "to b: secret")
        self.say(a, "public")
        self.assertIn("a (private): secret", self.read_until(b, "secret"))
        self.assertNotIn("a (private): secret", self.read_until(c, "public"))

    def test_server_never_opens_a_path_sent_by_a_client(self):
        a = self.join("a", "111111111")
        a.sendall(protocol.encode(
            {"type": "command", "text": "transferfile /etc/passwd"}))
        self.assertEqual(self.read_until(a, "passwd")[-1],
                         "a: transferfile /etc/passwd")

    def test_file_content_is_read_by_the_sender_and_relayed(self):
        a, b = self.join("a", "111111111"), self.join("b", "222222222")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "note.txt")
            path.write_text("line one\nline two", encoding="utf-8")
            self.say(a, f"to b: transferfile {path}")
        self.assertEqual(self.read_until(b, "note.txt")[-1],
                         "a (private) shared note.txt:\nline one\nline two")

    def test_groups_are_private_and_names_unique(self):
        a, b, c = (self.join(n, i * 9) for n, i in
                   [("a", "1"), ("b", "2"), ("c", "3")])
        self.say(a, "mkgroup team b")
        self.read_until(b, "You joined team")
        self.say(c, "togroup team: let me in")
        self.read_until(c, "not a member")
        self.say(c, "mkgroup team")
        self.read_until(c, "already exists")

    def test_leaving_without_exit_is_announced_once(self):
        a, b = self.join("a", "111111111"), self.join("b", "222222222")
        b.close()
        self.read_until(a, "b has left the server")
        self.say(a, "ls")
        self.assertNotIn("b", self.read_until(a, "Name: a")[-1].split())

    def test_slow_handshake_does_not_block_others(self):
        idle = socket.create_connection(self.server.address, timeout=3)
        self.sockets.append(idle)
        self.join("a", "111111111")


if __name__ == "__main__":
    unittest.main()
