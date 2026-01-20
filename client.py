import socket
import sys
import threading


def receiver(sock): # Thread function to receive messages from server
    try:
        while True:
            data = sock.recv(1024)
            if not data:
                break
            print(data.decode())
    except Exception as e:
        print(f" Error receiving data: {e}")
        sys.exit(1)

def join(hostname, server_port):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((hostname, server_port))
        message = input("Enter JOIN followed by your username: ")
        sock.send(message.encode())
        
        recv_thread = threading.Thread(target=receiver, args=(sock,), daemon=True)
        recv_thread.start()

        while True: # Main loop to send messages to server
            message = input()
            if not message:
                continue
            try:
                sock.send(message.encode()) 
            except Exception as e:
                print(f"Error sending data: {e}")
                break
            if message.upper().startswith("QUIT"):
                break
        try:
            sock.shutdown(socket.SHUT_WR)
        except Exception:
            pass
        recv_thread.join(timeout = 1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)



def main():
    if len(sys.argv) != 3:
        print("Usage: python client.py <hostname> <server_port>")
        sys.exit(1)
    hostname = sys.argv[1]
    server_port = int(sys.argv[2])
    join(hostname, server_port)

if __name__ == "__main__":
    main()