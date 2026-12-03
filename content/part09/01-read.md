---
id: files-read
title: Чтение файлов
summary: Файл — данные на диске; open с encoding="utf-8"; with закрывает файл сам; read, readline, readlines и перебор строк; перевод строки в конце и strip; FileNotFoundError; разбор файла с данными построчно; относительные пути.
---

## Файл и open

Программа хранит данные в памяти, пока работает; чтобы они пережили её завершение, их записывают в **файл**. Текстовый файл — последовательность строк.

В этом уроке есть файл `scores.txt` — он виден ниже и лежит рядом с программой. Откроем его и прочитаем целиком:

```file scores.txt
Ann 85
Ben 92
Cid 78
Dan 92
```

```python
with open("scores.txt", encoding="utf-8") as f:
    text = f.read()
print(repr(text))
print(text.count("\n"), "lines")
```

- `open(имя, encoding=...)` открывает файл и возвращает **файловый объект**; по умолчанию — для чтения.
- `encoding="utf-8"` — кодировка, в которой записан текст (урок 4.7). Пишите её **всегда**: без неё Python 3.14 на Windows возьмёт кодировку системы, и русский текст прочитается неверно.
- `with … as f:` связывает файл с именем `f` и **сам закрывает** его, когда блок закончился — даже если внутри случилась ошибка. Схема — [with](#/flow/with).

## Строка за строкой

Файловый объект можно перебирать в `for` — он выдаёт строки по одной. Это экономно: файл не читается в память целиком, поэтому так обрабатывают даже огромные файлы.

```python
with open("scores.txt", encoding="utf-8") as f:
    for line in f:
        print(repr(line))
```

Каждая строка оканчивается переводом строки `\n` (кроме, возможно, последней). Если печатать её как есть, `print` добавит свой перевод — получатся пустые строки между ними. Поэтому строку сначала очищают `strip()` или `rstrip("\n")`:

```python
with open("scores.txt", encoding="utf-8") as f:
    for line in f:
        name, score = line.split()
        print(f"{name:5}{int(score):4}")
```

`split()` без аргумента сам отбрасывает `\n` вместе с пробелами (урок 4.5).

## read, readline, readlines

| Метод | Что возвращает |
|---|---|
| `f.read()` | весь оставшийся текст одной строкой |
| `f.readline()` | следующую строку (с `\n`); в конце файла — пустую строку `""` |
| `f.readlines()` | список всех строк (с `\n`) |

```python
with open("scores.txt", encoding="utf-8") as f:
    first = f.readline()
    rest = f.readlines()
print(repr(first))
print(rest)

with open("scores.txt", encoding="utf-8") as f:
    lines = f.read().splitlines()
print(lines)
```

Файл читается **последовательно**: после `readline` следующий вызов продолжает с того места, где остановился предыдущий. `read().splitlines()` — удобный способ получить список строк **без** `\n`.

## Обработка данных из файла

Типичная задача — прочитать записи, посчитать итоги:

```python
best_score = -1
best = []
total = 0
count = 0
with open("scores.txt", encoding="utf-8") as f:
    for line in f:
        name, score = line.split()
        score = int(score)
        total += score
        count += 1
        if score > best_score:
            best_score, best = score, [name]
        elif score == best_score:
            best.append(name)
print("average:", total / count)
print("best:", ", ".join(best), best_score)
```

Обработку делают **внутри** `with` построчно или читают данные в список, а работают с ним уже после закрытия файла.

## Нет такого файла

Если файла нет, `open` вызывает `FileNotFoundError`. Его перехватывают, как любое исключение (урок 7.1):

```python
try:
    with open("missing.txt", encoding="utf-8") as f:
        print(f.read())
except FileNotFoundError as e:
    print("cannot open:", e.filename)
```

## Где ищется файл

Имя без папки — **относительный путь**: файл ищется в текущей папке программы (обычно там, откуда её запустили). Путь может включать папки: `data/scores.txt`. Полный (абсолютный) путь начинается с корня диска: `C:/Users/anna/scores.txt`. В путях Windows обратные косые черты нужно экранировать или писать сырую строку (урок 4.6) — проще писать прямые `/`, Python их понимает. Удобнее всего работать с путями через `pathlib` (урок 9.4).

```quiz
? Зачем `with` при открытии файла?
+ файл закроется сам, даже при ошибке внутри блока
- без with файл нельзя прочитать
- with читает файл быстрее

? Что вернёт `f.readline()` в конце файла?
+ пустую строку ""
- None
- ошибку EOFError

? Почему при `print(line)` для строк файла появляются пустые строки?
+ в конце каждой строки уже есть \n, и print добавляет ещё один
- файл записан неправильно
- print печатает файл дважды

? Почему в `open` всегда указывают `encoding="utf-8"`?
+ иначе Python 3.14 на Windows возьмёт кодировку системы, и текст может прочитаться неверно
- без encoding файл не откроется
- так быстрее
```

## Практика

````task
id: py9-word-stats
title: Статистика текста
---
Рядом с программой лежит файл `poem.txt`. Напечатайте число строк, слов и символов (символы — без переводов строк), а затем самое длинное слово (без знаков препинания по краям; при равной длине — первое).
---file poem.txt
The fog comes
on little cat feet.
It sits looking
over harbor and city
on silent haunches
and then moves on.
---starter
with open("poem.txt", encoding="utf-8") as f:
    pass
---solution
lines = 0
words = 0
chars = 0
longest = ""
with open("poem.txt", encoding="utf-8") as f:
    for line in f:
        line = line.rstrip("\n")
        lines += 1
        chars += len(line)
        for word in line.split():
            words += 1
            w = word.strip(".,!?;:")
            if len(w) > len(longest):
                longest = w
print("lines:", lines)
print("words:", words)
print("chars:", chars)
print("longest:", longest)
---tests
stdout:
lines: 6
words: 21
chars: 103
longest: haunches
---rules
require /encoding\s*=/ Open the file with encoding="utf-8".
---hint
Перебирайте файл построчно; `rstrip("\n")` убирает перевод строки, `split()` делит строку на слова.
````

````task
id: py9-temperatures
title: Журнал температур
---
В файле `temps.txt` — строки `дата температура`, но встречаются пустые строки, комментарии (начинаются с `#`) и испорченные записи, где температура — не число. Пропустите их и напечатайте: число верных записей, минимум и максимум с датами, среднее (1 знак) и номера (с 1) испорченных строк через пробел.
---file temps.txt
# December log
2026-12-01 -3.5
2026-12-02 -7

2026-12-03 n/a
2026-12-04 1.5
2026-12-05 -12.0
broken line
2026-12-06 0
---starter
with open("temps.txt", encoding="utf-8") as f:
    pass
---solution
records = []
bad = []
with open("temps.txt", encoding="utf-8") as f:
    for number, line in enumerate(f, 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        try:
            day, temp = parts[0], float(parts[1])
        except (IndexError, ValueError):
            bad.append(str(number))
            continue
        records.append((temp, day))
low = min(records)
high = max(records)
print("records:", len(records))
print("min:", low[0], "on", low[1])
print("max:", high[0], "on", high[1])
print(f"mean: {sum(t for t, _ in records) / len(records):.1f}")
print("bad lines:", " ".join(bad))
---tests
stdout:
records: 5
min: -12.0 on 2026-12-05
max: 1.5 on 2026-12-04
mean: -4.2
bad lines: 5 8
---hint
`enumerate(f, 1)` нумерует строки с 1. Строку без второго поля (`broken line`) выдаст `IndexError`, нечисловую температуру — `ValueError`: поймайте оба.
````
