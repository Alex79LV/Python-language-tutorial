---
id: sockets-tcp
title: Обмен по сети — сокеты
summary: Адрес и порт; клиент TCP — create_connection, sendall, recv; TCP — поток байтов, а не сообщения; функция «прочитать ровно N байтов»; пустой recv — соединение закрыто; таймаут и ошибки сети; модель прибора в потоке; Modbus TCP; UDP; кому открыт сервер.
---

## Прибор с сетевым разъёмом

ПЛК, преобразователь или весы с Ethernet доступны по **адресу** (`192.168.1.10`) и **порту** — номеру программы на этом адресе (у Modbus TCP — 502). Программа, которая ждёт соединений, — **сервер**; та, что подключается, — **клиент**. Прибор почти всегда сервер, наша программа — клиент.

Соединение в программе — объект **сокет** из модуля `socket`. Адрес `127.0.0.1` — «этот же компьютер»: на нём и проверим обмен. Модель прибора в файле `device.py` работает в отдельном потоке и отвечает на команды-строки:

```file device.py
import socket
import threading


def serve(server, registers):
    """Answer one client: b"READ temp\\n" -> b"23.45\\n"."""
    connection, _ = server.accept()                 # wait for a client
    with connection, connection.makefile("rwb") as stream:
        for line in stream:                         # until the client leaves
            command, _, name = line.decode("ascii").strip().partition(" ")
            if command == "READ" and name in registers:
                stream.write(f"{registers[name]}\n".encode("ascii"))
            elif command != "SLEEP":                # SLEEP: a device that hangs
                stream.write(b"ERROR\n")
            stream.flush()
    server.close()


def start(registers):
    """Start the model in a thread; return its address."""
    server = socket.create_server(("127.0.0.1", 0))  # port 0: any free one
    threading.Thread(target=serve, args=(server, registers), daemon=True).start()
    return server.getsockname()
```

```python local
import socket

import device

address = device.start({"temp": 23.45, "pressure": 101.3})
with socket.create_connection(address, timeout=2) as connection:
    for command in ("READ temp", "READ pressure", "READ speed"):
        connection.sendall(command.encode("ascii") + b"\n")
        print(command, "->", connection.recv(1024))
```

- `create_connection((адрес, порт), timeout=…)` подключается; `with` закроет сокет.
- `sendall` отправляет все байты. Есть и `send`, но он может отправить только часть и вернуть их число.
- `recv(1024)` ждёт и возвращает **до** 1024 байтов.

> [!NOTE]
> Сокетов в браузерном Python нет: запустите сайт командой `python server.py`.

## TCP не знает о сообщениях

TCP гарантирует, что байты придут все и по порядку. Но где кончается одно сообщение и начинается другое, он не знает: два `sendall` могут прийти одним `recv`, а один длинный — несколькими. Пример выше работал, потому что ответы короткие и мы ждали каждого. На это полагаться нельзя.

Границу задаёт протокол. Способов два: **конец строки** `\n` или **длина** в начале. Для строк удобен `makefile` — сокет становится похож на файл:

```python local
import socket

import device

address = device.start({"temp": 23.45, "pressure": 101.3})
with socket.create_connection(address, timeout=2) as connection:
    connection.sendall(b"READ temp\nREAD pressure\n")
    with connection.makefile("r", encoding="ascii", newline="\n") as answers:
        print(float(answers.readline()), float(answers.readline()))
```

Для двоичных кадров нужна функция «прочитать ровно `size` байтов»:

```python local
import socket


def receive_exactly(connection, size):
    data = b""
    while len(data) < size:
        piece = connection.recv(size - len(data))
        if not piece:
            raise ConnectionError(f"closed after {len(data)} of {size} bytes")
        data += piece
    return data


left, right = socket.socketpair()             # two connected sockets for a test
with left, right:
    left.sendall(b"\x00\x05he")
    left.sendall(b"llo\x00\x09bye")
    left.close()
    try:
        while True:
            size = int.from_bytes(receive_exactly(right, 2), "big")
            print(receive_exactly(right, size))
    except ConnectionError as error:
        print("ConnectionError:", error)
```

**Пустой результат `recv` — это не «пока нет данных», а «собеседник закрыл соединение».** Если его не проверить, цикл станет вечным.

## Таймаут и ошибки

Прибор может выключиться, не попрощавшись, и `recv` без таймаута будет ждать бесконечно. С таймаутом он выбросит `TimeoutError`:

```python local
import socket

import device

address = device.start({"temp": 23.45})
try:
    with socket.create_connection(address, timeout=0.2) as connection:
        connection.sendall(b"SLEEP\n")
        print(connection.recv(1024))
except TimeoutError:
    print("no answer in 0.2 s")
```

| Исключение | Что случилось |
|---|---|
| `TimeoutError` | нет ответа за отведённое время |
| `ConnectionRefusedError` | адрес есть, но на этом порту никто не ждёт |
| `ConnectionResetError` | соединение оборвано другой стороной |
| `socket.gaierror` | имя не нашлось в сети |

Все они — потомки `OSError`, поэтому в программе опроса пишут один `except OSError`. После ошибки сокет закрывают и подключаются **заново** через паузу: опоздавший ответ в старом соединении приняли бы за ответ на новый вопрос.

## Modbus TCP

Это тот же Modbus из урока 13.3, но в другой обёртке. CRC нет: за целостность отвечает TCP. Вместо неё — заголовок из 7 байтов: номер запроса, ноль, длина остатка, адрес устройства.

```python
import struct

request = struct.pack(">HHHBBHH", 1, 0, 6, 1, 3, 0, 2)
print(request.hex(" "))

answer = bytes.fromhex("00 01 00 00 00 07 01 03 04 09 29 03 f5")
number, protocol, length, unit = struct.unpack(">HHHB", answer[:7])
print("answer to request", number, "- bytes after the length field:", length)
print(struct.unpack(">HH", answer[9:]))
```

Читают такой ответ в два приёма: ровно 7 байтов заголовка, затем ровно `length - 1` байтов. Номер запроса в ответе сверяют со своим.

Есть и готовые пакеты (например, `pymodbus`): в рабочей программе берите их. Но когда «связи нет», разбираться придётся с байтами — теперь вы их читаете.

## UDP и безопасность

**UDP** (`socket.SOCK_DGRAM`) отправляет отдельные сообщения без соединения. Границы сохраняются, зато сообщение может потеряться, повториться или прийти не по порядку. Его берут для частых показаний, где следующее заменит потерянное.

> [!WARNING]
> Сервер на `127.0.0.1` виден только этому компьютеру, а на `0.0.0.0` — всей сети. В простых протоколах, включая Modbus, **нет пароля**: управлять прибором сможет любой, кто до него дотянулся. Не открывайте такие порты в интернет и держите станки в отдельной сети.

```quiz
? Что означает пустой результат `recv`?
+ собеседник закрыл соединение
- данных пока нет
- истёк таймаут

? Прибор отправил 100 байтов одним `sendall`. Сколько вернёт один `recv(1024)`?
+ от 1 до 100
- всегда 100
- всегда 1024

? Какое исключение будет, если прибор молчит дольше таймаута?
= TimeoutError

? Что надёжнее сделать после таймаута?
+ закрыть сокет и подключиться заново
- сразу послать следующий запрос в то же соединение
- увеличить размер в recv

? Почему в Modbus TCP нет CRC?
+ целостность данных проверяет сам TCP
- в сети не бывает ошибок
- её забыли добавить
```

## Практика

````task
id: py13-tcp-client
title: Клиент весов
local: yes
---
Модель весов в файле `scales.py` запускается вызовом `scales.start()`, который возвращает адрес. На команду `W 3\n` (вес с платформы 3) она отвечает строкой `3 12.50 kg\n`, на неизвестную платформу — `? N\n`. Модель отправляет ответ **по кускам**, как настоящая сеть.

На входе — номера платформ через пробел. Подключитесь **один раз**, запросите каждую и напечатайте `platform N: 12.50` или `platform N: unknown`. В конце — сумму известных весов с двумя знаками: `total: …`.
---file scales.py
import socket
import threading
import time

WEIGHTS = {"1": "7.25", "2": "0.00", "3": "12.50", "4": "103.75"}


def serve(server):
    connection, _ = server.accept()
    with connection, connection.makefile("rb") as requests:
        for line in requests:
            number = line.decode("ascii").split()[1]
            weight = WEIGHTS.get(number)
            answer = f"{number} {weight} kg\n" if weight else f"? {number}\n"
            for i in range(0, len(answer), 3):
                connection.sendall(answer[i:i + 3].encode("ascii"))
                time.sleep(0.005)
    server.close()


def start():
    server = socket.create_server(("127.0.0.1", 0))
    threading.Thread(target=serve, args=(server,), daemon=True).start()
    return server.getsockname()
---starter
import socket

import scales

numbers = input().split()
address = scales.start()
---solution
import socket

import scales

numbers = input().split()
address = scales.start()
total = 0
with socket.create_connection(address, timeout=2) as connection:
    with connection.makefile("r", encoding="ascii", newline="\n") as answers:
        for number in numbers:
            connection.sendall(f"W {number}\n".encode("ascii"))
            first, second, *_ = answers.readline().split()
            if first == "?":
                print(f"platform {number}: unknown")
            else:
                print(f"platform {number}: {second}")
                total += float(second)
print(f"total: {total:.2f}")
---tests
stdin: 1 3 4
stdout:
platform 1: 7.25
platform 3: 12.50
platform 4: 103.75
total: 123.50
===
stdin: 2 9 3
stdout:
platform 2: 0.00
platform 9: unknown
platform 3: 12.50
total: 12.50
===
stdin: 7
stdout:
platform 7: unknown
total: 0.00
---hint
`connection.makefile("r", encoding="ascii", newline="\n")` даёт объект с методом `readline()`: он сам дождётся конца строки.
---hint
Проверяйте первый элемент ответа: `?` — платформа неизвестна.
````

````task
id: py13-modbus-tcp
title: Кадры Modbus TCP
---
Эта задача — только про байты, без сети. Напишите `split_frames(data)`: в `data` подряд лежат кадры Modbus TCP, последний может быть неполным. Кадр: номер запроса (2 байта), ноль (2), длина остатка (2), затем столько байтов, сколько указано в длине: адрес, функция, данные. Все числа — старшим байтом вперёд. Функция возвращает список пар `(номер, остаток)` и неразобранный хвост.

Для каждого кадра напечатайте `#номер unit=A`, затем: для функции 3 — `registers=[…]` (после функции — байт с числом байтов данных, дальше регистры без знака); для отказа (функция с битом `0x80`) — `error=K`; для прочих — `function=F`. В конце — `left: N bytes`. Ввод — одна строка байтов.
---starter
import struct


def split_frames(data):
    pass


data = bytes.fromhex(input())
---solution
import struct


def split_frames(data):
    frames = []
    while len(data) >= 6:
        number, _, length = struct.unpack(">HHH", data[:6])
        if len(data) < 6 + length:
            break
        frames.append((number, data[6:6 + length]))
        data = data[6 + length:]
    return frames, data


frames, tail = split_frames(bytes.fromhex(input()))
for number, body in frames:
    unit, function = body[0], body[1]
    if function & 0x80:
        text = f"error={body[2]}"
    elif function == 3:
        registers = struct.unpack(f">{body[2] // 2}H", body[3:3 + body[2]])
        text = f"registers={list(registers)}"
    else:
        text = f"function={function}"
    print(f"#{number} unit={unit} {text}")
print(f"left: {len(tail)} bytes")
---tests
stdin: 00 01 00 00 00 07 01 03 04 09 29 03 f5 00 02 00 00 00 03 01 83 02
stdout:
#1 unit=1 registers=[2345, 1013]
#2 unit=1 error=2
left: 0 bytes
===
stdin: 00 07 00 00 00 05 11 03 02 ff ff 00 08 00 00 00 05 11
stdout:
#7 unit=17 registers=[65535]
left: 7 bytes
===
stdin: 01 00 00 00 00 06 02 06 00 01 00 64 00
stdout:
#256 unit=2 function=6
left: 1 bytes
---hint
Сначала проверьте, что есть 6 байтов заголовка, затем — что пришёл весь остаток длиной `length`.
````
