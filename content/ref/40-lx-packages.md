---
id: lx-packages
title: Установка программ
group: Система
branch: linux
track: main
summary: Пакеты apt и dpkg, установка без интернета, обновления, программы Python, сборка из исходников.
---

Программы ставят **пакетами** из хранилища системы: пакет подписан, тянет нужные библиотеки и обновляется вместе со всеми. Здесь — Debian, Ubuntu, Armbian, Raspberry Pi OS. В Red Hat и Fedora то же делает `dnf`, в Alpine — `apk`.

## apt — найти, поставить, обновить {#apt}

```console norun
$ sudo apt update
$ apt search modbus
$ apt show libmodbus-dev
$ sudo apt install minicom
$ sudo apt upgrade
$ sudo apt remove minicom
$ sudo apt autoremove
```

- `apt update` обновляет **список** пакетов, `apt upgrade` — сами программы. Без первого — «Unable to locate package» и ошибки 404;
- `remove` оставляет файлы настроек, `purge` удаляет и их;
- `apt install -s …` — показать, что произойдёт, ничего не делая;
- `--no-install-recommends` — без необязательного: на маленьком диске разница велика;
- «Could not get lock» — идёт другое обновление: подождите, файл замка не удаляйте;
- `Release file is not valid yet` — неверные часы: проверьте `date`.

В скриптах — `apt-get -y`: у `apt` вывод может меняться.

## apt list, apt policy, apt-mark — что стоит и откуда {#aptlist}

```console
$ apt-cache policy bash | sed -n 1p
bash:
$ dpkg-query -W -f='${Status}\n' bash
install ok installed
$ apt-cache depends --installed bash | head -2
bash
  PreDepends: libc6
```

```console norun
$ apt list --upgradable
$ sudo apt-mark hold linux-image-current-rockchip64
$ sudo apt install nginx=1.24.0-2ubuntu7
```

`apt policy имя` — какая версия стоит, какая доступна и из какого хранилища. `apt-mark hold` запрещает обновлять пакет: так удерживают ядро, с которым заведомо работает станок; `unhold` снимает запрет.

## dpkg — пакеты по одному {#dpkg}

```console
$ dpkg -S /usr/bin/tar
tar: /usr/bin/tar
$ dpkg -L bash | grep -x /usr/bin/bash
/usr/bin/bash
$ dpkg --print-architecture
amd64
```

```console norun
$ sudo apt install ./driver_1.2_arm64.deb
$ sudo dpkg --configure -a
$ sudo apt -f install
```

- `-S файл` — из какого пакета файл, `-L пакет` — какие файлы он поставил, `-l` — список всех;
- свой `.deb` ставьте через `apt install ./файл`: он дотянет зависимости, `dpkg -i` — нет. `./` обязателен;
- архитектура должна совпасть: `amd64` — ПК, `arm64` — 64-битные платы, `armhf` — 32-битные;
- установка прервалась — две последние команды чинят.

## apt-get download, apt-offline — без интернета {#offline}

```console norun
$ apt-get download minicom
$ apt-get install --print-uris -y minicom | grep -o "http[^']*"
$ sudo apt install ./*.deb
```

Станок без выхода в сеть: на машине с интернетом и **той же версией системы и архитектурой** скачивают пакеты со всеми зависимостями, переносят на флешке и ставят `apt install ./*.deb`. Вторая команда, запущенная **на станке**, печатает адреса ровно того, чего там не хватает.

## /etc/apt/sources.list.d, gpg — стороннее хранилище {#repo}

```text
Types: deb
URIs: https://download.example.com/linux/ubuntu
Suites: noble
Components: stable
Signed-By: /etc/apt/keyrings/example.asc
```

Файл `/etc/apt/sources.list.d/example.sources`, ключ производителя — в `/etc/apt/keyrings/`. Стороннее хранилище может заменить системные пакеты своими, поэтому берите только нужные и от известных. Обновление системы на новый выпуск они нередко ломают.

## python3 -m venv, pipx — программы на Python {#venv}

```console
$ python3 -c 'import sys; print(sys.version_info >= (3, 8))'
True
$ python3 -m venv --without-pip env
$ env/bin/python -c 'import sys; print(sys.prefix != sys.base_prefix)'
True
```

```console norun
$ sudo apt install python3-venv
$ python3 -m venv ~/env && ~/env/bin/pip install pymodbus
$ pipx install esptool
```

`pip install` в систему теперь отвечает `externally-managed-environment`: системный Python нужен самой системе. Библиотеки ставят в **виртуальное окружение** — папку со своим Python; активировать её не обязательно, достаточно звать `env/bin/python`. Именно этот путь пишут в `ExecStart` службы. Готовые программы удобно ставить через `pipx`.

`sudo pip` и `--break-system-packages` ломают системные программы.

## make, configure, cmake — собрать из исходников {#build}

```console
$ printf 'hello: hello.c\n\tcc -o hello hello.c\n' > Makefile
$ printf '#include <stdio.h>\nint main(void) { puts("built"); return 0; }\n' > hello.c
$ make
cc -o hello hello.c
$ ./hello
built
$ make
make: 'hello' is up to date.
```

```console norun
$ sudo apt install build-essential cmake pkg-config
$ ./configure --prefix=/usr/local && make -j$(nproc) && sudo make install
$ cmake -B build && cmake --build build -j$(nproc) && sudo cmake --install build
```

Ошибка `foo.h: No such file or directory` — не хватает пакета `libfoo-dev`; найти его поможет `apt-file search foo.h`. Собранное кладут в `/usr/local`, чтобы не спорить с пакетами. После установки библиотеки — `sudo ldconfig`, иначе «cannot open shared object file».

## ldd — почему программа не запускается {#ldd}

```console
$ ldd /bin/ls | grep -o 'libc.so.6 => [^ ]*'
libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6
$ file -b /bin/ls | cut -d, -f1
ELF 64-bit LSB pie executable
$ printf '#!/no/such/shell\n' > x && chmod +x x && ./x; echo "code $?"
bash: ./x: cannot execute: required file not found
code 127
```

- `ldd программа` — нужные библиотеки; `not found` — какой не хватает;
- «Exec format error» — программа для другого процессора: проверьте `file`;
- «No such file or directory» у **существующего** файла — нет загрузчика или оболочки из первой строки. У скриптов из Windows причина обычно в `\r` на конце `#!/bin/bash`: исправит `sed -i 's/\r$//' файл`.
