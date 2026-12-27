---
id: struct-bytes
title: Байты и числа — struct
summary: Приборы и двоичные файлы передают числа байтами; порядок байтов big и little; int.from_bytes и to_bytes; struct.pack и unpack, коды формата, знак перед форматом; отрицательные и дробные; заголовок и записи файла, iter_unpack; ошибки размера и порядка.
---

## Число в байтах

Датчик, привод, контроллер и двоичный файл станка не пишут `23.45` буквами: они передают несколько **байтов**. Байт — число от 0 до 255 (урок 9.3). Числу побольше нужно два байта или четыре, и его раскладывают на части:

```python
value = 1000
print(value // 256, value % 256)          # the high byte and the low byte
print(3 * 256 + 232)
print(hex(value), bytes([3, 232]).hex(" "))
```

В шестнадцатеричной записи (`0x`, цифры `0–9` и `a–f`) один байт — всегда две цифры, поэтому байты принято показывать так: `1000` — это `0x3e8`, байты `03` и `e8`.

`bytes.hex(" ")` превращает байты в такую запись, а `bytes.fromhex("03 e8")` — обратно. Через `fromhex` удобно вставлять в программу байты из документации или из программы-терминала.

## Порядок байтов

Два байта можно передать в любом порядке, и устройства делают по-разному:

- **big-endian** — старший байт первым: `03 e8`. Так пишут числа люди; так принято в сетевых протоколах и в Modbus.
- **little-endian** — младший первым: `e8 03`. Так хранят числа в памяти процессоры ПК и большинства микроконтроллеров, поэтому так же устроены многие файлы.

```python
raw = bytes.fromhex("03 e8")
print(int.from_bytes(raw, "big"))
print(int.from_bytes(raw, "little"))
print((1000).to_bytes(2, "big").hex(" "), "|", (1000).to_bytes(2, "little").hex(" "))
```

Ошибка в порядке не вызывает исключения: просто вместо 1000 получается 59395. Если показания нелепо велики — первым делом поменяйте порядок байтов.

## struct: несколько чисел сразу

Обычно в пакете несколько чисел подряд. Модуль **`struct`** разбирает их по строке **формата**: каждая буква — одно поле.

```python
import struct

packet = bytes.fromhex("07 03 e8 ff 9c")
number, pressure, temperature = struct.unpack(">BHh", packet)
print(number, pressure, temperature)
print(struct.pack(">BHh", 7, 1000, -100).hex(" "))
```

`unpack` всегда возвращает **кортеж**, даже если поле одно: пишут `(value,) = struct.unpack(">H", raw)` или `struct.unpack(">H", raw)[0]`.

| Код | Байтов | Что это | Диапазон |
|---|---|---|---|
| `B` / `b` | 1 | целое без знака / со знаком | 0…255 / −128…127 |
| `H` / `h` | 2 | целое без знака / со знаком | 0…65535 / −32768…32767 |
| `I` / `i` | 4 | целое без знака / со знаком | 0…4 294 967 295 / около ±2,1 млрд |
| `Q` / `q` | 8 | целое без знака / со знаком | |
| `f` / `d` | 4 / 8 | дробное `float` / `double` | |
| `4s` | 4 | четыре байта как `bytes` | |
| `x` | 1 | пропустить байт | |

Число перед буквой — повтор: `3H` — три поля `H`. Исключение — `s`: `4s` это **одно** поле из четырёх байтов.

> [!WARNING]
> Первый знак формата задаёт порядок: `>` — big-endian, `<` — little-endian. **Пишите его всегда.** Без него `struct` берёт порядок и выравнивание своего процессора и может вставить между полями пустые байты, которых в пакете нет.

```python
import struct

print(struct.calcsize("<BI"), struct.calcsize("BI"))
```

`calcsize` возвращает размер в байтах: пять со знаком `<` и восемь без него — три лишних байта выравнивания.

## Знак и дробная часть

Одни и те же байты `ff 9c` — это 65436 для `H` и −100 для `h`. Температура 65436 градусов на морозе — признак перепутанного знака.

Дробные числа многие приборы передают **целыми с множителем**: 23,45 °C — это 2345, «сотые доли градуса». Множитель указан в документации, в пакете его нет. Другие передают `float` в четырёх байтах:

```python
import struct

raw = bytes.fromhex("09 29")
print(struct.unpack(">h", raw)[0] / 100)
print(struct.unpack(">f", bytes.fromhex("41 bb 99 9a"))[0])
print(round(struct.unpack(">f", bytes.fromhex("41 bb 99 9a"))[0], 2))
```

В четырёх байтах помещается около семи верных цифр, поэтому `23.45` возвращается с «хвостом» — его убирают округлением при печати.

## Двоичный файл

Файл с записями одинаковой длины обычно начинается с **заголовка**: несколько байтов-метка («это мой формат»), затем версия или число записей. Запишем такой файл и прочитаем:

```python
import struct

HEADER = struct.Struct("<4sH")            # the mark and the number of records
RECORD = struct.Struct("<Ih")             # seconds and hundredths of a degree

rows = [(0, 2345), (60, 2351), (120, -40)]
with open("log.bin", "wb") as f:
    f.write(HEADER.pack(b"TLOG", len(rows)))
    for seconds, value in rows:
        f.write(RECORD.pack(seconds, value))

with open("log.bin", "rb") as f:
    mark, count = HEADER.unpack(f.read(HEADER.size))
    if mark != b"TLOG":
        raise ValueError("this is not a temperature log")
    body = f.read(count * RECORD.size)
print(count, "records,", len(body), "bytes")
for seconds, value in RECORD.iter_unpack(body):
    print(f"{seconds:4} s {value / 100:7.2f}")
```

- `struct.Struct(формат)` — формат, разобранный один раз; его `size` избавляет от чисел 6 и 4 в тексте программы.
- `iter_unpack` перебирает записи подряд.
- Метку проверяют **до** разбора: иначе чужой файл превратится в «показания».

## Если размер не сходится

`unpack` требует ровно столько байтов, сколько описано форматом:

```python error="error"
import struct

print(struct.unpack(">HH", bytes.fromhex("03 e8 00")))
```

Такая ошибка (`struct.error`) — хороший признак: лучше остановиться, чем показать неверное число. Оборванный файл или неполный пакет — обычное дело, поэтому длину проверяют заранее.

```quiz
? Какой байт идёт первым в little-endian?
+ младший
- старший
- зависит от числа

? Сколько байтов описывает формат `">BHh"`?
= 5
> B — 1, H — 2, h — 2.

? Что вернёт `struct.unpack(">H", raw)`?
+ кортеж из одного числа
- число
- список

? Прибор показал −1 °C, а программа — 65535. В чём ошибка?
+ взят код H вместо h
- перепутан порядок байтов
- не тот множитель
> Байты ff ff без знака — 65535, со знаком — минус 1.

? Зачем писать `<` или `>` в начале формата?
+ чтобы порядок байтов не зависел от компьютера и не добавлялись байты выравнивания
- без знака формат не работает
- так быстрее
```

## Практика

````task
id: py13-decode-frame
title: Пакет датчика
---
Датчик присылает пакет из 9 байтов, порядок **little-endian**: время в секундах (4 байта без знака), температура в сотых долях градуса (2 байта **со знаком**), давление в десятых долях кПа (2 байта без знака), номер датчика (1 байт).

На вход подаются строки с байтами в шестнадцатеричной записи. Для каждой напечатайте `sensor N: t=… s, T.TT C, P.P kPa`; если байтов не девять — `bad length: N`.
---starter
import struct
import sys

for line in sys.stdin:
    data = bytes.fromhex(line)
---solution
import struct
import sys

FRAME = struct.Struct("<IhHB")

for line in sys.stdin:
    data = bytes.fromhex(line)
    if len(data) != FRAME.size:
        print("bad length:", len(data))
        continue
    seconds, temperature, pressure, sensor = FRAME.unpack(data)
    print(f"sensor {sensor}: t={seconds} s, {temperature / 100:.2f} C, {pressure / 10:.1f} kPa")
---tests
stdin: 3c 00 00 00 29 09 f5 03 01\n78 00 00 00 9c ff f0 03 02\n
stdout:
sensor 1: t=60 s, 23.45 C, 101.3 kPa
sensor 2: t=120 s, -1.00 C, 100.8 kPa
===
stdin: 01 02 03\nff ff ff ff 00 80 ff ff ff\n
stdout:
bad length: 3
sensor 255: t=4294967295 s, -327.68 C, 6553.5 kPa
===
stdin: 00 00 00 00 ff ff 00 00 00\n
stdout:
sensor 0: t=0 s, -0.01 C, 0.0 kPa
---hint
Формат: `I` — 4 байта без знака, `h` — 2 со знаком, `H` — 2 без знака, `B` — 1. Впереди `<`.
---hint
Длину сравните с `struct.calcsize(...)` до вызова `unpack`.
````

````task
id: py13-binary-log
title: Оборванный журнал
---
Программа уже создаёт файл `press.bin`: метка `PRES` (4 байта), затем записи `<HB` — усилие в кН и признак брака (0 или 1). Станок выключили во время записи, и последняя запись может быть **неполной**.

Напишите `read_log(name)`: проверьте метку (не та — `ValueError("not a press log")`), прочитайте все **полные** записи и верните пару: список записей и число лишних байтов в конце. Напечатайте число записей, наибольшее усилие, число бракованных и лишние байты; затем проверьте функцию на файле `other.bin`.
---starter
import struct

with open("press.bin", "wb") as f:
    f.write(b"PRES")
    for force, bad in [(410, 0), (655, 1), (398, 0), (702, 1), (405, 0)]:
        f.write(struct.pack("<HB", force, bad))
    f.write(b"\x99\x01")
with open("other.bin", "wb") as f:
    f.write(b"\x89PNG....")


def read_log(name):
    pass
---solution
import struct

with open("press.bin", "wb") as f:
    f.write(b"PRES")
    for force, bad in [(410, 0), (655, 1), (398, 0), (702, 1), (405, 0)]:
        f.write(struct.pack("<HB", force, bad))
    f.write(b"\x99\x01")
with open("other.bin", "wb") as f:
    f.write(b"\x89PNG....")

RECORD = struct.Struct("<HB")


def read_log(name):
    with open(name, "rb") as f:
        if f.read(4) != b"PRES":
            raise ValueError("not a press log")
        body = f.read()
    tail = len(body) % RECORD.size
    full = body[:len(body) - tail]
    return list(RECORD.iter_unpack(full)), tail


records, tail = read_log("press.bin")
print("records:", len(records))
print("max force:", max(force for force, _ in records))
print("rejected:", sum(bad for _, bad in records))
print("extra bytes:", tail)
try:
    read_log("other.bin")
except ValueError as error:
    print("error:", error)
---tests
stdout:
records: 5
max force: 702
rejected: 2
extra bytes: 2
error: not a press log
---hint
Число лишних байтов — остаток от деления длины данных на размер записи (3 байта).
---hint
`iter_unpack` требует длину, кратную размеру записи: сначала отрежьте хвост срезом.
````
