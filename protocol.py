"""Wire protocol shared by the server and the client.

Every message is a UTF-8 JSON object preceded by its length as a 4-byte
big-endian integer. TCP is a byte stream, so without this framing two
messages can arrive glued together or split in half.
"""
import json
import socket
import struct

HEADER = struct.Struct("!I")
MAX_FRAME = 512 * 1024      # largest frame either side accepts
MAX_FILE_BYTES = 64 * 1024  # largest text file that can be shared


class ProtocolError(Exception):
    """The peer sent something that is not a valid frame."""


def encode(message: dict) -> bytes:
    body = json.dumps(message, ensure_ascii=False).encode("utf-8")
    if len(body) > MAX_FRAME:
        raise ProtocolError("message too large")
    return HEADER.pack(len(body)) + body


def _read_exactly(sock: socket.socket, size: int) -> bytes:
    data = bytearray()
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("connection closed")
        data.extend(chunk)
    return bytes(data)


def receive(sock: socket.socket) -> dict:
    """Block until one whole message arrives."""
    (size,) = HEADER.unpack(_read_exactly(sock, HEADER.size))
    if size > MAX_FRAME:
        raise ProtocolError("frame too large")
    try:
        message = json.loads(_read_exactly(sock, size).decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise ProtocolError("invalid JSON") from error
    if not isinstance(message, dict):
        raise ProtocolError("message must be an object")
    return message
