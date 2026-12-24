---
id: lx-script
title: Скрипты bash
group: Скрипты и железо
branch: linux
track: main
summary: Каркас надёжного скрипта, условия, циклы, функции, параметры, уборка за собой и частые ошибки.
---

Скрипт — файл с командами. Bash хорош, чтобы **запускать программы**; когда появляются структуры данных и расчёты, берите Python.

## #!/bin/bash, set -euo pipefail — каркас {#skeleton}

```console
$ cat > job.sh <<'EOF'
> #!/bin/bash
> set -euo pipefail
> name="${1:?usage: job.sh name}"
> echo "job: $name"
> false
> echo "never printed"
> EOF
$ chmod +x job.sh
$ ./job.sh clean; echo "code $?"
job: clean
code 1
$ ./job.sh 2>&1 | sed 's/.*: 1: /1: /; s/.*line [0-9]*: //'
1: usage: job.sh name
```

- `#!/bin/bash` — чем выполнять; `sh` в Debian — это не bash, а более простой `dash`;
- `-e` — остановиться на первой ошибке: без него скрипт идёт дальше, как будто ничего не случилось;
- `-u` — ошибка при обращении к незаданной переменной: спасает от `rm -rf "$dri/"`;
- `-o pipefail` — ошибка в середине конвейера тоже ошибка.

`-e` не срабатывает внутри `if`, `&&` и `||`. Отладка — `bash -x скрипт`: печатает каждую команду. Проверка ошибок — программа `shellcheck`: запускайте её всегда.

## if, [[ ]], test — условия {#if}

```console
$ x=7; f=/etc/passwd; s="log.txt"
$ if [ "$x" -gt 5 ]; then echo big; else echo small; fi
big
$ [ -r "$f" ] && [ ! -d "$f" ] && echo "readable file"
readable file
$ [[ $s == *.txt && $s =~ ^([a-z]+)\. ]] && echo "name ${BASH_REMATCH[1]}"
name log
$ if grep -q root "$f"; then echo "has root"; fi
has root
$ (( x % 2 == 1 )) && echo odd
odd
```

| Проверка | Верно, если |
|---|---|
| `-e`, `-f`, `-d` | существует, файл, папка |
| `-r`, `-w`, `-x`, `-s` | читается, пишется, запускается, не пустой |
| `-z "$s"`, `-n "$s"` | строка пустая, не пустая |
| `=`, `!=` | строки равны, различаются |
| `-eq -ne -lt -le -gt -ge` | сравнение **чисел** |

Пробелы внутри скобок обязательны. `if` проверяет код возврата **любой** команды, скобки не нужны. `[[ ]]` — только bash, зато понимает шаблоны, `&&` и не требует кавычек. `[ 10 > 9 ]` создаст файл `9`: числа сравнивают `-gt` или `(( ))`.

## for, while, read — циклы {#loops}

```console
$ touch 'a b.log' c.log
$ for f in *.log; do echo "<$f>"; done
<a b.log>
<c.log>
$ for i in {1..3}; do printf '%s ' "$i"; done; echo
1 2 3
$ printf 'x;10\ny;20\n' > axis.csv
$ while IFS=';' read -r name value; do echo "$name = $value"; done < axis.csv
x = 10
y = 20
$ n=0; until [ $n -ge 2 ]; do n=$((n + 1)); echo "try $n"; done
try 1
try 2
```

Перебирайте файлы шаблоном, а не `$(ls)`: имена с пробелами развалятся. Если ни один файл не подошёл, цикл выполнится один раз с самим шаблоном; `shopt -s nullglob` это исправит.

`read -r` не трогает обратные косые черты, `IFS=` задаёт разделитель. Конвейер `команда | while …` выполняется в отдельном процессе, и переменные после него потеряются: пишите `done < <(команда)`.

## case — выбор из вариантов {#case}

```console
$ act() { case "$1" in start|run) echo go;; stop) echo halt;; -*) echo "option $1";; *) echo unknown;; esac; }
$ act run; act -v; act jump
go
option -v
unknown
```

Образцы — как у имён файлов: `*`, `?`, `[ ]`; `|` — «или». Срабатывает первый подошедший.

## ${…} — действия со строками {#expansion}

```console
$ p=/data/run/part7.tar.gz
$ echo "${p##*/} ${p%/*} ${p%%.*} ${p#*.}"
part7.tar.gz /data/run /data/run/part7 tar.gz
$ s="axis-X-axis"
$ echo "${s/axis/AXIS} ${s//axis/A} ${#s} ${s:5:1} ${s,,}"
AXIS-X-axis A-X-A 11 X axis-x-axis
$ unset port; echo "${port:-502} [${port}]"; echo "${port:=1502} [$port]"
502 []
1502 [1502]
```

| Запись | Результат |
|---|---|
| `${a:-b}` | `b`, если `a` пуста |
| `${a:=b}` | то же и запомнить |
| `${a:?текст}` | остановиться с ошибкой, если пуста |
| `${a#шаблон}`, `${a##…}` | отрезать начало: короткое, длинное |
| `${a%шаблон}`, `${a%%…}` | отрезать конец |
| `${a/что/чем}`, `${a//…}` | заменить первое, все |
| `${#a}`, `${a:с:сколько}` | длина, кусок |

`##*/` — имя файла без пути, `%.*` — без расширения.

## $(( )), bc — арифметика {#math}

```console
$ a=17; echo $((a / 5)) $((a % 5)) $((2 ** 10)) $((0xFF)) $((a > 5 ? 1 : 0))
3 2 1024 255 1
$ echo "scale=3; 17 / 5" | bc
3.400
$ awk 'BEGIN {printf "%.2f\n", 17 / 5}'
3.40
$ printf '%x %o %d %05.1f\n' 255 8 0x1F 3.14159
ff 10 31 003.1
$ echo $((010 + 1))
9
```

Только **целые**. Дробные — `bc` или `awk`. Число с нулём впереди — восьмеричное: `010` — это 8, а `08` — ошибка; в датах помогает `$((10#$month))`.

## функции, local, return — функции {#functions}

```console
$ cat > f.sh <<'EOF'
> log() { printf '%s %s\n' "[$1]" "$2" >&2; }
> area() { local w=$1 h=$2; echo $((w * h)); }
> is_axis() { [[ $1 == [XYZ] ]]; }
> log info "start"
> a=$(area 3 4)
> echo "area $a"
> is_axis Q || echo "Q is not an axis"
> EOF
$ bash f.sh
[info] start
area 12
Q is not an axis
```

Аргументы — `$1`, `$2`…, все сразу — `"$@"` (в кавычках: сохранит пробелы), число — `$#`. `return` передаёт только код 0–255; **результат** печатают и ловят `$(…)`, поэтому сообщения для человека пишут в stderr: `>&2`. Без `local` переменная станет общей на весь скрипт.

## getopts — параметры скрипта {#getopts}

```console
$ cat > tool.sh <<'EOF'
> #!/bin/bash
> verbose=0; out=result.txt
> while getopts 'vo:h' opt; do
>   case $opt in
>     v) verbose=1 ;;
>     o) out=$OPTARG ;;
>     *) echo "usage: tool.sh [-v] [-o file] input..." >&2; exit 2 ;;
>   esac
> done
> shift $((OPTIND - 1))
> echo "verbose=$verbose out=$out inputs=$#: $*"
> EOF
$ bash tool.sh -v -o a.txt x.csv y.csv
verbose=1 out=a.txt inputs=2: x.csv y.csv
$ bash tool.sh -z; echo "code $?"
tool.sh: illegal option -- z
usage: tool.sh [-v] [-o file] input...
code 2
```

Двоеточие после буквы — у параметра есть значение, оно попадает в `OPTARG`. Длинные `--параметры` `getopts` не понимает.

## trap, mktemp, flock — убрать за собой {#trap}

```console
$ cat > safe.sh <<'EOF'
> #!/bin/bash
> set -euo pipefail
> tmp=$(mktemp -d)
> trap 'rm -rf "$tmp"; echo cleaned' EXIT
> echo data > "$tmp/part"
> false
> EOF
$ bash safe.sh; echo "code $?"
cleaned
code 1
$ (flock -n 9 && echo "got the lock") 9> lock
got the lock
```

`trap … EXIT` выполнится при любом выходе, даже по ошибке. `mktemp` создаёт файл с неповторимым именем — вместо опасного `/tmp/my.tmp`. `flock -n` не даст двум копиям скрипта работать одновременно: важно для запуска по расписанию.

Готовый файл пишите рядом под временным именем и переименуйте `mv`: переименование мгновенно, и никто не прочитает половину.

## массивы, "$@" — списки {#arrays}

```console
$ args=(-n 2 "my file.txt")
$ printf '<%s> ' "${args[@]}"; echo "count ${#args[@]}"
<-n> <2> <my file.txt> count 3
$ args+=(--last); echo "${args[-1]} ${args[0]}"
--last -n
$ declare -A port=([modbus]=502 [ssh]=22)
$ echo "${port[modbus]}"; printf '%s\n' "${!port[@]}" | sort
502
modbus
ssh
$ mapfile -t lines < <(printf 'a\nb\n'); echo "${#lines[@]} ${lines[1]}"
2 b
```

Массив — единственный надёжный способ собрать параметры команды с пробелами. `"${a[@]}"` в кавычках — каждый элемент отдельно; без кавычек развалятся. `declare -A` — словарь, только в bash.

## <<EOF, <<< — текст внутри скрипта {#heredoc}

```console
$ ip=10.0.0.5
$ cat <<EOF
> address=$ip
> EOF
address=10.0.0.5
$ cat <<'EOF'
> address=$ip
> EOF
address=$ip
$ tr a-z A-Z <<< "one line"
ONE LINE
```

Переменные подставляются; с `<<'EOF'` в кавычках текст остаётся как есть. Так создают файлы настроек: `sudo tee /etc/файл <<'EOF' > /dev/null`. Закрывающее слово — в начале строки, без пробелов.
