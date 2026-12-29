"""The first example of the paper with a real Redis: the answer to one write is lost. Is the task stored twice?

A small proxy on port 7000 stands between the program and Redis (port 6379) and drops the first answer to a write.
Usage: python lost.py python pay.py [--fixed]
"""
import socket
import struct
import subprocess
import sys
import threading

write_seen = threading.Event()  # the first write has arrived
dropped = threading.Event()     # its answer has been dropped


def answers(redis, client):
    """Pass the answers of Redis on, except the first one after the write."""
    while data := redis.recv(65536):
        if write_seen.is_set() and not dropped.is_set():
            dropped.set()
            client.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))  # close with a reset
            client.shutdown(socket.SHUT_RDWR)
            client.close()
            redis.close()
            return
        client.sendall(data)


def requests(client):
    """Pass the commands of the program on to Redis."""
    redis = socket.create_connection(("127.0.0.1", 6379))
    threading.Thread(target=answers, args=(redis, client), daemon=True).start()
    try:
        while data := client.recv(65536):
            if b"PUSH" in data.upper():
                write_seen.set()
            redis.sendall(data)
    except OSError:
        pass  # the connection was dropped on purpose


def serve(listener):
    while True:
        client, _ = listener.accept()
        threading.Thread(target=requests, args=(client,), daemon=True).start()


def main():
    threading.Thread(target=serve, args=(socket.create_server(("127.0.0.1", 7000)),), daemon=True).start()
    subprocess.run(["redis-cli", "flushall"], stdout=subprocess.DEVNULL)
    program = subprocess.run(sys.argv[1:], capture_output=True, text=True, timeout=20)
    length = subprocess.run(["redis-cli", "llen", "rq:queue:payments"], capture_output=True, text=True).stdout.strip()
    print("error" if program.returncode else "success", "| tasks in the queue:", length)


if __name__ == "__main__":
    main()
