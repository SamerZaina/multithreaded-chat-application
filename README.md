# Multi-Threaded TCP Chat Application

> A multi-threaded TCP chat application developed in Python that supports public messaging, private messaging, group communication, file transfer, and concurrent client connections using socket programming.

---

## Overview

This project is a **TCP-based chat application** implemented in Python using the **socket** and **threading** libraries. It follows a client-server architecture where a central server manages multiple clients simultaneously.

The application supports several communication features including public chat, private messaging, group creation and messaging, online user management, and text file sharing between clients.

The server handles multiple concurrent client connections using threads, making the system responsive and capable of serving multiple users at the same time.

---

## Features

- Multi-threaded TCP Server
- Multiple Client Connections
- Length-prefixed JSON protocol, with full Arabic/UTF-8 support
- Automated tests and CI
- Public Chat (Broadcast Messaging)
- Private Messaging
- Group Creation
- Group Messaging
- Display Online Users
- Display User Groups
- Display Group Members
- Text file sharing (UTF-8, up to 64 KB)
- Built-in Help Menu
- Unique name and 9-digit ID per connected user
- Graceful Client Disconnection

---

## Technologies Used

- Python 3
- Socket Programming
- Multi-threading
- TCP/IP Networking

---

## Project Structure

```text
Multithreaded-Chat-Application/
│
├── protocol.py        # message framing shared by both sides
├── tests/
│   └── test_chat.py
│
├── Client/
│   └── client.py
│
├── Server/
│   └── server.py
│
├── Images/
│   ├── server_start.png
│   ├── client_connect.png
│   ├── broadcast_chat.png
│   ├── online_user.png
│   ├── private_chat.png
│   ├── group_created.png
│   ├── group_chat.png
│   ├── show_groups.png
│   ├── group_members.png
│   ├── file_transfer.png
│   ├── help_command.png
│   └── client_disconnect.png
│
├── README.md
├── requirements.txt
└── .gitignore
```

---

## Requirements

- Python 3.9 or newer
- No external libraries

---

# Running the Project

## 1. Start the Server

Open a terminal and navigate to the **Server** folder.

```bash
cd Server
python server.py            # options: --host, --port
```

Expected output:

```text
Server is Listening on Port 11111...
```

---

## 2. Connect the First Client

Open another terminal.

```bash
cd Client
python client.py            # options: --host, --port
```

Enter:

```text
Name: Alice
ID: 123456789
```

After connecting successfully, the client automatically receives the welcome message and the list of supported commands.

Example:

```text
Connected to server!

============================================================
                     AVAILABLE COMMANDS
============================================================
ls                - List all online users
[message]         - Broadcast message to everyone
to [user]: [msg]  - Send private message to specific user
mkgroup [name] [users] - Create a new group
togroup [group]: [msg] - Send message to a group
shgroup           - Show all groups you belong to
lsgroup [group]   - List members of a specific group
transferfile [path] - Send file to everyone
help              - Show this help menu
exit              - Leave the server
============================================================
```

---

## 3. Connect Additional Clients

Open another terminal.

```bash
cd Client
python client.py
```

Example:

```text
Name: Bob
ID: 987654321
```

The server automatically accepts multiple clients simultaneously.

---

# Supported Commands

| Command                         | Description                           |
| ------------------------------- | ------------------------------------- |
| `ls`                            | List all connected users              |
| `[message]`                     | Send a broadcast message to all users |
| `to username: message`          | Send a private message                |
| `mkgroup groupName user1 user2` | Create a new group                    |
| `togroup groupName: message`    | Send a message to a group             |
| `shgroup`                       | Display all groups you belong to      |
| `lsgroup groupName`             | Display members of a group            |
| `transferfile file.txt`         | Broadcast a text file                 |
| `help`                          | Show the help menu                    |
| `exit`                          | Disconnect from the server            |

---

# Example Usage

## Broadcast Message

```text
Hello everyone!
```

Output:

```text
Alice: Hello everyone!
```

---

## List Connected Users

```text
ls
```

Example output:

```text
Name: Alice  ID: 123456789
Name: Bob    ID: 987654321
```

---

## Private Message

```text
to Bob: Hello Bob!
```

Output:

```text
Alice (private): Hello Bob!
```

---

## Create a Group

```text
mkgroup Team Bob
```

Output:

```text
Team has been created!
```

Bob receives:

```text
You joined Team group
```

---

## Send a Group Message

```text
togroup Team: Welcome everyone!
```

Output:

```text
Team>Alice: Welcome everyone!
```

---

## Display Your Groups

```text
shgroup
```

Example output:

```text
Your groups:

Team
```

---

## List Group Members

```text
lsgroup Team
```

Example output:

```text
Name: Alice  ID: 123456789
Name: Bob    ID: 987654321
```

---

## File Transfer

```text
transferfile sample.txt
to Bob: transferfile sample.txt
togroup Team: transferfile sample.txt
```

The client reads the file on the sender's machine and sends its content.
The server only relays it and never opens a path on behalf of a client.

---

## Disconnect

```text
exit
```

The server removes the client from all groups and informs the remaining users that the client has disconnected.

---

# Project Screenshots

## Server Started

![Server](Images/server_start.png)

---

## Client Connection

![Client](Images/client_connect.png)

---

## Broadcast Messaging

![Broadcast](Images/broadcast_chat.png)

---

## Online Users

![Users](Images/online_user.png)

---

## Private Messaging

![Private](Images/private_chat.png)

---

## Group Creation

![Group Creation](Images/group_created.png)

---

## Group Messaging

![Group Chat](Images/group_chat.png)

---

## Display User Groups

![Groups](Images/show_groups.png)

---

## Display Group Members

![Members](Images/group_members.png)

---

## File Transfer

![Transfer](Images/file_transfer.png)

---

## Help Menu

![Help](Images/help_command.png)

---

## Client Disconnection

![Disconnect](Images/client_disconnect.png)

---

# System Architecture

```text
Client (Alice) ──┐
Client (Bob)   ──┼── TCP ──> Server: one reader and one writer thread per client
Client (...)   ──┘           shared users and groups guarded by a lock
```

Every message on the wire is a 4-byte length followed by a UTF-8 JSON object
(see `protocol.py`).

---

# Running the Tests

```bash
python -m unittest discover -s tests -v
```

---

# Security Notes

This is a learning project. Traffic is **not encrypted** and the ID is not a
password, so keep the server on `127.0.0.1` or a network you trust.

---

# Future Improvements

- Graphical User Interface (GUI)
- End-to-End Encryption
- User Authentication with Passwords
- Persistent Chat History
- File Upload Progress
- Image and Multimedia Sharing
- Voice Communication
- Cross-Network Support
- Database Integration

---

## Author

**Eng. Samer Alaa Abu Zaina**

Computer Engineer | Flutter Developr

[Website](https://samerabuzaina.netlify.app/)

---

## License

This project is provided for educational and research purposes.
