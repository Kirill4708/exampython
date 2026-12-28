import socket
import threading
import os
from datetime import datetime

HOST = '127.0.0.1'
PORT = 12345
MAX_CLIENTS = 5
FILE_NAME = 'ip_client.txt'

file_lock = threading.Lock()
current_id = 1
client_semaphore = threading.Semaphore(MAX_CLIENTS)


def get_next_id():
    global current_id
    with file_lock:
        val = current_id
        current_id += 1
        return val


def handle_client(conn, addr):
    client_ip = addr[0]
    print(f"[+] Подключен клиент: {client_ip}:{addr[1]}")

    try:
        conn.sendall("CONNECTED".encode('utf-8'))  # Подтверждение подключения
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
                    new_id = get_next_id()
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    record = f"{new_id} {fio}, {age}, {client_ip}, {timestamp}\n"

                    with file_lock:
                        with open(FILE_NAME, 'a', encoding='utf-8') as f:
                            f.write(record)

                    conn.sendall("OK: Данные успешно записаны.".encode('utf-8'))

            elif command == "READ":
                if not os.path.exists(FILE_NAME):
                    conn.sendall("Файл еще не создан (нет записей).".encode('utf-8'))
                else:
                    with file_lock:
                        with open(FILE_NAME, 'r', encoding='utf-8') as f:
                            content = f.read()
                    conn.sendall(content.encode('utf-8'))

            elif command == "EXIT":
                break
            else:
                conn.sendall("Неизвестная команда.".encode('utf-8'))

    except Exception as e:
        print(f"[!] Ошибка с клиентом {client_ip}: {e}")
    finally:
        conn.close()
        client_semaphore.release()
        print(f"[-] Клиент отключен: {client_ip}")


def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(MAX_CLIENTS)
    print(f"Сервер запущен на {HOST}:{PORT}. Максимум клиентов: {MAX_CLIENTS}")

    while True:
        conn, addr = server.accept()

        # Пытаемся захватить слот (неблокирующе)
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