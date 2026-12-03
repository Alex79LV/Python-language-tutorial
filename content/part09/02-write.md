---
id: files-write
title: Запись файлов
summary: Режимы open — "r", "w", "a", "x"; write не добавляет перевод строки; print(file=f); writelines; запись затирает файл; дозапись в конец; режим "x" — только новый файл и FileExistsError; сохранение и загрузка данных программы; запись во временный файл и замена.
---

## Режимы

Второй аргумент `open` — **режим**:

| Режим | Что делает | Если файла нет | Если файл есть |
|---|---|---|---|
| `"r"` | чтение (по умолчанию) | `FileNotFoundError` | читает |
| `"w"` | запись | создаёт | **стирает** содержимое и пишет заново |
| `"a"` | дозапись в конец | создаёт | дописывает после имеющегося |
| `"x"` | создание | создаёт | `FileExistsError` |

## write и print

`f.write(строка)` записывает строку как есть — **без** перевода строки в конце; `\n` добавляют сами. Возвращает число записанных символов. `print(..., file=f)` печатает в файл так же, как на экран, с пробелами и переводом строки:

```python
with open("report.txt", "w", encoding="utf-8") as f:
    f.write("Report\n")
    f.write("======\n")
    for name, score in [("Ann", 85), ("Ben", 92)]:
        print(f"{name:5}{score:4}", file=f)

with open("report.txt", encoding="utf-8") as f:
    print(f.read(), end="")
```

Записанное видно сразу после выхода из `with`: файл закрыт, все данные сброшены на диск. До закрытия часть данных может ещё лежать в памяти — ещё одна причина писать через `with`.

## "w" стирает

Открытие в режиме `"w"` **сразу** очищает файл — даже если потом ничего не записать. Частая ошибка — открыть на запись файл, который хотели прочитать:

```python
with open("notes.txt", "w", encoding="utf-8") as f:
    f.write("important data\n")
with open("notes.txt", "w", encoding="utf-8") as f:
    pass
with open("notes.txt", encoding="utf-8") as f:
    print(repr(f.read()))
```

## Дозапись

Режим `"a"` добавляет в конец, не трогая имеющееся. Так ведут журналы:

```python
for event in ["start", "load data", "stop"]:
    with open("app.log", "a", encoding="utf-8") as log:
        log.write(event + "\n")

with open("app.log", encoding="utf-8") as log:
    print(log.read().splitlines())
```

## Только новый файл

Режим `"x"` защищает от случайной перезаписи: если файл уже есть, будет `FileExistsError`.

```python
for attempt in [1, 2]:
    try:
        with open("unique.txt", "x", encoding="utf-8") as f:
            f.write("created once\n")
        print("attempt", attempt, "created the file")
    except FileExistsError:
        print("attempt", attempt, "file already exists")
```

## Сохранить и загрузить

Данные программы — например, словарь — сохраняют в простом текстовом формате и при следующем запуске загружают обратно. Числа при этом превращаются в строки и обратно:

```python
inventory = {"apple": 12, "pear": 0, "plum": 7}

with open("inventory.txt", "w", encoding="utf-8") as f:
    for item, qty in inventory.items():
        f.write(f"{item}={qty}\n")

loaded = {}
with open("inventory.txt", encoding="utf-8") as f:
    for line in f:
        item, qty = line.rstrip("\n").split("=")
        loaded[item] = int(qty)
print(loaded == inventory, loaded)
```

Для сложных данных (вложенные списки и словари) такой самодельный формат неудобен — их сохраняют в JSON (урок 9.6), таблицы — в CSV (урок 9.5).

`writelines(список)` пишет строки подряд, тоже без добавления `\n`:

```python
lines = ["one\n", "two\n", "three\n"]
with open("numbers.txt", "w", encoding="utf-8") as f:
    f.writelines(lines)
with open("numbers.txt", encoding="utf-8") as f:
    print(len(f.readlines()))
```

```quiz
? Что произойдёт при `open("data.txt", "w")`, если файл существует?
+ его содержимое будет стёрто
- данные допишутся в конец
- FileExistsError

? Добавляет ли `f.write("abc")` перевод строки?
+ нет
- да

? Каким режимом дописывать журнал, не теряя старых записей?
= a

? Как напечатать в файл, а не на экран?
+ print(..., file=f)
- print(f, ...)
- f.print(...)
```

## Практика

````task
id: py9-filter-file
title: Фильтр строк
---
В файле `orders.txt` — заказы `номер сумма статус`. Запишите в файл `paid.txt` только оплаченные (`paid`) заказы в формате `номер;сумма` и в конец — строку `total;СУММА` (две цифры после точки). Потом прочитайте `paid.txt` и напечатайте его содержимое.
---file orders.txt
A101 25.50 paid
A102 13.00 pending
A103 7.25 paid
A104 99.99 cancelled
A105 40.00 paid
---starter
with open("orders.txt", encoding="utf-8") as src:
    pass
---solution
total = 0.0
with open("orders.txt", encoding="utf-8") as src, open("paid.txt", "w", encoding="utf-8") as dst:
    for line in src:
        number, amount, status = line.split()
        if status == "paid":
            dst.write(f"{number};{amount}\n")
            total += float(amount)
    dst.write(f"total;{total:.2f}\n")

with open("paid.txt", encoding="utf-8") as f:
    print(f.read(), end="")
---tests
stdout:
A101;25.50
A103;7.25
A105;40.00
total;72.75
---rules
require /\.write\(/ Write the result into the file.
---hint
В одном `with` можно открыть сразу два файла через запятую: источник на чтение, результат на запись.
````

````task
id: py9-counter-file
title: Счётчик запусков
---
Программа должна считать свои «запуски» в файле `runs.txt`: прочитать число (если файла нет — 0), увеличить на 1 и записать обратно. Сымитируйте 3 запуска циклом: на каждом шаге напечатайте `run N`. В конце напечатайте содержимое файла.
---starter
for _ in range(3):
    pass
---solution
for _ in range(3):
    try:
        with open("runs.txt", encoding="utf-8") as f:
            count = int(f.read())
    except FileNotFoundError:
        count = 0
    count += 1
    with open("runs.txt", "w", encoding="utf-8") as f:
        f.write(str(count))
    print("run", count)

with open("runs.txt", encoding="utf-8") as f:
    print("file:", f.read())
---tests
stdout:
run 1
run 2
run 3
file: 3
---rules
require /FileNotFoundError/ Handle the first run when the file does not exist yet.
---hint
`write` принимает только строку: число переведите через `str(count)`.
````
