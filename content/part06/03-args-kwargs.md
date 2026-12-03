---
id: args-kwargs
title: Переменное число аргументов: *args и **kwargs
summary: Произвольное число позиционных аргументов *args — кортеж; произвольные именованные **kwargs — словарь; порядок параметров в определении; распаковка при вызове f(*seq) и f(**dict); print(*items); передача аргументов дальше.
---

## *args: сколько угодно аргументов

`print` принимает любое число аргументов. Своя функция тоже может: параметр со звёздочкой собирает все «лишние» позиционные аргументы в **кортеж**. По соглашению его называют `args`:

```python
def total(*args):
    print("got", args)
    result = 0
    for x in args:
        result += x
    return result


print(total(1, 2, 3))
print(total(10))
print(total())
```

Перед `*args` могут стоять обычные параметры — они заберут первые аргументы:

```python
def log(level, *messages):
    print(f"[{level}]", " | ".join(messages))


log("INFO", "started")
log("WARN", "disk 91% full", "retry in 5 s")
```

## **kwargs: именованные аргументы

Две звёздочки собирают все «лишние» **именованные** аргументы в **словарь** (имя параметра — ключ). Обычное имя — `kwargs` (*keyword arguments*):

```python
def make_tag(name, **attrs):
    parts = [name]
    for key, value in attrs.items():
        parts.append(f'{key}="{value}"')
    return "<" + " ".join(parts) + ">"


print(make_tag("br"))
print(make_tag("a", href="https://python.org", title="Python"))
print(make_tag("img", src="cat.png", width=64, height=64))
```

Словарь хранит порядок, в котором аргументы были переданы.

## Порядок параметров

В определении параметры идут в таком порядке: обычные, `*args`, только именованные (урок 6.2), `**kwargs`:

```python
def report(title, *rows, width=20, **options):
    print(title.center(width, "="))
    for row in rows:
        print(row.ljust(width, "."))
    print("options:", options)


report("Totals", "apples", "pears", width=16, color="red", bold=True)
```

Всё, что стоит после `*args`, автоматически передаётся только по имени: позиционные аргументы туда уже не попадут.

## Распаковка при вызове

Звёздочки работают и в обратную сторону — **при вызове**. `f(*seq)` раскладывает последовательность в отдельные позиционные аргументы, `f(**d)` — словарь в именованные:

```python
def describe(name, age, city):
    return f"{name}, {age}, from {city}"


person = ["Ann", 25, "Riga"]
print(describe(*person))
info = {"city": "Tartu", "name": "Ben", "age": 31}
print(describe(**info))
print(*[1, 2, 3], sep=" < ")
print(*"abc")
```

`print(*items)` — короткий способ напечатать элементы списка через пробел, без скобок и кавычек.

## Передать дальше

`*args` и `**kwargs` вместе позволяют написать функцию-«обёртку», которая принимает **любые** аргументы и передаёт их другой функции, ничего о них не зная:

```python
def shout(*args, **kwargs):
    print("!!!", end=" ")
    print(*args, **kwargs)


shout("hello", "world")
shout("a", "b", "c", sep="-")
shout("no newline", end="|\n")
```

На этом приёме построены декораторы (часть 11).

```quiz
? Какой тип у `args` в `def f(*args)`?
+ tuple
- list
- dict

? Какой тип у `kwargs` в `def f(**kwargs)`?
+ dict
- tuple
- list

? Что напечатает `print(*[3, 1, 2])`?
= 3 1 2

? Как передать параметр `width` в `def f(*rows, width=20)`?
+ только по имени: `f("a", "b", width=10)`
- позиционно последним: `f("a", "b", 10)`
> Всё после `*rows` передаётся только по имени.
```

## Практика

````task
id: py6-average-args
title: Среднее любых чисел
---
Напишите функцию `average(*numbers, digits=2)`: среднее переданных чисел, округлённое до `digits` знаков. Без аргументов функция возвращает `None`.
---starter
def average(*numbers, digits=2):
    pass


print(average(1, 2, 3, 4))
print(average(10, 20, 25, digits=1))
print(average(7))
print(average())
values = [2.5, 3.5, 9]
print(average(*values, digits=3))
---solution
def average(*numbers, digits=2):
    if not numbers:
        return None
    return round(sum(numbers) / len(numbers), digits)


print(average(1, 2, 3, 4))
print(average(10, 20, 25, digits=1))
print(average(7))
print(average())
values = [2.5, 3.5, 9]
print(average(*values, digits=3))
---tests
stdout:
2.5
18.3
7.0
None
5.0
---hint
`numbers` — кортеж; `sum` и `len` работают с ним как со списком.
````

````task
id: py6-build-url
title: Адрес с параметрами
---
Напишите функцию `build_url(base, *path, **query)`: части пути присоединяются к `base` через `/`, а именованные аргументы — после `?` парами `ключ=значение` через `&` в порядке передачи. Без пути и без параметров возвращается `base`.
---starter
def build_url(base, *path, **query):
    pass


print(build_url("https://example.com"))
print(build_url("https://example.com", "docs", "python"))
print(build_url("https://example.com", "search", q="heap", page=2))
print(build_url("http://localhost:8770", lang="ru"))
---solution
def build_url(base, *path, **query):
    url = "/".join([base, *path])
    if query:
        url += "?" + "&".join(f"{k}={v}" for k, v in query.items())
    return url


print(build_url("https://example.com"))
print(build_url("https://example.com", "docs", "python"))
print(build_url("https://example.com", "search", q="heap", page=2))
print(build_url("http://localhost:8770", lang="ru"))
---tests
stdout:
https://example.com
https://example.com/docs/python
https://example.com/search?q=heap&page=2
http://localhost:8770?lang=ru
---hint
`[base, *path]` — список из `base` и всех частей пути (звёздочка распаковывает кортеж прямо в список); `join` склеит их через `/`.
````
