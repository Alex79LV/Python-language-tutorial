---
id: device-protocol
title: Обмен с прибором
summary: Запрос, ответ, таймаут; кадр Modbus RTU — адрес, функция, данные, CRC; модель прибора вместо настоящего порта; проверки ответа по порядку; float в двух регистрах; поток байтов и сборка кадров из кусков; настоящий порт через pyserial; осторожность с записью.
---

## Запрос и ответ

С прибором на последовательном порту (RS-232, RS-485) говорят так: компьютер посылает **запрос** — кадр из нескольких байтов, прибор присылает **ответ**. Если запрос испорчен или адрес чужой, прибор просто молчит, поэтому у чтения всегда есть **таймаут** — время, после которого считаем, что ответа не будет.

Правила, по которым устроены кадры, — **протокол**. Возьмём самый распространённый в промышленности, **Modbus RTU**. Данные прибора в нём — пронумерованные **регистры** по 16 битов. Запрос «прочитать регистры» (функция 3):

```text
01        адрес прибора
03        функция: прочитать регистры
00 00     номер первого регистра   (старший байт первым)
00 02     сколько регистров
c4 0b     CRC-16                   (младший байт первым)
```

Ответ: `адрес, 03, число байтов данных, данные, CRC`. Отказ: к номеру функции прибавлено `0x80`, а вместо данных — код причины.

## Модуль протокола и модель прибора

Сборку и разбор кадров вынесем в модуль `modbus.py` — он виден ниже, его импортируют все примеры урока. В нём же `FakeMeter` — **модель** прибора. У неё те же методы `write` и `read`, что у настоящего порта, поэтому программу можно написать и проверить без прибора (утиная типизация, урок 10.6).

```file modbus.py
import struct


class DeviceError(Exception):
    """The device did not answer, refused or sent a damaged frame."""


def crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = crc >> 1 ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def with_crc(body):
    return body + crc16(body).to_bytes(2, "little")


def read_registers(port, address, start, count):
    """Ask for `count` registers; return a tuple of numbers 0..65535."""
    port.write(with_crc(struct.pack(">BBHH", address, 3, start, count)))
    head = port.read(3)
    if len(head) < 3:
        raise DeviceError("no answer")
    refused = head[1] & 0x80
    rest = 2 if refused else head[2] + 2          # data and CRC, or only CRC
    frame = head + port.read(rest)
    if len(frame) < 3 + rest or crc16(frame[:-2]) != int.from_bytes(frame[-2:], "little"):
        raise DeviceError("damaged answer")
    if frame[0] != address:
        raise DeviceError(f"answer from another device: {frame[0]}")
    if refused:
        raise DeviceError(f"refused, code {frame[2]}")
    if frame[2] != 2 * count:
        raise DeviceError("wrong number of registers")
    return struct.unpack(f">{count}H", frame[3:-2])


class FakeMeter:
    """A model of a serial port with one meter behind it."""

    def __init__(self, address, registers):
        self.address = address
        self.registers = registers
        self.output = b""

    def write(self, request):
        self.output = b""
        address, function, start, count = struct.unpack(">BBHH", request[:6])
        if request != with_crc(request[:-2]) or address != self.address:
            return                                # a real device keeps silent too
        if start + count > len(self.registers):
            self.output = with_crc(bytes([address, function | 0x80, 2]))
        else:
            values = self.registers[start:start + count]
            self.output = with_crc(struct.pack(f">BBB{count}H", address, function, 2 * count, *values))

    def read(self, size):
        """Return at most `size` bytes; fewer mean that the time is out."""
        data, self.output = self.output[:size], self.output[size:]
        return data
```

```python
from modbus import FakeMeter, read_registers

port = FakeMeter(address=1, registers=[2345, 1013, 65436])
print(read_registers(port, 1, 0, 2))
port.write(bytes.fromhex("01 03 00 00 00 02 c4 0b"))
print(port.read(100).hex(" "))
```

Во второй половине мы сами отправили байты и увидели «сырой» ответ: `01 03`, четыре байта данных, числа `09 29` и `03 f5`, сумма.

## Проверять всё, что пришло

Функция `read_registers` не верит ответу: длина, контрольная сумма, адрес, отказ, число регистров. Порядок важен: пока не сошлась сумма, остальные байты ничего не значат.

```python
from modbus import DeviceError, FakeMeter, read_registers

port = FakeMeter(address=1, registers=[2345, 1013, 65436])
for address, start in [(1, 0), (2, 0), (1, 100)]:
    try:
        print(address, start, read_registers(port, address, start, 1))
    except DeviceError as error:
        print(address, start, "->", error)
```

Молчание часто случайно — помеха, занятая линия. Поэтому запрос на **чтение** повторяют два-три раза и только потом сообщают об ошибке. Неудачу нельзя заменять нулём: ноль на экране выглядит как настоящее показание.

## Числа из регистров

Регистр — 16 битов без знака. Что в нём на самом деле, сказано в **карте регистров** из документации: знак, множитель, а иногда число занимает два регистра.

```python
import struct


def signed(value):
    return value - 0x10000 if value & 0x8000 else value


def to_float(high, low):
    return struct.unpack(">f", struct.pack(">HH", high, low))[0]


print(signed(65436) / 10)
registers = (0x41BB, 0x999A)
print(round(to_float(*registers), 2), to_float(*reversed(registers)))
```

Какой из двух регистров старший, производители решают по-разному. Второе число — результат неверного порядка: крошечное или огромное значение вместо 23,45. Проверяйте на величине, которую видно на экране прибора.

> [!TIP]
> Самая частая ошибка — номер регистра на единицу больше или меньше. В документации регистры часто нумеруют с 1 (или с 40001), а в кадре — с 0.

## Поток: байты приходят кусками

Порт не знает о кадрах. Одно чтение может вернуть половину кадра, полтора кадра или шум перед ним. Поэтому байты складывают в **буфер** и достают из него кадры, когда они набрались. Пусть кадр — `aa`, длина, данные, XOR данных:

```python
from functools import reduce
from operator import xor


class FrameReader:
    """Collects pieces of a stream and gives out complete frames."""

    def __init__(self):
        self.buffer = bytearray()

    def feed(self, piece):
        self.buffer += piece
        frames = []
        while True:
            start = self.buffer.find(0xAA)
            if start < 0:
                self.buffer.clear()               # only noise
                return frames
            del self.buffer[:start]               # drop the noise before the mark
            if len(self.buffer) < 2 or len(self.buffer) < self.buffer[1] + 3:
                return frames                     # wait for the rest
            size = self.buffer[1]
            data = bytes(self.buffer[2:2 + size])
            if reduce(xor, data, 0) == self.buffer[2 + size]:
                frames.append(data)
                del self.buffer[:size + 3]
            else:
                del self.buffer[0]                # a false mark: look further


reader = FrameReader()
for piece in ["00 17 aa", "02 10", "20 30 aa 01 05", "05 ff"]:
    print(piece.ljust(16), [f.hex(" ") for f in reader.feed(bytes.fromhex(piece))])
```

`bytearray` — изменяемый `bytes`: в него дописывают и из него удаляют.

## Настоящий порт

В стандартной библиотеке последовательного порта нет, ставят пакет **pyserial** (`pip install pyserial`, импортируют `serial`). Объект порта заменяет `FakeMeter`, остальная программа та же:

```python norun
import serial

from modbus import read_registers

with serial.Serial("COM3", 9600, parity=serial.PARITY_EVEN, timeout=0.5) as port:
    port.reset_input_buffer()              # forget what came before the request
    print(read_registers(port, 1, 0, 2))
```

Скорость, чётность и адрес должны совпасть с настройками прибора. Имя порта в Windows — `COM3`, в Linux — `/dev/ttyUSB0`. `timeout` в секундах: по его истечении `read` вернёт меньше байтов, чем просили. Этот фрагмент мы не запускали: для него нужен прибор.

> [!WARNING]
> Чтение безопасно, а **запись** в регистр может включить двигатель, сдвинуть ось или сбросить настройки. Начинайте с чтения. Запись пробуйте только зная точно, что это за регистр, и когда у механизма никого нет. Не повторяйте запись автоматически, если ответ не пришёл: команда могла уже выполниться.

```quiz
? Прибор не ответил. Что вернёт `port.read(3)` после таймаута?
+ меньше трёх байтов, возможно ни одного
- три нуля
- исключение всегда

? Что проверяют в ответе раньше всего?
+ длину и контрольную сумму
- значения регистров
- номер функции
> Пока сумма не сошлась, верить нельзя ни одному байту.

? Зачем нужен буфер при чтении потока?
+ одно чтение может вернуть часть кадра или несколько кадров
- чтобы читать быстрее
- чтобы хранить все данные за день

? Регистр 65535, а величина со знаком. Чему она равна?
= -1

? Почему нельзя автоматически повторять команду записи, если ответа нет?
+ прибор мог выполнить её, а потерялся только ответ
- прибор заблокируется
- повтор испортит контрольную сумму
```

## Практика

````task
id: py13-parse-response
title: Разобрать ответ
---
Напишите `parse(frame, address, count)`: она проверяет ответ Modbus RTU на запрос функции 3 и возвращает список чисел **со знаком**. Проверки — в таком порядке, каждая ошибка — `ValueError`:

1. кадр короче 5 байтов — `too short`;
2. не сошлась CRC — `bad crc`;
3. не тот адрес — `address N`, где N — адрес из кадра;
4. отказ (у функции стоит бит `0x80`) — `refused, code N`;
5. длина данных не равна `2 * count` — `wrong length`.

На вход подаются строки `адрес количество байты…`; напечатайте список или текст ошибки.
---file crc.py
def crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = crc >> 1 ^ 0xA001 if crc & 1 else crc >> 1
    return crc
---starter
import struct
import sys

from crc import crc16


def parse(frame, address, count):
    pass


for line in sys.stdin:
    address, count, data = line.split(maxsplit=2)
    print(parse(bytes.fromhex(data), int(address), int(count)))
---solution
import struct
import sys

from crc import crc16


def parse(frame, address, count):
    if len(frame) < 5:
        raise ValueError("too short")
    if crc16(frame[:-2]) != int.from_bytes(frame[-2:], "little"):
        raise ValueError("bad crc")
    if frame[0] != address:
        raise ValueError(f"address {frame[0]}")
    if frame[1] & 0x80:
        raise ValueError(f"refused, code {frame[2]}")
    data = frame[3:-2]
    if len(data) != 2 * count or frame[2] != 2 * count:
        raise ValueError("wrong length")
    return list(struct.unpack(f">{count}h", data))


for line in sys.stdin:
    address, count, data = line.split(maxsplit=2)
    try:
        print(parse(bytes.fromhex(data), int(address), int(count)))
    except ValueError as error:
        print(error)
---tests
stdin: 1 2 01 03 04 09 29 ff 9c 69 fe\n1 1 01 83 02 c0 f1\n1 1 02 03 02 00 05 3c 47\n
stdout:
[2345, -100]
refused, code 2
address 2
===
stdin: 1 2 01 03 02 00 07 f9 86\n1 1 01 03 02 00 07 00 00\n1 1 01 83\n
stdout:
wrong length
bad crc
too short
===
stdin: 17 3 11 03 06 00 00 ff ff 80 00 8d 51\n
stdout:
[0, -1, -32768]
---hint
Числа со знаком — код `h`: `struct.unpack(f">{count}h", frame[3:-2])`.
---hint
Проверки идут сверху вниз, каждая — `if …: raise ValueError(…)`; в цикле ошибку ловит `except ValueError as error`.
````

````task
id: py13-line-reader
title: Строки из кусков
---
Весы передают текст: строка вида `+12.5` и в конце `\r\n`. Но порт отдаёт байты кусками. Напишите класс `LineReader` с методом `feed(piece)`: он принимает `bytes` и возвращает список **законченных** строк (`str`, без `\r\n`); незаконченный хвост остаётся до следующего вызова. Пустые строки пропускайте.

Каждая строка ввода — кусок в шестнадцатеричной записи. Напечатайте, что вернул `feed` для каждого куска, а в конце — оставшийся хвост как `bytes`.
---starter
import sys


class LineReader:
    def __init__(self):
        self.buffer = b""

    def feed(self, piece):
        pass


reader = LineReader()
for line in sys.stdin:
    print(reader.feed(bytes.fromhex(line)))
print(reader.buffer)
---solution
import sys


class LineReader:
    def __init__(self):
        self.buffer = b""

    def feed(self, piece):
        *lines, self.buffer = (self.buffer + piece).split(b"\r\n")
        return [line.decode("ascii") for line in lines if line]


reader = LineReader()
for line in sys.stdin:
    print(reader.feed(bytes.fromhex(line)))
print(reader.buffer)
---tests
stdin: 2b 31 32\n2e 35 0d 0a 2b 37\n0d 0a\n
stdout:
[]
['+12.5']
['+7']
b''
===
stdin: 2b 31 0d\n0a 0d 0a 2d 33 0d 0a\n2b\n
stdout:
[]
['+1', '-3']
[]
b'+'
===
stdin: 2b 31 0d 0a 2b 32 0d 0a\n
stdout:
['+1', '+2']
b''
---hint
Сложите остаток с новым куском и разделите по `b"\r\n"`: последняя часть — незаконченная.
---hint
`*lines, tail = parts` кладёт в `tail` последний элемент, а в `lines` — все остальные.
````
