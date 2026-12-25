"""Terminal client for the TCP chat server."""
import argparse
import os
import socket
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import protocol  # noqa: E402


def printable(text: str) -> str:
    """Drop control characters so a peer cannot manipulate the terminal."""
    return "".join(c for c in text if c.isprintable() or c in "\n\t")


def read_file(path: str) -> str:
    with open(path, "rb") as file:
        data = file.read(protocol.MAX_FILE_BYTES + 1)
    if len(data) > protocol.MAX_FILE_BYTES:
        raise ValueError("file is larger than 64 KB")
    return data.decode("utf-8")


def build_message(line: str) -> dict:
    """Turn a typed line into a protocol message.

    Files are read here, on the sender's machine. The server only relays
    their content and never opens a path on behalf of a client.
    """
    scope, target, body = "all", None, line.strip()
    command, _, rest = body.partition(" ")
    if command in ("to", "togroup") and ": " in rest:
        target, body = (part.strip() for part in rest.split(": ", 1))
        scope = "user" if command == "to" else "group"
    if body.startswith("transferfile "):
        path = body[len("transferfile "):].strip()
        return {"type": "file", "scope": scope, "target": target,
                "name": os.path.basename(path), "content": read_file(path)}
    return {"type": "command", "text": line}


def receive_loop(sock: socket.socket) -> None:
    try:
        while True:
            print(printable(str(protocol.receive(sock).get("text", ""))))
    except (OSError, protocol.ProtocolError):
        print("Disconnected from the server. Press Enter to quit.")


def main() -> None:
    parser = argparse.ArgumentParser(description="TCP chat client")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=11111)
    args = parser.parse_args()

    name = input("Name: ").strip()
    user_id = input("ID: ").strip()
    try:
        sock = socket.create_connection((args.host, args.port), timeout=10)
    except OSError as error:
        sys.exit(f"Could not connect: {error}")

    with sock:
        sock.sendall(protocol.encode(
            {"type": "join", "name": name, "id": user_id}))
        reply = protocol.receive(sock)
        print(printable(str(reply.get("text", ""))))
        if reply.get("type") != "welcome":
            sys.exit(1)
        sock.settimeout(None)

        receiver = threading.Thread(target=receive_loop, args=(sock,),
                                    daemon=True)
        receiver.start()
        try:
            while receiver.is_alive():
                line = input()
                if not line.strip():
                    continue
                try:
                    sock.sendall(protocol.encode(build_message(line)))
                except (ValueError, protocol.ProtocolError) as error:
                    print(f"Error: {error}")
                except FileNotFoundError:
                    print("Error: File does not exist")
                if line.strip() == "exit":
                    break
        except (KeyboardInterrupt, EOFError, OSError):
            pass


if __name__ == "__main__":
    main()
