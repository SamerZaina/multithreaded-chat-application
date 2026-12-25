"""Multi-threaded TCP chat server."""
import argparse
import logging
import queue
import socket
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import protocol  # noqa: E402

log = logging.getLogger("chat.server")

HANDSHAKE_TIMEOUT = 15  # seconds a new connection has to send name and ID
OUTBOX_SIZE = 200       # a client this far behind is disconnected

HELP = """\
ls                          - List all online users
[message]                   - Broadcast a message to everyone
to [user]: [message]        - Send a private message
mkgroup [name] [users...]   - Create a new group
togroup [group]: [message]  - Send a message to a group
shgroup                     - Show the groups you belong to
lsgroup [group]             - List the members of a group
transferfile [path]         - Share a text file with everyone
                              (also works after "to user:" and "togroup name:")
help                        - Show this help menu
exit                        - Leave the server"""


def valid_name(name) -> bool:
    """Names of users and groups: 1-20 visible characters, no space or ':'."""
    return (isinstance(name, str) and 0 < len(name) <= 20 and name.isprintable()
            and ":" not in name and not any(c.isspace() for c in name))


def valid_id(user_id) -> bool:
    return (isinstance(user_id, str) and len(user_id) == 9
            and user_id.isascii() and user_id.isdigit())


class Client:
    """One connected user. A writer thread drains the outbox, so a slow
    receiver never blocks the thread that is sending to it."""

    def __init__(self, sock: socket.socket, name: str, user_id: str):
        self.sock, self.name, self.user_id = sock, name, user_id
        self.outbox: queue.Queue = queue.Queue(maxsize=OUTBOX_SIZE)
        threading.Thread(target=self._write, daemon=True).start()

    def send(self, message: dict) -> None:
        try:
            self.outbox.put_nowait(protocol.encode(message))
        except queue.Full:
            self.close()

    def notice(self, text: str) -> None:
        self.send({"type": "text", "text": text})

    def _write(self) -> None:
        while (frame := self.outbox.get()) is not None:
            try:
                self.sock.sendall(frame)
            except OSError:
                break

    def close(self) -> None:
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.outbox.put_nowait(None)
        except queue.Full:
            pass


class ChatServer:
    def __init__(self, host: str = "127.0.0.1", port: int = 11111):
        self._listener = socket.create_server((host, port))
        self.address = self._listener.getsockname()
        self._lock = threading.RLock()  # guards the two dictionaries below
        self._clients: dict = {}        # name -> Client
        self._groups: dict = {}         # group name -> set of user names

    def serve_forever(self) -> None:
        while True:
            try:
                sock, address = self._listener.accept()
            except OSError:
                return  # the listener was closed
            threading.Thread(target=self._serve, args=(sock, address),
                             daemon=True).start()

    def close(self) -> None:
        try:
            self._listener.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self._listener.close()
        with self._lock:
            for client in list(self._clients.values()):
                client.close()

    # -- connection life cycle ------------------------------------------
    def _serve(self, sock: socket.socket, address) -> None:
        client = None
        try:
            client = self._join(sock)
            if client is None:
                return
            log.info("%s connected from %s", client.name, address)
            while self._handle(client, protocol.receive(sock)):
                pass
        except (OSError, protocol.ProtocolError) as error:
            log.info("connection %s ended: %s", address, error)
        finally:
            if client:
                self._leave(client)
                client.close()
            sock.close()

    def _join(self, sock: socket.socket):
        sock.settimeout(HANDSHAKE_TIMEOUT)
        hello = protocol.receive(sock)
        name, user_id = hello.get("name"), hello.get("id")
        with self._lock:
            if hello.get("type") != "join" or not valid_name(name):
                problem = "Name must be 1-20 characters without spaces or ':'."
            elif name in self._clients:
                problem = "This name is already in use."
            elif not valid_id(user_id):
                problem = "ID must be exactly 9 digits."
            elif any(c.user_id == user_id for c in self._clients.values()):
                problem = "This ID is already in use."
            else:
                sock.settimeout(None)
                client = Client(sock, name, user_id)
                client.send({"type": "welcome", "text": "Connected to server!"})
                client.notice(HELP)
                self._clients[name] = client
                self._broadcast(f"{name} has joined the server")
                return client
        sock.sendall(protocol.encode({"type": "error", "text": problem}))
        return None

    def _leave(self, client: Client) -> None:
        with self._lock:
            if self._clients.get(client.name) is not client:
                return
            del self._clients[client.name]
            for group, members in list(self._groups.items()):
                members.discard(client.name)
                if not members:
                    del self._groups[group]
            self._broadcast(f"{client.name} has left the server")
        log.info("%s left", client.name)

    # -- commands -------------------------------------------------------
    def _handle(self, client: Client, message: dict) -> bool:
        """Process one message. Return False when the client wants to leave."""
        kind, text = message.get("type"), message.get("text")
        if kind == "file":
            self._share_file(client, message)
        elif kind == "command" and isinstance(text, str) and text.strip():
            return self._run(client, text.strip())
        return True

    def _run(self, client: Client, text: str) -> bool:
        command, _, rest = text.partition(" ")
        if text == "exit":
            return False
        with self._lock:
            if text == "help":
                client.notice(HELP)
            elif text == "ls":
                client.notice(self._describe(self._clients))
            elif text == "shgroup":
                mine = [g for g, m in self._groups.items() if client.name in m]
                client.notice("Your groups:\n" + "\n".join(mine) if mine
                              else "You don't belong to any group :(")
            elif command == "lsgroup" and rest:
                members = self._members(client, rest.strip())
                if members:
                    client.notice(self._describe(members))
            elif command == "mkgroup" and rest:
                self._make_group(client, rest.split())
            elif command in ("to", "togroup") and ": " in rest:
                target, body = rest.split(": ", 1)
                recipients, prefix = self._route(
                    client, "user" if command == "to" else "group",
                    target.strip())
                for name in recipients:
                    self._clients[name].notice(f"{prefix}: {body}")
            else:
                self._broadcast(f"{client.name}: {text}")
        return True

    def _share_file(self, client: Client, message: dict) -> None:
        filename, content = message.get("name"), message.get("content")
        scope, target = message.get("scope"), message.get("target")
        if not (isinstance(filename, str) and isinstance(content, str)):
            return
        if len(content.encode("utf-8", "replace")) > protocol.MAX_FILE_BYTES:
            client.notice("Error: file is larger than 64 KB")
            return
        with self._lock:
            if scope == "all":
                recipients, prefix = list(self._clients), client.name
            else:
                recipients, prefix = self._route(client, scope, target)
            for name in recipients:
                self._clients[name].notice(
                    f"{prefix} shared {filename[:100]}:\n{content}")

    def _route(self, client: Client, scope, target):
        """Who receives a private or group message, and how it is labelled."""
        if scope == "user":
            if target not in self._clients:
                client.notice(f"{target} doesn't exist!!")
                return [], ""
            return {client.name, target}, f"{client.name} (private)"
        if scope == "group":
            return self._members(client, target), f"{target}>{client.name}"
        return [], ""

    def _members(self, client: Client, group):
        members = self._groups.get(group)
        if members is None:
            client.notice(f"{group} does not exist")
        elif client.name not in members:
            client.notice("You are not a member of this group")
        else:
            return sorted(members)
        return []

    def _make_group(self, client: Client, words: list) -> None:
        group, invited = words[0], words[1:]
        if not valid_name(group):
            client.notice("Group name must be 1-20 characters without ':'.")
            return
        if group in self._groups:
            client.notice(f"{group} already exists")
            return
        members = self._groups[group] = {client.name}
        client.notice(f"{group} has been created!")
        for name in invited:
            if name not in self._clients:
                client.notice(f"{name} doesn't exist!!")
            elif name not in members:
                members.add(name)
                self._clients[name].notice(f"You joined {group} group")

    def _describe(self, names) -> str:
        return "\n".join(f"Name: {n}  ID: {self._clients[n].user_id}"
                         for n in names)

    def _broadcast(self, text: str) -> None:
        for client in self._clients.values():
            client.notice(text)


def main() -> None:
    parser = argparse.ArgumentParser(description="TCP chat server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=11111)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    server = ChatServer(args.host, args.port)
    print(f"Server is Listening on Port {server.address[1]}...")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down")
    finally:
        server.close()


if __name__ == "__main__":
    main()
