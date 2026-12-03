---
id: encodings
title: Кодировки и двоичные файлы
summary: Файл хранит байты, текст — результат декодирования; одна строка в UTF-8 и cp1251; UnicodeDecodeError и «кракозябры»; errors="replace"; BOM и utf-8-sig; режим "rb" и bytes; размер файла в байтах; переводы строк \n и \r\n и newline.
---

## Файл — это байты

На диске файл — последовательность **байтов**. Текстом он становится, когда байты **декодируют** по кодировке (урок 4.7). Если записать одной кодировкой, а прочитать другой, получится мусор или ошибка.

Посмотрим на байты напрямую — режим `"rb"` (чтение двоичных данных) возвращает `bytes`, а не `str`:

```python
with open("hello.txt", "w", encoding="utf-8") as f:
    f.write("Привет, мир")
with open("hello.txt", "rb") as f:
    data = f.read()
print(type(data).__name__, len(data))
print(data)
print(data.decode("utf-8"))
```

11 символов заняли 20 байтов: кириллица в UTF-8 — по 2 байта, пробел и запятая — по одному.

## Другая кодировка

Старые программы Windows сохраняют русский текст в кодировке **cp1251** — по байту на букву. Тот же текст — другие байты:

```python
text = "Привет"
print(text.encode("utf-8"))
print(text.encode("cp1251"))
print(text.encode("utf-8").decode("cp1251"))
```

Последняя строка — классические «кракозябры»: байты UTF-8 прочитаны как cp1251. Если кодировка файла неизвестна, её угадывают по таким признакам — и потом открывают файл с правильной.

Обратная ошибка — читать байты cp1251 как UTF-8 — обычно даёт исключение: не всякая последовательность байтов допустима в UTF-8.

```python error="UnicodeDecodeError"
with open("old.txt", "w", encoding="cp1251") as f:
    f.write("Привет")
with open("old.txt", encoding="utf-8") as f:
    print(f.read())
```

## Если кодировка не важна

Параметр `errors` говорит, что делать с недопустимыми байтами: `"replace"` заменяет их знаком `�`, `"ignore"` — пропускает. Так можно хотя бы прочитать латиницу и цифры в файле неизвестной кодировки:

```python
with open("mixed.txt", "w", encoding="cp1251") as f:
    f.write("id=42; name=Иван")
with open("mixed.txt", encoding="utf-8", errors="replace") as f:
    text = f.read()
print(text)
print(text.split(";")[0])
```

## BOM

Некоторые программы (например, Блокнот Windows раньше и Excel при «сохранить как CSV UTF-8») ставят в начало файла метку **BOM** — три байта `EF BB BF`. Прочитанная как `utf-8`, она превращается в невидимый символ `﻿` в начале первой строки — и сравнение `line == "id"` вдруг не срабатывает. Кодировка `"utf-8-sig"` убирает метку при чтении:

```python
with open("bom.txt", "w", encoding="utf-8-sig") as f:
    f.write("id,name\n")
with open("bom.txt", "rb") as f:
    print(f.read()[:5])
with open("bom.txt", encoding="utf-8") as f:
    print(repr(f.readline()))
with open("bom.txt", encoding="utf-8-sig") as f:
    print(repr(f.readline()))
```

## Двоичные данные

Режимы `"rb"` и `"wb"` работают с байтами — так читают и пишут картинки, архивы, любые нетекстовые данные. `bytes` похож на строку, но его элементы — числа от 0 до 255:

```python
signature = bytes([0x89, 0x50, 0x4E, 0x47])
with open("sample.bin", "wb") as f:
    f.write(signature + b"\x00\x01\x02")
with open("sample.bin", "rb") as f:
    data = f.read()
print(data, len(data))
print(data[0], data[1:4], data[1:4].decode("ascii"))
print(data.hex(" "))
```

Первые байты файла часто говорят о его формате: PNG-картинки начинаются с `89 50 4E 47` («‰PNG»).

## Переводы строк

В Windows конец строки в текстовых файлах исторически — два символа `\r\n`, в Linux и macOS — один `\n`. При чтении в текстовом режиме Python превращает любой из них в `\n`, а при записи пишет принятый в системе. Параметр `newline=""` отключает это преобразование — так требует модуль `csv` (урок 9.5).

```python
with open("crlf.txt", "wb") as f:
    f.write(b"one\r\ntwo\r\n")
with open("crlf.txt", encoding="utf-8") as f:
    print(repr(f.read()))
with open("crlf.txt", encoding="utf-8", newline="") as f:
    print(repr(f.read()))
```

```quiz
? Сколько байтов займёт в UTF-8 строка "Да"?
= 4

? Что вернёт чтение в режиме "rb"?
+ bytes
- str
- список строк

? Что делает кодировка "utf-8-sig" при чтении?
+ убирает метку BOM в начале файла
- читает файл быстрее
- подписывает файл

? Что получится, если байты UTF-8 прочитать как cp1251?
+ «кракозябры» — неверные символы
- исключение всегда
- тот же текст
```

## Практика

````task
id: py9-detect-encoding
title: Угадать кодировку
---
Программа уже создаёт три файла с одним и тем же текстом в разных кодировках. Для каждого файла определите кодировку: попробуйте прочитать его по очереди как `utf-8`, затем `cp1251`; первая, при которой нет `UnicodeDecodeError` **и** текст содержит слово `Привет`, — ответ. Напечатайте `имя: кодировка, N bytes` (или `unknown`).
---starter
samples = {"a.txt": "utf-8", "b.txt": "cp1251", "c.txt": "koi8_r"}
for name, enc in samples.items():
    with open(name, "w", encoding=enc) as f:
        f.write("Привет, мир!")
---solution
samples = {"a.txt": "utf-8", "b.txt": "cp1251", "c.txt": "koi8_r"}
for name, enc in samples.items():
    with open(name, "w", encoding=enc) as f:
        f.write("Привет, мир!")

for name in samples:
    with open(name, "rb") as f:
        size = len(f.read())
    found = "unknown"
    for enc in ["utf-8", "cp1251"]:
        try:
            with open(name, encoding=enc) as f:
                text = f.read()
        except UnicodeDecodeError:
            continue
        if "Привет" in text:
            found = enc
            break
    print(f"{name}: {found}, {size} bytes")
---tests
stdout:
a.txt: utf-8, 21 bytes
b.txt: cp1251, 12 bytes
c.txt: unknown, 12 bytes
---hint
Байты KOI8-R читаются как cp1251 без ошибки, но дают другие буквы — поэтому кроме отсутствия ошибки проверяйте и смысл текста.
````

````task
id: py9-hexdump
title: Шестнадцатеричный дамп
---
Напишите программу, которая записывает в файл `data.bin` байты строки `"Hi, Python! Байты."` в UTF-8, а потом печатает «дамп» файла: по 8 байтов в строке — смещение (4 шестнадцатеричные цифры), байты через пробел (по две цифры), и справа — символы ASCII для печатаемых байтов 32–126 и `.` для остальных.
---starter
with open("data.bin", "wb") as f:
    f.write("Hi, Python! Байты.".encode("utf-8"))
---solution
with open("data.bin", "wb") as f:
    f.write("Hi, Python! Байты.".encode("utf-8"))

with open("data.bin", "rb") as f:
    data = f.read()
for offset in range(0, len(data), 8):
    chunk = data[offset:offset + 8]
    hex_part = " ".join(f"{b:02x}" for b in chunk)
    text_part = "".join(chr(b) if 32 <= b <= 126 else "." for b in chunk)
    print(f"{offset:04x}  {hex_part:<23}  {text_part}")
---tests
stdout:
0000  48 69 2c 20 50 79 74 68  Hi, Pyth
0008  6f 6e 21 20 d0 91 d0 b0  on! ....
0010  d0 b9 d1 82 d1 8b 2e     .......
---hint
Элемент `bytes` — число: `f"{b:02x}"` даёт две шестнадцатеричные цифры. Ширина `:<23` выравнивает неполную последнюю строку (8 байтов по 2 цифры и 7 пробелов).
````
