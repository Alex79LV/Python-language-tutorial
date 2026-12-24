---
id: lx-search
title: Поиск, sed и awk
group: Основы
branch: linux
track: main
summary: Найти строку в файлах и файл на диске, выполнить команду для каждого, заменить текст, посчитать по столбцам.
---

## grep — найти строки {#grep}

```console
$ printf 'INFO start\nERROR axis X limit\nwarn low air\nERROR axis Y limit\n' > app.log
$ grep ERROR app.log
ERROR axis X limit
ERROR axis Y limit
$ grep -c ERROR app.log
2
$ grep -i -n warn app.log
3:warn low air
$ grep -v INFO app.log | head -1
ERROR axis X limit
$ grep -A1 start app.log
INFO start
ERROR axis X limit
$ grep -o 'axis [XY]' app.log
axis X
axis Y
```

| Параметр | Что делает |
|---|---|
| `-i` | не различать большие и маленькие буквы |
| `-v` | строки, где образца **нет** |
| `-n`, `-c` | с номерами строк; только количество |
| `-l` | только имена файлов |
| `-r папка` | по всем файлам внутри |
| `-A3`, `-B3`, `-C3` | ещё 3 строки после, до, вокруг |
| `-o` | только совпавший кусок |
| `-F` | искать буквально, без шаблонов |
| `-q` | молча, только код возврата — для `if` |

Ничего не нашёл — код возврата 1. `grep -r --include='*.py' слово .` — только в нужных файлах.

## grep -E — шаблоны строк {#regex}

Регулярное выражение — не то же, что шаблон имён: здесь `*` значит «предыдущий знак сколько угодно раз».

| Запись | Значение |
|---|---|
| `.` | любой один знак |
| `^`, `$` | начало и конец строки |
| `[0-9]`, `[^0-9]` | один из набора, один не из набора |
| `*`, `+`, `?` | сколько угодно, хотя бы один, не больше одного |
| `{2,4}` | от 2 до 4 раз |
| `(a\|b)` | то или другое |
| `\b` | граница слова |

```console
$ printf 'x=12.5\ny=-3\nz=abc\nip 10.0.0.7\n' > v.txt
$ grep -E '^[a-z]=-?[0-9]+(\.[0-9]+)?$' v.txt
x=12.5
y=-3
$ grep -Eo '([0-9]{1,3}\.){3}[0-9]{1,3}' v.txt
10.0.0.7
```

Образец берите в **одинарные** кавычки, иначе часть знаков съест оболочка. Точка — любой знак: IP ищут как `10\.0\.0\.7` или с `-F`. Без `-E` знаки `+ ? { } ( ) |` значат сами себя.

## find — найти файлы {#find}

```console
$ mkdir -p src/old
$ touch -d '2026-01-01' src/old/a.bak
$ touch src/main.c src/util.h
$ head -c 2M /dev/zero > src/dump.bin
$ find src -name '*.c'
src/main.c
$ find src -type f -size +1M
src/dump.bin
$ find src -type f -not -newermt '2026-06-01'
src/old/a.bak
$ find src -name '*.bak' -delete -print
src/old/a.bak
$ find src -type d -empty
src/old
```

`find где условия действие`. Условия соединяются через «и».

- `-name` — по имени, `-iname` — без учёта регистра; шаблон **обязательно в кавычках**;
- `-type f`, `-type d` — файлы, папки; `-size +100M`;
- `-mtime -7` — изменены за последние 7 суток, `-mtime +30` — старше 30, `-mmin -10` — минуты;
- `-maxdepth 2` — не глубже; `-user имя`, `-perm /111` — с правом запуска;
- `2>/dev/null` уберёт жалобы на закрытые папки.

`-delete` ставят **последним**: в начале он удалит всё подряд. Сначала запустите без него и посмотрите список.

## find -exec, xargs — команда для каждого найденного {#xargs}

```console
$ touch 'a 1.txt' b.txt
$ find . -name '*.txt' -exec basename {} .txt \; | sort
a 1
b
$ find . -name '*.txt' -print0 | sort -z | xargs -0 ls -1
./a 1.txt
./b.txt
$ seq 1 6 | xargs -n 2 echo pair
pair 1 2
pair 3 4
pair 5 6
$ printf 'x\ny\n' | xargs -I{} echo "axis {} ready"
axis x ready
axis y ready
```

- `-exec … {} \;` — отдельный запуск на каждый файл, `-exec … {} +` — все имена одной командой, быстрее;
- `xargs` делает из ввода аргументы. Имена с пробелами переживут только пару `-print0` и `-0`;
- `-n 2` — по сколько, `-P 4` — в четыре процесса сразу, `-I{}` — куда подставить.

## which, whereis, locate — где программа или файл {#which}

```console
$ command -v grep
/usr/bin/grep
$ whereis -b tar
tar: /usr/bin/tar
```

`command -v имя` — что запустится; в скриптах так проверяют, установлена ли программа. `locate имя` ищет мгновенно по базе, которую раз в сутки строит `updatedb` (пакет `plocate`): свежих файлов в ней нет.

## sed — заменить и вырезать {#sed}

```console
$ printf '# axis\nspeed=100\nspeed=200\nport=/dev/ttyS0\n' > m.cfg
$ sed 's/100/150/' m.cfg | sed -n 2p
speed=150
$ sed -n '/^port/p' m.cfg
port=/dev/ttyS0
$ sed '/^#/d; s/=/ = /' m.cfg
speed = 100
speed = 200
port = /dev/ttyS0
$ sed 's|/dev/ttyS0|/dev/ttyUSB0|' m.cfg | tail -1
port=/dev/ttyUSB0
$ sed -E 's/^(speed)=([0-9]+)/\2 \1/' m.cfg | sed -n 2,3p
100 speed
200 speed
$ sed -i.bak 's/^speed=.*/speed=50/' m.cfg && grep speed m.cfg
speed=50
speed=50
$ ls m.cfg*
m.cfg
m.cfg.bak
```

- `s/что/чем/` заменяет **первое** совпадение в строке, `s/…/…/g` — все;
- разделитель любой: для путей удобен `|`;
- `-n '5,10p'` — напечатать строки 5–10, `'/шаблон/d'` — удалить;
- `-E` — шаблоны как у `grep -E`; `\1` — первая скобка, `&` — всё совпадение;
- `-i` правит сам файл; `-i.bak` сначала сохранит копию. Проверьте команду без `-i`.

`-i` создаёт новый файл: ссылка вместо файла превратится в обычный файл.

## awk — считать по столбцам {#awk}

```console
$ printf 'bolt 120 0.5\nnut 80 0.2\nscrew 200 0.3\n' > parts.txt
$ awk '{print $1, $2 * $3}' parts.txt
bolt 60
nut 16
screw 60
$ awk '$2 > 100 {print $1}' parts.txt
bolt
screw
$ awk '{sum += $2} END {print "total", sum, "average", sum / NR}' parts.txt
total 400 average 133.333
$ awk -F: '$3 == 0 {print $1, $NF}' /etc/passwd
root /bin/bash
$ printf 'x 3\ny 1\nx 4\n' | awk '{s[$1] += $2} END {for (k in s) print k, s[k]}' | sort
x 7
y 1
$ awk -v min=100 'BEGIN {print "big:"} $2 >= min {printf "%-6s %5.1f\n", $1, $3}' parts.txt
big:
bolt     0.5
screw    0.3
```

Для каждой строки: `условие {действие}`. `$1` — первый столбец, `$0` — вся строка, `$NF` — последний, `NR` — номер строки, `NF` — число столбцов. `BEGIN` — до чтения, `END` — после. `-F` — разделитель, `-v имя=значение` передаёт переменную из оболочки.

Столбцы по умолчанию разделяет любое число пробелов — поэтому `awk` удобнее `cut` для вывода программ.
