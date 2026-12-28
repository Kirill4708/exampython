import socket

HOST = '127.0.0.1'
PORT = 12345
client_id_counter = 1


def start_client():
    global client_id_counter

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((HOST, PORT))
    except ConnectionRefusedError:
        print("Сервер не запущен. Сначала запустите server.py")
        return

    # Читаем ответ сервера о подключении
    response = client.recv(1024).decode('utf-8')
    if response.startswith("ОТКАЗ"):
        print(response)
        client.close()
        return
    elif response == "CONNECTED":
        print("Подключение к серверу успешно.")
    else:
        print("Неожиданный ответ сервера:", response)
        client.close()
        return

    while True:
        print("\n--- МЕНЮ ---")
        print("1. Записать данные в файл")
        print("2. Прочитать данные из файла")
        print("3. Выход")
        choice = input("Выберите действие: ").strip()

        if choice == '1':
            print(f"Ваш автоматический ID: {client_id_counter}")
            print("Введите данные в формате: Фамилия Имя Отчество Возраст (через пробел)")
            user_input = input("Ввод: ").strip()

            parts = user_input.split()
            if len(parts) < 4:
                print("Ошибка: введите Фамилию, Имя, Отчество и Возраст через пробел.")
                continue

            age = parts[-1]
            fio = " ".join(parts[:-1])

            msg = f"WRITE|{fio}|{age}"
            client.sendall(msg.encode('utf-8'))

            response = client.recv(4096).decode('utf-8')
            print("Ответ сервера:", response)
            client_id_counter += 1

        elif choice == '2':
            client.sendall("READ".encode('utf-8'))
            response = client.recv(4096).decode('utf-8')
            print("\n--- ДАННЫЕ ИЗ ФАЙЛА ---")
            print(response if response else "Файл пуст.")

        elif choice == '3':
            client.sendall("EXIT".encode('utf-8'))
            break
        else:
            print("Неверный выбор. Попробуйте снова.")

    client.close()
    print("Клиент завершил работу.")


if __name__ == "__main__":
    start_client()