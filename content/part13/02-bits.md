---
id: bits-crc
title: Биты и контрольные суммы
summary: Двоичная запись и маски; операции &, |, ^, ~ и сдвиги; слово состояния прибора и IntFlag; упаковка нескольких полей в одно число; сумма XOR и CRC — как обнаруживают испорченный пакет; CRC-16 Modbus и zlib.crc32.
---

## Слово состояния

Станку не нужен целый байт, чтобы сказать «дверь открыта»: хватит одного **бита** — 0 или 1. Поэтому состояния складывают в одно число, и в документации пишут: «бит 0 — готов, бит 1 — работа, бит 3 — авария». Биты нумеруют **справа**, с нуля; бит `n` весит `2 ** n`.

```python
status = 0b1001                    # the same number as 9
print(status, bin(status), f"{status:08b}")
for n in range(4):
    print("bit", n, "is", status >> n & 1)
```

`0b` начинает двоичную запись, формат `08b` печатает восемь двоичных цифр с ведущими нулями.

## Операции с битами

| Операция | Название | Что делает с каждым битом |
|---|---|---|
| `a & b` | И | 1, если **оба** бита 1 |
| `a \| b` | ИЛИ | 1, если **хотя бы один** 1 |
| `a ^ b` | исключающее ИЛИ (XOR) | 1, если биты **разные** |
| `a << n` | сдвиг влево | умножить на `2 ** n` |
| `a >> n` | сдвиг вправо | разделить нацело на `2 ** n` |
| `~a` | НЕ | перевернуть все; у Python это `-a - 1` |

Число, в котором стоит только нужный бит, называют **маской**. Маской бит проверяют, включают, выключают и переключают:

```python
READY, RUNNING, DOOR, ALARM = 1 << 0, 1 << 1, 1 << 2, 1 << 3

status = READY | ALARM
print("alarm:", bool(status & ALARM), " door:", bool(status & DOOR))
status |= RUNNING                  # switch on
status &= ~ALARM                   # switch off
status ^= DOOR                     # flip
print(f"{status:04b}")
```

> [!WARNING]
> У `&` и `|` приоритет **выше**, чем у `==`, — не так, как в Си: `status & 4 == 4` в Python означает `(status & 4) == 4`. Но у `+` и `-` он ещё выше: `1 << 2 + 1` — это `1 << 3`. Ставьте скобки, чтобы не вспоминать.

Числа Python не ограничены длиной, поэтому `~5` — это −6, а не «255 − 5». Если нужен результат в одном байте, его обрезают маской: `~5 & 0xFF`.

```python
print(~5, ~5 & 0xFF, -1 & 0xFFFF)
```

## IntFlag: имена вместо номеров

Класс `IntFlag` из модуля `enum` даёт битам имена. Числом он быть не перестаёт, а перебор возвращает включённые флаги:

```python
from enum import IntFlag


class Status(IntFlag):
    READY = 1
    RUNNING = 2
    DOOR_OPEN = 4
    ALARM = 8


status = Status(0b1101)
print([flag.name for flag in status])
print(Status.ALARM in status, Status.RUNNING in status, int(status))
```

## Несколько полей в одном числе

В одном слове может лежать и число из нескольких битов: например, биты 0–3 — режим, биты 4–9 — номер инструмента. Поле достают сдвигом и маской, а складывают сдвигом и `|`:

```python
def pack(mode, tool):
    return tool << 4 | mode


def unpack(word):
    return word & 0b1111, word >> 4 & 0b111111


word = pack(mode=5, tool=37)
print(word, f"{word:010b}", unpack(word))
```

## Зачем нужна контрольная сумма

Рядом с двигателем на проводе бывают помехи, и байт может прийти другим. Чтобы заметить это, отправитель считает по данным ещё одно число — **контрольную сумму** — и дописывает его в конец. Получатель считает сам и сравнивает.

Самая простая — XOR всех байтов:

```python
from functools import reduce
from operator import xor


def checksum(data):
    return reduce(xor, data, 0)


good = bytes([0x10, 0x25, 0x07])
one_bit = bytes([0x10, 0x24, 0x07])
swapped = bytes([0x25, 0x10, 0x07])
print([hex(checksum(d)) for d in (good, one_bit, swapped)])
```

Ошибку в одном бите она замечает, а перестановку байтов — нет: сумма та же. Поэтому в серьёзных протоколах берут **CRC** — остаток от особого «деления» битов: он зависит и от места каждого бита.

## CRC-16 Modbus

У CRC много вариантов: длина, начальное значение, «многочлен» и направление сдвига берут из документации прибора. Вариант протокола Modbus:

```python
def crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 1:
                crc = crc >> 1 ^ 0xA001
            else:
                crc >>= 1
    return crc


print(hex(crc16(b"123456789")))
request = bytes.fromhex("01 03 00 00 00 0a")
print((request + crc16(request).to_bytes(2, "little")).hex(" "))
```

Первая строка — способ проверить себя: для каждого варианта CRC опубликован ответ на строку `123456789`, у Modbus это `0x4b37`. Не совпало — вариант не тот. В конец пакета Modbus RTU сумма ставится **младшим байтом вперёд**, хотя остальные числа в нём — старшим.

Для файлов и архивов обычно берут CRC-32, она есть в готовом виде:

```python
import zlib

print(hex(zlib.crc32(b"123456789")))
```

> [!NOTE]
> Контрольная сумма ловит **случайные** ошибки. От намеренной подделки она не защищает: пересчитать её может кто угодно. Для этого есть криптографические функции из `hashlib` и `hmac`.

```quiz
? Чему равно `0b1100 & 0b1010`?
+ 0b1000
- 0b1110
- 0b0110
> Единица остаётся только там, где она есть в обоих числах.

? Как выключить бит с маской `M` в числе `s`?
+ s &= ~M
- s |= ~M
- s ^= M
> XOR переключает: если бит был выключен, он включится.

? Чему равно `1 << 5`?
= 32

? Чем CRC лучше простого XOR всех байтов?
+ замечает и перестановку байтов
- считается быстрее
- исправляет ошибку

? Вы написали CRC. Как убедиться, что вариант верный?
+ сравнить с опубликованным ответом для строки 123456789 или с примером пакета из документации
- проверить, что она не равна нулю
- запустить дважды
```

## Практика

````task
id: py13-alarms
title: Расшифровать аварии
---
Привод отдаёт слово состояния из 16 битов. Бит 0 — `ready`, бит 1 — `enabled`, бит 3 — `fault`, биты 8–11 — номер ошибки (имеет смысл только при `fault`).

На вход подаются слова в шестнадцатеричной записи, по одному в строке. Для каждого напечатайте слово четырьмя шестнадцатеричными цифрами, затем через двоеточие включённые признаки по порядку битов; при `fault` допишите к нему номер: `fault 5`. Если не включено ничего — `idle`.
---starter
import sys

for line in sys.stdin:
    word = int(line, 16)
---solution
import sys

NAMES = {0: "ready", 1: "enabled", 3: "fault"}

for line in sys.stdin:
    word = int(line, 16)
    parts = [name for bit, name in NAMES.items() if word >> bit & 1]
    if word & 1 << 3:
        parts[-1] += f" {word >> 8 & 0xF}"
    print(f"{word:04x}: {', '.join(parts) or 'idle'}")
---tests
stdin: 0001\n0003\n0508\n
stdout:
0001: ready
0003: ready, enabled
0508: fault 5
===
stdin: 0000\n0f00\nffff\n
stdout:
0000: idle
0f00: idle
ffff: ready, enabled, fault 15
===
stdin: 0009\n8004\n
stdout:
0009: ready, fault 0
8004: idle
---hint
Бит `n`: `word >> n & 1`. Поле из четырёх битов с номера 8: `word >> 8 & 0xF`.
---hint
`f"{word:04x}"` печатает четыре шестнадцатеричные цифры с нулями впереди.
````

````task
id: py13-crc-check
title: Проверить пакеты
---
На вход подаются пакеты Modbus RTU в шестнадцатеричной записи. Последние два байта — CRC-16, младший байт первым. Для каждого напечатайте `ok` или, если сумма не сошлась, `bad: got XXXX, expected YYYY`, где `got` — сумма из пакета, `expected` — посчитанная, четырьмя шестнадцатеричными цифрами. Пакет короче 4 байтов — `too short`.
---starter
import sys


def crc16(data):
    pass


for line in sys.stdin:
    frame = bytes.fromhex(line)
---solution
import sys


def crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 1:
                crc = crc >> 1 ^ 0xA001
            else:
                crc >>= 1
    return crc


for line in sys.stdin:
    frame = bytes.fromhex(line)
    if len(frame) < 4:
        print("too short")
        continue
    got = int.from_bytes(frame[-2:], "little")
    expected = crc16(frame[:-2])
    print("ok" if got == expected else f"bad: got {got:04x}, expected {expected:04x}")
---tests
stdin: 01 03 00 00 00 0a c5 cd\n01 03 00 00 00 0b c5 cd\n
stdout:
ok
bad: got cdc5, expected 0d04
===
stdin: 01 03\n01 03 00 00 00 0a cd c5\n
stdout:
too short
bad: got c5cd, expected cdc5
===
stdin: ff ff 01 b0\n
stdout:
bad: got b001, expected 0000
---hint
Данные — `frame[:-2]`, сумма из пакета — `int.from_bytes(frame[-2:], "little")`.
````
