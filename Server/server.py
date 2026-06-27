# import required library 
import socket
import threading
from os.path import exists


IP = "127.0.0.1" # validation localhost IP address 
PORT = 11111
# below we create socket obj , that serves as endpoint for network communication
# socket.AF_INET Address Family - Internet , which look like 192.168.1.1 or 127.0.0.1
# socket.SOCK_STREAM - Socket Type , which is here TCP (fit chat programming)
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
# Bind the socket to a specific address and port
server.bind((IP, PORT))
# always waiting and lisiting to incoming connection (new client that need to connect and use this server)
server.listen()
# lsit that contains all clients who's join to server .
clients = []
# clients list name .
names = []
# clients list ID .
IDS = []
# list of groups that created from client , or it's joined it (all group it's member of it ) (one of the servecies that the server provide is mkgroup)
groupNames = []
#  track all the chat groups that have been created.
#  Each group in this list is itself a list containing the client objects that belong to that group.
groups = []
# var that has the size of chunks 
BUFFERSIZE = 1024


# this function just print all command that the client can use form the server
def showHelp(client):
    help_message = """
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
"""
    client.send(help_message.encode("utf-8"))


# check valid id when new client try to connect to the server .
def checkID(ID):
    if len(ID) != 9:
        return False
    for id in IDS:
        if id == ID:
            return False
    return True

# this send messge to all connected client on server from the current client 
def broadCast(message):
    for client in clients:
        client.send(message.encode("utf-8"))

# this function iterate to all groups list , and check if the groupName is exists or not 
def groupExists(groupName):
    for group in groupNames:
        if group == groupName:
            return True
    return False

# chech if client is a member of some group (need it when some client try to send messege to group , if he isn't joined the group , he can't send messge to group
# and can't show member of group)
# so it look at groups in index  , and check if the client member of this group 
def hasPermission(client, index):
    for c in groups[index]:
        if c == client:
            return True
    return False

# Returns a list of all groups that the client belongs to 
def showGroups(client):
    clientgroups = []
    index = 0
    for group in groups:
        for c in group:
            if c == client:
                clientgroups.append(groupNames[index])
                break
        index = index + 1
    return clientgroups

#  Sends a message to a specific client , after take it's socket and string messege , and send it through client socket connection 
def sendTo(client, message):
    client.send(message.encode("utf-8"))

# Sends a list of all connected users to the requesting client
def listConnectingUsers(client):
    for c in clients:
        index = clients.index(c)
        name = names[index]
        ID = IDS[index]
        client.send(f"Name: {name}  ID : {ID}\n".encode("utf-8"))

# Handles file transfer operations in different modes
# it's work in 3 mode 
# mode 0 : Send file to a specific user (private file transfer)
# mode 1 : Send file to all members of a group
# mode 2 : Broadcast file to all connected users
# also it's file line by line and and print each line as messege
def transferfile(message, client, index, mode):
    try:
        if index != -1:
            groupName = groupNames[index]
        indexforSender = clients.index(client)
        sender = names[indexforSender]
        path = message.split("transferfile ")[1].strip()
        # boolean value will retuen as it check the path of file that you want to send , if it's exist 
        isExists = exists(path)
        if not isExists:
            raise Exception("File does not exist")
        with open(path, 'r') as file1:
            # here we read the lines of files 
            Lines = file1.readlines()
            for line in Lines:
                if mode == 0:
                    message_text = f"{sender}: {line}"
                    clients[index].send(message_text.encode("utf-8"))
                    # send will send it to all member of group 
                    client.send(message_text.encode("utf-8"))
                elif mode == 1:
                    for c in groups[index]:
                        c.send(f"{groupName}>{sender}: {line}".encode("utf-8"))
                else:
                    message_text = f"{sender}: {line}"
                    broadCast(message_text)
    except Exception as e:
        client.send(f"Error: {e}".encode("utf-8"))

# Checks if a user with the given name is connected to the server , by iterate name list 
def userExists(username):
    for name in names:
        if username == name:
            return True
    return False

#  Handles private messages between users
# Parses the message to extract recipient and content
# Validates that the recipient exists
# If the content is a file transfer, calls transferfile
# Otherwise, sends the private message to both sender and recipient
# Usage: Called when a client uses the "to [user]: [message]" format
def privateConversation(client, message):
    try:
        # Extract the actual message content after "to user: "
        parts = message.split("to ", 1)
        if len(parts) < 2:
            return
            
        rest = parts[1]
        if ": " not in rest:
            return
            
        reciver, msg_content = rest.split(": ", 1)
        reciver = reciver.strip()
        
        if not userExists(reciver):
            client.send(f"{reciver} doesn't exist!!".encode("utf-8"))
            return
            
        index = names.index(reciver)
        sender_index = clients.index(client)
        sender_name = names[sender_index]
        
        if msg_content.startswith("transferfile"):
            transferfile(msg_content, client, index, 0)
        else:
            message_to_send = f"{sender_name} (private): {msg_content}"
            sendTo(client, message_to_send)
            sendTo(clients[index], message_to_send)
            
    except Exception as e:
        client.send(f"Error in private message: {e}".encode("utf-8"))

#  Sends a list of all members in a specific group to the requesting client
def listGroupMembers(groupName, client):
    if groupExists(groupName):
        index = groupNames.index(groupName)
        if hasPermission(client, index):
            member_list = ""
            for c in groups[index]:
                client_index = clients.index(c)
                name = names[client_index]
                ID = IDS[client_index]
                member_list += f"Name: {name}  ID: {ID}\n"
            client.send(member_list.encode("utf-8"))
        else:
            client.send("You don't have permission to display these information".encode("utf-8"))
    else:
        client.send(f"{groupName} does not exist".encode("utf-8"))

# Handles sending messages to a group
# Parses the message to extract group name and content
# Validates that the group exists
# Checks if the client has permission to send to the group
# If content is a file transfer, calls transferfile with group mode
# Otherwise, sends the message to all group members
# Usage: Called when a client uses the "togroup [group]: [message]" format
def sendToGroup(message, client):
    try:
        if "togroup " not in message:
            return
            
        parts = message.split("togroup ", 1)
        rest = parts[1]
        
        if ": " not in rest:
            return
            
        groupName, msg_content = rest.split(": ", 1)
        groupName = groupName.strip()
        
        if groupExists(groupName):
            indexForClient = clients.index(client)
            indexForGroup = groupNames.index(groupName)
            
            if hasPermission(client, indexForGroup):
                if msg_content.startswith("transferfile"):
                    transferfile(msg_content, client, indexForGroup, 1)
                else:
                    for c in groups[indexForGroup]:
                        c.send(f"{groupName}>{names[indexForClient]}: {msg_content}".encode("utf-8"))
            else:
                client.send("You don't have permission to send to this group".encode("utf-8"))
        else:
            client.send(f"{groupName} does not exist".encode("utf-8"))
    except Exception as e:
        client.send(f"Error: {e}".encode("utf-8"))

# Creates a new group and adds specified members
# Parses the command to extract group name and member list
# Creates the group with the requesting client as the first member
# Adds other specified members if they exist
# Notifies all members that they've been added to the group
# Adds the new group to the server's group lists
# Usage: Called when a client uses the "mkgroup [name] [members]" command
def makeGroup(message, client):
    try:
        if "mkgroup " not in message:
            return
            
        parts = message.split("mkgroup ", 1)
        group_info = parts[1].split()
        
        if len(group_info) < 1:
            client.send("Group name required".encode("utf-8"))
            return
            
        groupName = group_info[0]
        groupNames.append(groupName)
        group = [client]
        
        client.send(f"{groupName} has been created!".encode("utf-8"))
        
        for i in range(1, len(group_info)):
            member = group_info[i]
            if userExists(member):
                index = names.index(member)
                if clients[index] != client:
                    group.append(clients[index])
                    clients[index].send(f"You joined {groupName} group".encode("utf-8"))
            else:
                client.send(f"{member} doesn't exist!!".encode("utf-8"))
        
        groups.append(group)
        
    except Exception as e:
        client.send(f"Error creating group: {e}".encode("utf-8"))

# Handles client disconnection and cleanup
# Removes the client from all groups
# Cleans up empty groups
# Removes the client from the main client, name, and ID lists
# Notifies all users that the client has left
# Closes the client socket connection
# Usage: Called when a client disconnects or uses the "exit" command
def removeClient(client):
    if client in clients:
        index = clients.index(client)
        name = names[index]
        ID = IDS[index]
        
        # Remove from groups
        for i in range(len(groups)):
            if client in groups[i]:
                groups[i].remove(client)
        
        # Clean up empty groups
        non_empty_groups = []
        non_empty_group_names = []
        
        for i, group in enumerate(groups):
            if len(group) > 0:
                non_empty_groups.append(group)
                non_empty_group_names.append(groupNames[i])
        
        # Update global lists
        groups.clear()
        groupNames.clear()
        groups.extend(non_empty_groups)
        groupNames.extend(non_empty_group_names)
        
        # Remove from main lists
        clients.remove(client)
        names.remove(name)
        IDS.remove(ID)
        
        # Broadcast leave message
        broadCast(f"{name} has left the server")
        print(f"{name} has left the server")
        
        client.close()

# ---------------------------------------------------------Main Functions for client to handle command and send messege ---------------------------------
# Main function for handling client messages and commands
# Runs in a continuous loop for each client thread
# Receives messages from the client
# Parses and routes messages to appropriate handler functions
# Handles all supported commands (ls, togroup, lsgroup, to, shgroup, mkgroup, transferfile, help, exit)
# Calls removeClient on error or exit command
# Usage: Runs in a separate thread for each connected client
def handle_Client(client):
    while True:
        try:
            message = client.recv(1024).decode("utf-8")
            
            # Extract the actual command/message part (after "Name: ")
            if ": " in message:
                actual_message = message.split(": ", 1)[1].strip()
            else:
                actual_message = message.strip()
            
            print(f"Received from client: '{actual_message}'")  # Debug print
            
            if actual_message == "ls":
                listConnectingUsers(client)
            elif actual_message.startswith("togroup "):
                sendToGroup(message, client)
            elif actual_message.startswith("lsgroup "):
                groupName = actual_message.split("lsgroup ", 1)[1].strip()
                listGroupMembers(groupName, client)
            elif actual_message.startswith("to "):
                # FIXED: Pass both client and message to privateConversation
                privateConversation(client, message)  # This line was fixed
            elif actual_message == "shgroup":
                clientGroups = showGroups(client)
                if clientGroups:
                    groups_list = "\n".join(clientGroups)
                    client.send(f"Your groups:\n{groups_list}".encode("utf-8"))
                else:
                    client.send("You don't belong to any group :(".encode("utf-8"))
            elif actual_message.startswith("mkgroup "):
                makeGroup(message, client)
            elif actual_message.startswith("transferfile "):
                transferfile(actual_message, client, -1, 2)
            elif actual_message == "help":
                showHelp(client)
            elif actual_message == "exit":
                removeClient(client)
                break
            else:
                # Regular broadcast message
                broadCast(message)
                
        except Exception as e:
            print(f"Error in handle_Client: {e}")
            removeClient(client)
            break

# Handles incoming client connections
# Runs in a continuous loop accepting new connections
# Requests and validates client name and ID
# Adds valid clients to tracking lists
# Sends welcome message and help information
# Starts a new thread to handle the client's messages
# Rejects clients with invalid IDs
# Usage: Main server function that manages all incoming connections
def handle_Connections():
    while True:
        try:
            client, address = server.accept()
            client.send("Name".encode("utf-8"))
            name = client.recv(BUFFERSIZE).decode("utf-8")
            client.send("ID".encode("utf-8"))
            ID = client.recv(BUFFERSIZE).decode("utf-8")
            
            isValid = checkID(ID)
            if isValid:
                names.append(name)
                IDS.append(ID)
                clients.append(client)
                client.send("Connected to server!".encode("utf-8"))
                showHelp(client)
                print(f"{name} ({address}) has connected successfully!")
                broadCast(f"{name} has joined the server")
                
                thread = threading.Thread(target=handle_Client, args=(client,))
                thread.start()
            else:
                client.send("Your ID is not valid! Must be 9 unique digits.".encode("utf-8"))
                client.close()
                
        except Exception as e:
            print(f"Error in handle_Connections: {e}")

print("Server is Listening on Port 11111...")
handle_Connections()