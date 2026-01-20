# Daniel Torres - CSC 138 - 11/13/2025

import socket
import sys
import threading
import datetime

MAX_CLIENTS = 10
IDLE_TIMEOUT = 60


clients = {} # dict that will map client sockets(conn) as keys to usernames as values
clients_lock = threading.Lock()
file_lock = threading.Lock()


# Helper Functions
def safe_send(conn, message):
    try:
        conn.sendall(message.encode())
    except Exception as e:
        print(f" Error sending message: {e}")
        with clients_lock:
            username = clients.pop(conn, "Unknown")

def brodcast(message, exclude_conn=None):
    with clients_lock: # Snapshot of current clients
        targets = [c for c in clients.keys() if c is not exclude_conn] 
    for conn in targets:
        safe_send(conn, message)

def log_messages(sender_conn, target_conn, message):
    with clients_lock:
        sender_username = clients.get(sender_conn, "Unknown")
        target_username = clients.get(target_conn, "Unknown")
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with file_lock:
        with open(f"{target_username}.txt", "a") as target_log:
            target_log.write(f" [{timestamp}] INFO: Message received by {target_username} from {sender_username} - \"{message}\"\n")
        with open(f"{sender_username}.txt", "a") as sender_log:
            sender_log.write(f" [{timestamp}] INFO: Message sent by {sender_username} to {target_username} - \"{message}\"\n")
    

# Command Handlers
def handle_join(args, conn):
    if len(args) != 1:
        safe_send(conn," Usage: JOIN <username>" )
        return
    username = args[0]
    with clients_lock:
        if username in clients.values():
            safe_send(conn, " Username already taken.")
            return None
        clients[conn] = username
    print(f" {username} Joined the Chatroom")
    safe_send(conn, f"{username} joined! Connected to server!")
    brodcast(f" {username} joined!", conn)

def handle_quit(args, conn):
    with clients_lock: 
        username = clients.pop(conn, None)
    if username:
        safe_send(conn, f" {username} is quitting the chat server")
        brodcast(f" {username} left", exclude_conn=conn)

def handle_brodcast(args, conn):
    if len(args) < 1:
        safe_send(conn, " Usage: BCST <message>")
        return
    message = ' '.join(args)
    with clients_lock:
        username = clients.get(conn, "Unknown")
    brodcast(f" {username}: {message}", exclude_conn=conn)

def handle_message(args, conn):
    if len(args) < 2:
        safe_send(conn, " Usage: MESG <username> <message>")
        return
    target_username = args[0]
    message = ' '.join(args[1:]) # Reassmble message
    with clients_lock:
        sender_username = clients.get(conn, "Unknown")
        target_conn = None
        for c, u in clients.items(): # For key item pairs in dict
            if u == target_username:
                target_conn = c
                break
    if target_conn:
        safe_send(target_conn, f" {sender_username}: {message}")
        log_messages(conn, target_conn, message)
    else:
        safe_send(conn, f" User {target_username} not found.")
        
def handle_log(args, conn):
    try:
        with clients_lock:
            username = clients.get(conn, "Unknown")
        with file_lock:
            with open(f"{username}.txt", "r") as log_file:
                logs = log_file.read()
        safe_send(conn, f" Log for {username}:\n{logs}")
    except FileNotFoundError:
        safe_send(conn, f" No log file found for {username}.")


def handle_list(args, conn):
    with clients_lock:
        user_list = ','.join(clients.values())
    safe_send(conn, f"Currently connected: {user_list}")


# Command Dispatcher
commands = {
    "JOIN": handle_join,
    "QUIT": handle_quit,
    "BCST": handle_brodcast,
    "MESG": handle_message,
    "LOG" : handle_log,
    "LIST": handle_list
}

def handle_timeout(conn):
    safe_send(conn, " Disconnected due to inactivity.")
    safe_send(conn, " Goodbye.")
    with clients_lock:
        username = clients.pop(conn, None)
    print(f"{username}'s session is terminated due to inactivity for {IDLE_TIMEOUT} seconds.")
    brodcast(f" {username} left", exclude_conn=conn)

def process_command(message, conn):
    parts = message.strip().split()
    cmd = parts[0].upper()
    args = parts[1:]
    if cmd in commands:
        commands[cmd](args, conn)
    else:
        safe_send(conn, f"Unknown command: {cmd}")
        print(f" Unknown command: {cmd}")


def client_thread(conn, addr):
    conn.settimeout(IDLE_TIMEOUT) 
    try:
        while True:
            try:
                data = conn.recv(1024)
                if not data:
                    break
                message = data.decode()
                process_command(message, conn)
            except socket.timeout:
                handle_timeout(conn)
                break
    except socket.timeout:
        handle_timeout(conn)
    except Exception as e:
        print(f" Error with client {addr}: {e}")
        with clients_lock:
            username = clients.pop(conn, "Unknown")
    finally:
        with clients_lock:
            username = clients.pop(conn, "Unknown")
        conn.close()
        print(f" Connection with {addr} closed")


def create_server(server_port):
    svr_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    svr_sock.bind (('127.0.0.1',server_port))
    svr_sock.listen(MAX_CLIENTS)
    svr_sock.settimeout(1)
    print(f" The Chat Server Started")
    try:
        while True:
            try:
                conn, addr = svr_sock.accept()
            except socket.timeout:
                continue
            with clients_lock:
                if len(clients) >= MAX_CLIENTS:  # Check max clients
                    safe_send(conn, "The server is full. Try again later.")
                    print(f" Refused connection from {addr} - server full")
                    conn.close()
                    continue
            print(f" Connected with {addr}")
            t = threading.Thread(target=client_thread, args=(conn,addr), daemon=True)
            t.start()

    except KeyboardInterrupt:
        svr_sock.close()
        sys.exit(0)


def main():
    if len(sys.argv) != 2:
        print(" Usage: python server.py <port number>")
        sys.exit(1)
        
    server_port = int(sys.argv[1])
    create_server(server_port)

if __name__ == "__main__":
    main()