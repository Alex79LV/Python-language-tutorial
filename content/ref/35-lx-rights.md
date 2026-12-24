---
id: lx-rights
title: Пользователи и права
group: Система
branch: linux
track: main
summary: Кто может читать, менять и запускать файл; группы, sudo, учётные записи.
---

У файла есть **владелец** и **группа**. Права — три тройки `rwx`: для владельца, для группы, для остальных. Действует первая подходящая тройка, а не самая щедрая. Администратор `root` проходит мимо проверок.

## ls -l — прочитать права {#read}

```console
$ mkdir box
$ touch box/run.sh data.txt
$ chmod 750 box/run.sh
$ chmod 640 data.txt
$ stat -c '%A %a %n' box box/run.sh data.txt
drwxr-xr-x 755 box
-rwxr-x--- 750 box/run.sh
-rw-r----- 640 data.txt
```

Первый знак — вид: `-` файл, `d` папка, `l` ссылка, `c` и `b` устройства. Дальше по три: `r` = 4, `w` = 2, `x` = 1; `rwxr-x---` — это 7, 5, 0.

| | Для файла | Для папки |
|---|---|---|
| `r` | читать | видеть список имён |
| `w` | менять содержимое | создавать, **удалять** и переименовывать внутри |
| `x` | запускать | заходить и открывать файлы по имени |

Удалить файл можно, если есть `w` на **папку**, даже когда сам файл только для чтения.

## chmod — сменить права {#chmod}

```console
$ printf '#!/bin/sh\necho started\n' > run.sh
$ ./run.sh
bash: ./run.sh: Permission denied
$ chmod u+x run.sh
$ ./run.sh
started
$ chmod go-r run.sh && stat -c %A run.sh
-rwx------
$ mkdir -p site/img && touch site/index.html
$ chmod -R u=rwX,go=rX site
$ stat -c '%a %n' site site/index.html
755 site
644 site/index.html
```

- Буквами: `u` владелец, `g` группа, `o` остальные, `a` все; `+` добавить, `-` убрать, `=` ровно так;
- числом: `644` — обычный файл, `755` — программа или папка, `600` — секрет (ключ SSH);
- `-R` — со всем внутри. Большая `X` ставит `x` только папкам и тому, что уже запускалось: `chmod -R 755` сделал бы программой каждый файл.

`chmod 777` «чтобы заработало» открывает файл на запись всем. Обычно нужна правильная группа, а не 777.

## chown, chgrp — сменить владельца {#chown}

```console norun
$ sudo chown user:dialout /srv/logs/app.log
$ sudo chown -R www-data: /srv/site
$ sudo chgrp plc /srv/projects
```

Нужны права администратора. `имя:` с двоеточием — и основную группу этого пользователя. Прежде чем писать `-R`, проверьте путь: `chown -R … /` ломает систему.

## umask — права новых файлов {#umask}

```console
$ umask 022; touch a; mkdir d
$ umask 077; touch secret
$ stat -c '%a %n' a d secret
644 a
755 d
600 secret
```

Маска **вычитается**: файлы начинаются с 666, папки с 777. `022` — остальные только читают, `077` — всё закрыто от других. Действует до конца сеанса.

## setgid, sticky, setuid — особые права {#special}

```console
$ stat -c '%A %a %n' /tmp /usr/bin/passwd
drwxrwxrwt 1777 /tmp
-rwsr-xr-x 4755 /usr/bin/passwd
$ mkdir team && chmod 2775 team && stat -c '%A %a %n' team
drwxrwsr-x 2775 team
```

- **sticky** (`t`, 1000) на папке — удалять можно только свои файлы: так устроен `/tmp`;
- **setgid** (`s` у группы, 2000) на папке — новые файлы получают **группу папки**: общий каталог отдела;
- **setuid** (`s` у владельца, 4000) — программа работает от имени владельца файла, как `passwd`. На свои программы не ставьте: это дыра. На скрипты он не действует.

## id, groups, usermod — в каких я группах {#id}

```console
$ id -u root
0
$ getent group root
root:x:0:
```

```console norun
$ id
$ sudo usermod -aG dialout user
$ newgrp dialout
```

Доступ к устройствам дают группы: `dialout` — последовательные порты, `video` — камеры, `i2c`, `gpio` — выводы платы. `-aG` — **добавить** в группу; без `-a` пользователь выпадет из всех остальных. Новая группа действует после нового входа.

## sudo, su, sudoedit, visudo — от имени администратора {#sudo}

```console norun
$ sudo systemctl restart ssh
$ sudo -u www-data ls /srv/site
$ sudo -i
$ sudoedit /etc/fstab
$ sudo visudo -f /etc/sudoers.d/operator
```

- `sudo команда` спрашивает **ваш** пароль, `su` — пароль того, кем становитесь;
- `sudo -i` — оболочка администратора; выйти — `exit`. Лучше не сидеть в ней дольше нужного;
- `sudoedit` правит копию и ставит её на место: редактор не работает с правами root;
- правила пишут только через `visudo`: он не даст сохранить ошибку, из-за которой `sudo` перестал бы работать. Одна команда без пароля: `operator ALL=(root) NOPASSWD: /usr/bin/systemctl restart kiosk`.

## useradd, passwd, userdel — учётные записи {#useradd}

```console norun
$ sudo useradd -m -s /bin/bash -G dialout operator
$ sudo passwd operator
$ sudo passwd -l operator
$ sudo userdel -r operator
```

`-m` создаёт домашнюю папку, `-s` — оболочку, `-G` — группы. `passwd -l` запирает пароль, но вход по ключу SSH остаётся. `userdel -r` удаляет и домашнюю папку.

Для службы заводят отдельного пользователя без входа: `sudo useradd -r -s /usr/sbin/nologin myapp`.

```console
$ getent passwd root
root:x:0:0:root:/root:/bin/bash
$ awk -F: '$3 >= 1000 && $3 < 60000 {n++} END {print (n > 0 ? "there are ordinary users" : "none")}' /etc/passwd
there are ordinary users
```

Строка `/etc/passwd`: имя, `x` (пароль лежит в `/etc/shadow`), номер, номер группы, описание, домашняя папка, оболочка. Номера от 1000 — люди, меньше — службы.
