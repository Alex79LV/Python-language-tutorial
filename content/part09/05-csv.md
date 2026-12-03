---
id: csv-files
title: Таблицы CSV
summary: Формат CSV и почему не split(","); csv.reader и строки-списки; заголовок и DictReader; csv.writer и DictWriter; newline="" при открытии; кавычки вокруг полей с запятыми; разделитель ";" (Excel в Европе); числа из CSV — строки; сводка по таблице.
---

## Формат CSV

**CSV** (*comma-separated values*) — таблица в текстовом файле: строка файла — строка таблицы, значения разделены запятыми, первая строка часто — заголовки. Его понимают Excel, LibreOffice, базы данных.

```file people.csv
name,city,age,comment
Ann,Riga,25,likes tea
Ben,Tartu,31,"says ""hello, world"" often"
Cid,Vilnius,19,
```

Делить строки `split(",")` нельзя: поле с запятой внутри берут в кавычки (`"says ""hello, world"" often"`, а кавычка внутри удваивается), и `split` разрежет его неправильно. Модуль `csv` знает эти правила:

```python
import csv

with open("people.csv", encoding="utf-8", newline="") as f:
    for row in csv.reader(f):
        print(len(row), row)
```

Каждая строка — список строк. Файлы для `csv` открывают с `newline=""` — модуль сам разбирается с переводами строк, в том числе внутри полей в кавычках.

## DictReader

`DictReader` берёт названия столбцов из первой строки и выдаёт каждую строку **словарём** — к полям обращаются по имени, а не по номеру:

```python
import csv

with open("people.csv", encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    print(reader.fieldnames)
    for row in reader:
        print(f"{row['name']:4} {row['city']:8} {int(row['age']) + 1} next year")
```

Все значения — **строки**: число `"25"` переводят `int(...)` сами. Пустое поле — пустая строка `""`.

## Запись

`csv.writer` пишет списки, а нужные кавычки расставляет сам:

```python
import csv

rows = [
    ["product", "price", "note"],
    ["pen", 1.5, "blue, fine"],
    ["book", 12, 'the "best" one'],
]
with open("products.csv", "w", encoding="utf-8", newline="") as f:
    csv.writer(f).writerows(rows)

with open("products.csv", encoding="utf-8") as f:
    print(f.read(), end="")
```

`DictWriter` пишет словари; столбцы и их порядок задаёт `fieldnames`, строку заголовков — `writeheader()`:

```python
import csv

scores = [{"name": "Ann", "score": 85}, {"name": "Ben", "score": 92}]
with open("scores.csv", "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["name", "score"])
    writer.writeheader()
    writer.writerows(scores)

with open("scores.csv", encoding="utf-8", newline="") as f:
    print(list(csv.DictReader(f)))
```

## Точка с запятой

Excel с европейскими настройками (где десятичная запятая) сохраняет CSV с разделителем `;`. Разделитель задают параметром `delimiter`:

```python
import csv

with open("euro.csv", "w", encoding="utf-8", newline="") as f:
    f.write("item;price\ncoffee;2,50\ntea;1,80\n")

with open("euro.csv", encoding="utf-8", newline="") as f:
    total = 0.0
    for row in csv.DictReader(f, delimiter=";"):
        price = float(row["price"].replace(",", "."))
        total += price
        print(row["item"], price)
print("total", total)
```

Десятичную запятую перед `float` заменяют точкой.

## Сводка по таблице

Чтение CSV, группировка словарём (урок 5.4) и запись результата — частая связка:

```file sales.csv
date,region,amount
2026-12-01,north,120.50
2026-12-01,south,80.00
2026-12-02,north,99.90
2026-12-02,east,45.00
2026-12-03,south,150.25
```

```python
import csv
from collections import defaultdict

totals = defaultdict(float)
with open("sales.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        totals[row["region"]] += float(row["amount"])

with open("summary.csv", "w", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["region", "total"])
    for region in sorted(totals):
        writer.writerow([region, f"{totals[region]:.2f}"])

with open("summary.csv", encoding="utf-8") as f:
    print(f.read(), end="")
```

```quiz
? Почему CSV не разбирают `split(",")`?
+ поля с запятой внутри заключены в кавычки, и split разрежет их неправильно
- split медленный
- в CSV нет запятых

? Какой тип у значений, прочитанных `DictReader`?
+ строки
- числа, если там цифры
- что угодно

? С каким параметром открывают файл для модуля csv?
+ newline=""
- mode="csv"
- encoding="csv"

? Как прочитать CSV с разделителем «;»?
+ csv.reader(f, delimiter=";")
- csv.reader(f, sep=";")
- line.split(";")
```

## Практика

````task
id: py9-grades-csv
title: Ведомость
---
В файле `grades.csv` — оценки студентов по трём предметам. Создайте `report.csv` со столбцами `name,average,status`: среднее — с одним знаком, статус — `pass`, если все оценки не ниже 4, иначе `fail`. Строки — в порядке убывания среднего (при равенстве — по имени). Напечатайте получившийся файл.
---file grades.csv
name,math,physics,history
Ann,9,8,10
Ben,5,3,7
Cid,7,7,8
Dan,10,9,9
Eve,6,8,7
---starter
import csv

with open("grades.csv", encoding="utf-8", newline="") as f:
    pass
---solution
import csv

results = []
with open("grades.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        marks = [int(row[s]) for s in ("math", "physics", "history")]
        avg = sum(marks) / len(marks)
        status = "pass" if min(marks) >= 4 else "fail"
        results.append((-avg, row["name"], status))

with open("report.csv", "w", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["name", "average", "status"])
    for neg_avg, name, status in sorted(results):
        writer.writerow([name, f"{-neg_avg:.1f}", status])

with open("report.csv", encoding="utf-8") as f:
    print(f.read(), end="")
---tests
stdout:
name,average,status
Dan,9.3,pass
Ann,9.0,pass
Cid,7.3,pass
Eve,7.0,pass
Ben,5.0,fail
---rules
require /DictReader/ Read the table with csv.DictReader.
require /csv\.writer|DictWriter/ Write the report with the csv module.
---hint
Ключ сортировки `(-среднее, имя)` даёт убывание по среднему и алфавит при равенстве (урок 5.7).
````

````task
id: py9-csv-quotes
title: Поля с запятыми
---
Программа записывает в `contacts.csv` таблицу, где в адресах и заметках есть запятые и кавычки. Прочитайте файл обратно модулем `csv` и напечатайте для каждого контакта `имя | адрес | заметка`, а в конце — сколько строк файла содержат кавычку `"` (используйте обычное чтение строк).
---starter
import csv

contacts = [
    ["name", "address", "note"],
    ["Ann", "Brivibas 1, Riga", "VIP"],
    ["Ben", "Raekoja 5, Tartu", 'calls "after 6"'],
    ["Cid", "Gedimino 9", ""],
]
with open("contacts.csv", "w", encoding="utf-8", newline="") as f:
    csv.writer(f).writerows(contacts)
---solution
import csv

contacts = [
    ["name", "address", "note"],
    ["Ann", "Brivibas 1, Riga", "VIP"],
    ["Ben", "Raekoja 5, Tartu", 'calls "after 6"'],
    ["Cid", "Gedimino 9", ""],
]
with open("contacts.csv", "w", encoding="utf-8", newline="") as f:
    csv.writer(f).writerows(contacts)

with open("contacts.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        print(f"{row['name']} | {row['address']} | {row['note']}")

with open("contacts.csv", encoding="utf-8") as f:
    quoted = sum(1 for line in f if '"' in line)
print("lines with quotes:", quoted)
---tests
stdout:
Ann | Brivibas 1, Riga | VIP
Ben | Raekoja 5, Tartu | calls "after 6"
Cid | Gedimino 9 |
lines with quotes: 2
---hint
`csv` сам снимает кавычки при чтении. Чтобы увидеть, где он их поставил при записи, прочитайте файл как обычный текст.
````
