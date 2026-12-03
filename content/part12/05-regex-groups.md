---
id: regex-groups
title: Группы и замена в регулярных выражениях
summary: Группы в скобках и m.group(n); именованные группы (?P<name>...) и groupdict; findall с группами возвращает кортежи; finditer — совпадения с позициями; re.sub и ссылки \1 в замене; функция вместо строки замены; re.split; re.compile и разбор строк журнала.
---

## Группы

Круглые скобки в шаблоне выделяют **группы** — части совпадения, которые можно достать отдельно. `m.group(0)` — всё совпадение, `m.group(1)` — первая группа и так далее:

```python
import re

m = re.search(r"(\d{4})-(\d{2})-(\d{2})", "Released on 2026-12-03.")
print(m.group(0))
print(m.group(1), m.group(2), m.group(3))
print(m.groups())
year, month, day = m.groups()
print(f"{day}.{month}.{year}")
print(m.start(), m.end())
```

## Именованные группы

Номера групп легко перепутать. Группе можно дать имя — `(?P<имя>...)`; тогда её достают по имени, а все сразу — словарём `groupdict()`:

```python
import re

pattern = r"(?P<user>[\w.]+)@(?P<domain>[\w.]+\.\w+)"
m = re.search(pattern, "Contact: anna.berzina@example.lv, thanks")
print(m.group("user"), m.group("domain"))
print(m.groupdict())
```

## findall и finditer

Если в шаблоне есть группы, `findall` возвращает **их** содержимое: одна группа — список строк, несколько — список кортежей. `finditer` выдаёт объекты `Match` по одному — с группами и позициями:

```python
import re

text = "width=640 height=480 depth=24"
print(re.findall(r"(\w+)=(\d+)", text))
settings = {key: int(value) for key, value in re.findall(r"(\w+)=(\d+)", text)}
print(settings)
for m in re.finditer(r"(\w+)=(\d+)", text):
    print(m.group(1), "at", m.start())
```

Скобки, которые нужны только для группировки, а не для захвата, пишут `(?:...)` — они не попадают в результат `findall`.

## Замена: re.sub

`re.sub(шаблон, замена, текст)` заменяет все совпадения. В строке замены `\1`, `\2` (или `\g<имя>`) подставляют группы — так переставляют части найденного:

```python
import re

text = "Dates: 2026-12-03 and 2027-01-15."
print(re.sub(r"(\d{4})-(\d{2})-(\d{2})", r"\3.\2.\1", text))
print(re.sub(r"\s+", " ", "too    many   spaces\there"))
print(re.sub(r"(?P<word>\b\w+\b) (?P=word)", r"\g<word>", "this is is a test test"))
```

Последняя строка убирает повторённые слова: `(?P=word)` — ссылка на уже найденную группу внутри шаблона. Такие шаблоны мощные, но трудно читаются — пишите их с комментарием.

Вместо строки замены можно передать **функцию**: она получает `Match` и возвращает текст замены:

```python
import re

prices = "coffee 2.50, cake 3.20, tea 1.80"
with_tax = re.sub(r"\d+\.\d+", lambda m: f"{float(m.group()) * 1.21:.2f}", prices)
print(with_tax)
print(re.sub(r"\b[a-z]", lambda m: m.group().upper(), "the quick brown fox"))
```

## re.split

`re.split` режет строку по шаблону — например, по любому из нескольких разделителей:

```python
import re

print(re.split(r"[,;]\s*", "red, green;blue;  yellow"))
print(re.split(r"\s*(?:and|or)\s*", "tea and cake or coffee"))
```

## compile и разбор журнала

Если шаблон используют много раз, его **компилируют** один раз: `re.compile` возвращает объект с теми же методами (`search`, `findall`, `sub`). Флаг `re.VERBOSE` позволяет писать шаблон на нескольких строках с комментариями — для длинных шаблонов это сильно упрощает чтение:

```python
import re

LINE = re.compile(r"""
    (?P<date>\d{4}-\d{2}-\d{2})\s+     # date
    (?P<level>INFO|WARN|ERROR)\s+      # level
    \[(?P<module>\w+)\]\s+             # module in brackets
    (?P<message>.*)                    # the rest
""", re.VERBOSE)

log = """2026-12-03 INFO [db] connected
2026-12-03 ERROR [api] timeout after 30 s
garbage line
2026-12-04 WARN [db] slow query 2.5 s
2026-12-04 ERROR [db] connection lost"""

errors = {}
for line in log.splitlines():
    m = LINE.fullmatch(line)
    if not m:
        print("skip:", line)
        continue
    if m["level"] == "ERROR":
        errors.setdefault(m["module"], []).append(m["message"])
print(errors)
```

`m["level"]` — короткая запись `m.group("level")`.

```quiz
? Что вернёт `re.findall(r"(\w)(\d)", "a1 b2")`?
+ [('a', '1'), ('b', '2')]
- ['a1', 'b2']
- ['a', '1', 'b', '2']

? Что подставит `\1` в строке замены re.sub?
+ текст первой группы совпадения
- первый символ строки
- число 1

? Зачем `(?:...)`?
+ сгруппировать без захвата: группа не попадёт в результат findall
- сделать группу необязательной
- запретить совпадение

? Что даёт `re.split(r"[,;]", "a,b;c")`?
= ['a', 'b', 'c']
```

## Практика

````task
id: py12-markdown-links
title: Ссылки из Markdown
---
В тексте в формате Markdown ссылки записаны как `[текст](адрес)`. Напечатайте список пар `(текст, адрес)` и тот же текст, где каждая ссылка заменена на `текст <адрес>`, а адреса с `http://` — на `https://`. Используйте именованные группы и `re.sub` с функцией.
---starter
import re

md = "See [the docs](http://docs.python.org/3/) and [PEP 8](https://peps.python.org/pep-0008/), or [home](/index.html)."
---solution
import re

md = "See [the docs](http://docs.python.org/3/) and [PEP 8](https://peps.python.org/pep-0008/), or [home](/index.html)."
LINK = re.compile(r"\[(?P<text>[^\]]+)\]\((?P<url>[^)]+)\)")
print([(m["text"], m["url"]) for m in LINK.finditer(md)])


def plain(m):
    url = re.sub(r"^http://", "https://", m["url"])
    return f"{m['text']} <{url}>"


print(LINK.sub(plain, md))
---tests
stdout:
[('the docs', 'http://docs.python.org/3/'), ('PEP 8', 'https://peps.python.org/pep-0008/'), ('home', '/index.html')]
See the docs <https://docs.python.org/3/> and PEP 8 <https://peps.python.org/pep-0008/>, or home </index.html>.
---rules
require /\.sub\(/ Replace the links with sub.
---hint
Текст ссылки — «всё, кроме `]`»: `[^\]]+`; адрес — «всё, кроме `)`»: `[^)]+`. Квадратные и круглые скобки самого Markdown экранируют: `\[`, `\(`.
````

````task
id: py12-log-stats
title: Статистика журнала
---
В файле `server.log` — строки журнала веб-сервера. Разберите их скомпилированным шаблоном с именованными группами (IP, метод, путь, код, размер) и напечатайте: число верных строк и пропущенных, три самых частых IP с количеством запросов, а для каждого кода ответа по возрастанию — количество.
---file server.log
192.168.1.10 - - [03/Dec/2026:10:00:01] "GET /index.html HTTP/1.1" 200 5120
192.168.1.11 - - [03/Dec/2026:10:00:03] "GET /about.html HTTP/1.1" 200 2048
10.0.0.5 - - [03/Dec/2026:10:00:04] "POST /login HTTP/1.1" 302 0
192.168.1.10 - - [03/Dec/2026:10:01:10] "GET /missing HTTP/1.1" 404 512
broken line without format
192.168.1.10 - - [03/Dec/2026:10:02:00] "GET /index.html HTTP/1.1" 200 5120
10.0.0.5 - - [03/Dec/2026:10:02:30] "GET /admin HTTP/1.1" 403 256
192.168.1.12 - - [03/Dec/2026:10:03:00] "GET /index.html HTTP/1.1" 200 5120
10.0.0.5 - - [03/Dec/2026:10:04:00] "GET /index.html HTTP/1.1" 200 5120
---starter
import re
from collections import Counter
---solution
import re
from collections import Counter

LINE = re.compile(r'(?P<ip>\d+(?:\.\d+){3}) - - \[[^\]]+\] "(?P<method>[A-Z]+) (?P<path>\S+) [^"]+" '
                  r'(?P<status>\d{3}) (?P<size>\d+)')
ips = Counter()
statuses = Counter()
good = bad = 0
with open("server.log", encoding="utf-8") as f:
    for line in f:
        m = LINE.fullmatch(line.rstrip("\n"))
        if not m:
            bad += 1
            continue
        good += 1
        ips[m["ip"]] += 1
        statuses[int(m["status"])] += 1
print("lines:", good, "skipped:", bad)
for ip, n in ips.most_common(3):
    print(ip, n)
for status in sorted(statuses):
    print(status, statuses[status])
---tests
stdout:
lines: 8 skipped: 1
192.168.1.10 3
10.0.0.5 3
192.168.1.11 1
200 5
302 1
403 1
404 1
---rules
require /re\.compile/ Compile the pattern once.
---hint
IP — четыре числа через точку: `\d+(?:\.\d+){3}`. Часть в кавычках — метод, путь и протокол: `"(?P<method>[A-Z]+) (?P<path>\S+) [^"]+"`.
````
