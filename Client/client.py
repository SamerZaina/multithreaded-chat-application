
import threading
import socket
name = input("Name: ")
ID = input("ID: ")
#  Establish connection to the serve (TCP connection)
client = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
client.connect(("127.0.0.1",11111)) # connect to the same IP , Port number of the server 
BUFFERSIZE = 1024

#  Handle incoming messages from the server 
#Runs in an infinite loop to continuously check for incoming message
# message = client.recv(BUFFERSIZE).decode("ascii"): Receives and decodes message from server
# Handles server requests:
# If server sends "Name": Client responds by sending their name
# If server sends "ID": Client responds by sending their ID
# Any other message: Prints it to the console (chat messages, notifications)
# Exception handling: If an error occurs, closes the connection and breaks the loop
def recieve_Data():
    while True:
        try:
            message = client.recv(BUFFERSIZE).decode("ascii")
            if message == "Name":
                client.send(name.encode("ascii"))
            elif message == "ID":
                client.send(ID.encode("ascii"))
            else:
               print(message)


        except:
            print("An error has  occurred")
            client.close()
            break

# Handle outgoing messages to the server
# Runs in an infinite loop to continuously accept user input
# input(""): Waits for user to type a message and press Enter
# message = f'{name}: {input("")}': Formats the message with the user's name
# Example: If name is "Alice" and user types "Hello", becomes "Alice: Hello"
# client.send(message.encode("ascii")): Encodes and sends the message to the server
# Exception handling: If an error occurs, closes the connection and breaks the loop
def send_Data():
    while True:
        try:
            message = f'{name}: {input("")}'
            client.send(message.encode("ascii"))
        except:
            print("An error has  occurred")
            client.close()
            break

# Thread Creation and Execution
receiving_thread = threading.Thread(target=recieve_Data)
receiving_thread.start() # Launches both threads to run concurrently
Sending_thread = threading.Thread(target=send_Data)
Sending_thread.start()