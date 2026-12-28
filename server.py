import socket
import threading
import os
from datetime import datetime

HOST = '127.0.0.1'
PORT = 12345
MAX_CLIENTS = 5

file_lock = threading.Lock()
client_semaphore = threading.Semaphore(MAX_CLIENTS)

client_counter = 0
active_clients_map = {}


def get_next_client_id():
    global client_counter
    with file_lock:
        client_counter += 1
        return client_counter


def get_next_record_id(filename):
    if not os.path.exists(filename):
        return 1
    with open(filename, 'r', encoding='utf-8') as f:
        lines = [line for line in f if line.strip()]
        if not lines:
            return 1
        try:
            last_id = int(lines[-1].split()[0])
            return last_id + 1
        except (ValueError, IndexError):
            return len(lines) + 1


def handle_client(conn, addr):
    client_ip = addr[0]
    client_port = addr[1]

    client_id = get_next_client_id()
    filename = f"{client_id}_client.txt"
    print(f"[+] Подключен клиент #{client_id}: {client_ip}:{client_port} -> файл {filename}")

    try:
        conn.sendall("CONNECTED".encode('utf-8'))
        conn.sendall(f"CLIENT_ID:{client_id}".encode('utf-8'))

        while True:
            data = conn.recv(1024)
            if not data:
                break

            command = data.decode('utf-8').strip()

            if command.startswith("WRITE|"):
                parts = command.split("|")
                if len(parts) == 3:
                    fio = parts[1].strip()
                    age = parts[2].strip()
                    new_id = get_next_record_id(filename)
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    record = f"{new_id} {fio}, {age}, {client_ip}, {timestamp}\n"

                    with file_lock:
                        with open(filename, 'a', encoding='utf-8') as f:
                            f.write(record)

                    conn.sendall("OK: Данные успешно записаны.".encode('utf-8'))

            elif command == "READ":
                if not os.path.exists(filename):
                    conn.sendall("Ваш файл еще не создан (нет записей).".encode('utf-8'))
                else:
                    with file_lock:
                        with open(filename, 'r', encoding='utf-8') as f:
                            content = f.read()
                    conn.sendall(content.encode('utf-8'))

            elif command == "EXIT":
                break
            else:
                conn.sendall("Неизвестная команда.".encode('utf-8'))

    except Exception as e:
        print(f"[!] Ошибка с клиентом #{client_id} ({client_ip}): {e}")
    finally:
        conn.close()
        client_semaphore.release()
        print(f"[-] Клиент #{client_id} отключен: {client_ip}")


def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(MAX_CLIENTS)
    print(f"Сервер запущен на {HOST}:{PORT}. Максимум клиентов: {MAX_CLIENTS}")

    while True:
        conn, addr = server.accept()

        if not client_semaphore.acquire(blocking=False):
            try:
                conn.sendall("ОТКАЗ: Сервер перегружен. Максимум 5 клиентов.".encode('utf-8'))
            except:
                pass
            conn.close()
            print(f"[!] Отказано клиенту {addr[0]}:{addr[1]} (лимит {MAX_CLIENTS})")
            continue

        client_thread = threading.Thread(target=handle_client, args=(conn, addr))
        client_thread.daemon = True
        client_thread.start()


if __name__ == "__main__":
    start_server()