---
id: lx-files
title: Файлы и папки
group: Основы
branch: linux
track: main
summary: Перемещаться, смотреть, копировать, переносить, удалять, связывать; что где лежит в системе.
---

Дерево папок одно, корень — `/`; дисков с буквами нет, другие диски подключаются к папкам. Путь от корня (`/etc/hosts`) — полный, иначе — от текущей папки. `.` — эта папка, `..` — выше, `~` — домашняя.

## / — что где лежит {#tree}

| Папка | Что внутри |
|---|---|
| `/etc` | настройки системы — обычные текстовые файлы |
| `/home/имя` | папки пользователей; у администратора — `/root` |
| `/usr/bin`, `/usr/lib` | программы и библиотеки из пакетов |
| `/usr/local` | то, что поставили сами, мимо пакетов |
| `/opt` | крупные сторонние программы |
| `/var` | изменяемое: журналы `/var/log`, кэш, базы |
| `/tmp`, `/run` | временное; `/run` — в памяти, исчезает при перезагрузке |
| `/dev` | устройства: `/dev/sda`, `/dev/ttyUSB0` |
| `/proc`, `/sys` | «окна» в ядро: процессы, устройства, настройки |
| `/boot` | ядро и загрузчик |
| `/mnt`, `/media` | подключённые диски |

## pwd, cd — где я и перейти {#cd}

```console
$ mkdir -p project/src
$ cd project/src
$ pwd
/tmp/lab/project/src
$ cd ..
$ cd - > /dev/null
$ pwd
/tmp/lab/project/src
```

`cd` без аргумента — домой, `cd -` — в предыдущую папку.

## ls — что в папке {#ls}

```console
$ mkdir old
$ touch -d '2026-03-01 10:00' app.log
$ printf 'hello' > note.txt
$ touch -d '2026-05-02 08:30' note.txt old
$ touch .config
$ ls
app.log
note.txt
old
$ ls -A
.config
app.log
note.txt
old
$ ls -l --time-style=long-iso app.log note.txt
-rw-r--r-- 1 user user 0 2026-03-01 10:00 app.log
-rw-r--r-- 1 user user 5 2026-05-02 08:30 note.txt
```

На экране имена идут столбцами, а в конвейере и файле — по одному в строке, как здесь. Колонки `-l`: права, число ссылок, владелец, группа, размер, время, имя. Полезные добавки: `-h` — размеры в КБ и МБ, `-t` — новые сверху, `-S` — большие сверху, `-r` — наоборот, `-R` — с вложенными, `-d папка` — сама папка, а не содержимое.

Не разбирайте вывод `ls` в скриптах: имя может содержать пробел и даже перевод строки. Для перебора — шаблоны `*` или `find`.

## mkdir, rmdir, touch — создать {#mkdir}

```console
$ mkdir -p site/css/img
$ touch site/index.html site/css/main.css
$ find site | sort
site
site/css
site/css/img
site/css/main.css
site/index.html
$ rmdir site/css
rmdir: failed to remove 'site/css': Directory not empty
```

`mkdir -p` создаёт недостающие папки по пути и не ругается, если всё уже есть. `rmdir` удаляет только **пустые** — безопасная проверка. `touch` создаёт пустой файл, а у готового обновляет время.

## cp — копировать {#cp}

```console
$ mkdir src
$ touch -d '2026-01-05 12:00' src/a.txt
$ cp -r src plain
$ cp -a src exact
$ ls -l --time-style=long-iso exact
total 0
-rw-r--r-- 1 user user 0 2026-01-05 12:00 a.txt
$ cp -a src/. merged 2>&1 | head -1; ls merged
a.txt
```

- `-r` — папку целиком; `-a` — ещё и с правами, временем и ссылками: **для резервной копии нужен `-a`**;
- `-i` — спросить перед перезаписью, `-n` — не перезаписывать, `-u` — только более новое; без них файл перезаписывается молча;
- `cp -r a b`: если `b` уже есть, получится `b/a`. Чтобы скопировать содержимое, пишут `a/.`.

## mv — переместить и переименовать {#mv}

```console
$ touch draft.txt
$ mkdir archive
$ mv draft.txt final.txt
$ mv final.txt archive/
$ ls archive
final.txt
$ touch a.txt b.txt
$ for f in *.txt; do mv -- "$f" "${f%.txt}.md"; done
$ ls
a.md
archive
b.md
```

Переименование — тоже `mv`. На одном диске это мгновенно, между дисками — копирование с удалением. Существующий файл перезаписывается без вопроса; `-i` спросит, `-n` откажется. Много файлов сразу — цикл, как в примере.

## rm — удалить {#rm}

```console
$ mkdir -p junk/deep
$ touch junk/1 -- -file
$ rm junk
rm: cannot remove 'junk': Is a directory
$ rm -r junk
$ rm ./-file
$ ls | wc -l
0
```

> [!WARNING]
> Корзины нет: удалённое не вернуть. `rm -rf` не спрашивает и не жалуется. Прежде чем нажать Enter, проверьте пробелы: `rm -rf /tmp/x *` удалит и всё в текущей папке. С переменными пишите `rm -rf -- "${dir:?}"/*`: пустая переменная остановит команду, а не сотрёт корень.

`-r` — с содержимым, `-i` — спрашивать, `-f` — не спрашивать и молчать, если файла нет.

## ln, readlink — ссылки {#ln}

```console
$ mkdir app-1.0 app-1.1
$ ln -s app-1.0 current
$ readlink current
app-1.0
$ ln -sfn app-1.1 current
$ ls -l current | sed 's/.* current/current/'
current -> app-1.1
$ rm -r app-1.1
$ ls current/
ls: cannot access 'current/': No such file or directory
```

`ln -s цель имя` — **символическая** ссылка: файл с адресом. Удалили цель — ссылка повисла. Так переключают версии программ: меняют одну ссылку. Без `-n` новая ссылка попала бы внутрь старой папки.

Без `-s` — **жёсткая** ссылка: второе имя тех же данных. Файл исчезнет, когда удалят все имена; работает только в пределах одного диска и не для папок.

## stat, file — что это за файл {#stat}

```console
$ printf '#!/bin/sh\necho hi\n' > run
$ printf '\x89PNG\r\n\x1a\n' > picture.txt
$ file run picture.txt
run:         POSIX shell script, ASCII text executable
picture.txt: data
$ touch -d '2026-02-03 04:05:06' run
$ stat -c '%n %s bytes, mode %a, changed %y' run
run 18 bytes, mode 644, changed 2026-02-03 04:05:06.000000000 +0000
```

`file` смотрит на содержимое, а не на расширение: в Linux расширение — просто часть имени. `stat` показывает всё о файле, `-c` — только нужное.

## df, du — место на диске {#du}

```console live
$ df -h /
Filesystem      Size  Used Avail Use% Mounted on
/dev/sdd       1007G   14G  943G   2% /
```

```console
$ mkdir -p logs cache
$ head -c 3M /dev/zero > logs/big.log
$ head -c 200K /dev/zero > cache/small.bin
$ du -sh logs cache
3.1M	logs
204K	cache
$ du -a . | sort -rn | sed -n 2,3p
3076	./logs
3072	./logs/big.log
```

- `df -h` — свободное место по дискам; `df -i` — свободные **номера файлов** (*inode*): когда они кончаются, пишет «No space left on device», хотя место есть;
- `du -sh папка` — сколько занимает папка; `du -xh --max-depth=1 / | sort -h` — найти, кто съел диск.

Удалили большой журнал, а место не вернулось — его держит открытым программа: найдите `lsof +L1` и перезапустите её.
