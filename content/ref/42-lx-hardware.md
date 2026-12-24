---
id: lx-hardware
title: Железо и порты
group: Скрипты и железо
branch: linux
track: main
summary: Что за машина, сообщения ядра, USB и правила udev, последовательный порт и RS-485, GPIO и I2C, CAN, сторожевой таймер.
---

Устройства видны как файлы в `/dev`, а их свойства — в `/sys`. Команды раздела требуют настоящего оборудования, поэтому большей частью здесь не выполнялись: проверьте имена портов и выводов по документации своей платы.

## uname, lscpu, /proc/cpuinfo — что за машина {#machine}

```console
$ uname -s
Linux
$ grep '^ID=' /etc/os-release
ID=ubuntu
```

```console norun
$ uname -a
$ lscpu
$ cat /etc/os-release
$ cat /proc/device-tree/model
$ sudo dmidecode -t system
$ cat /sys/class/thermal/thermal_zone0/temp
```

`uname -m`: `x86_64` — ПК, `aarch64` — 64-битная плата, `armv7l` — 32-битная. `/proc/device-tree/model` — название одноплатного компьютера. Температура — в тысячных градуса: `45000` — это 45 °C; около 80–85 °C процессор начинает замедляться.

## dmesg — сообщения ядра {#dmesg}

```console norun
$ sudo dmesg -T | tail -30
$ sudo dmesg -wT
$ sudo dmesg --level=err,warn
```

Первое место, куда смотреть, когда устройство «не видно». Приём: запустите `dmesg -w`, **воткните устройство** и читайте, что появится. Ничего не появилось — кабель, питание или порт. `device descriptor read/64, error -71` — плохой кабель или не хватает питания. `Under-voltage detected` на Raspberry Pi — слабый блок питания: от него же и «случайные» зависания.

## lsusb, lspci, lsmod, modprobe — устройства и драйверы {#lsusb}

```console norun
$ lsusb
$ lsusb -t
$ lspci -k
$ lsmod | grep ch341
$ sudo modprobe ch341
```

`lsusb` показывает пару `изготовитель:модель`, например `1a86:7523` — CH340. Есть в `lsusb`, но нет `/dev/ttyUSB0` — не загружен драйвер. `lspci -k` — какой драйвер занял плату. Загружать модуль при старте — строка с именем в `/etc/modules-load.d/имя.conf`, запретить — `blacklist имя` в `/etc/modprobe.d/`.

## udevadm, /etc/udev/rules.d — постоянное имя устройства {#udev}

`/dev/ttyUSB0` и `ttyUSB1` раздаются в порядке подключения и могут поменяться местами. Готовые неизменные имена уже есть: `ls -l /dev/serial/by-id/`. Своё имя даёт правило `/etc/udev/rules.d/99-machine.rules`:

```text
SUBSYSTEM=="tty", ATTRS{idVendor}=="0403", ATTRS{idProduct}=="6001", ATTRS{serial}=="A50285BI", SYMLINK+="plc", GROUP="dialout", MODE="0660"
```

```console norun
$ udevadm info -a -n /dev/ttyUSB0 | grep -E 'idVendor|idProduct|serial' | head -3
$ sudo udevadm control --reload && sudo udevadm trigger
$ ls -l /dev/plc
```

`==` — условие, `=` и `+=` — действие: перепутать легко. У дешёвых переходников CH340 нет серийного номера — их различают по разъёму: `KERNELS=="1-1.2"`.

## stty, picocom, minicom — последовательный порт {#serial}

```console norun
$ ls /dev/ttyUSB* /dev/ttyS* /dev/ttyACM*
$ stty -F /dev/ttyUSB0 9600 cs8 -parenb -cstopb raw -echo
$ stty -F /dev/ttyUSB0 -a
$ picocom -b 115200 /dev/ttyUSB0
$ xxd /dev/ttyUSB0
$ printf '\x01\x03\x00\x00\x00\x02\xc4\x0b' > /dev/ttyUSB0
```

- `ttyUSB` — переходник USB, `ttyACM` — платы вроде Arduino, `ttyS`, `ttyAMA` — встроенные порты;
- «Permission denied» — добавьте себя в группу `dialout` и войдите заново;
- «Device or resource busy» — порт занят: `sudo lsof /dev/ttyUSB0`. На Ubuntu им иногда завладевает `ModemManager`, а на платах — системная консоль;
- `raw` обязателен для двоичного обмена: иначе байты `0x0A`, `0x0D`, `0x11`, `0x13` исказятся;
- `-parenb` — без чётности, `parenb -parodd` — чётная, `cstopb` — два стоповых бита;
- выход из `picocom` — `Ctrl+A`, `Ctrl+X`.

Последняя строка — запрос Modbus RTU: чтение двух регистров устройства 1.

## RS-485 — передача по двум проводам {#rs485}

Переходник USB–RS-485 сам переключает передачу и приём — программе ничего делать не надо. Встроенному порту платы нужен вывод RTS для управления направлением; ядро делает это само, если драйвер умеет (`rs485-rts-active-high`, `linux,rs485-enabled-at-boot-time` в описании оборудования).

Если связи нет, проверяйте по порядку: A и B не перепутаны (попробуйте поменять), общий провод подключён, скорость, чётность и номер устройства совпадают, на концах линии стоят резисторы 120 Ом и только на концах. Ответ приходит, но с ошибками, — не те резисторы, длинные отводы или наводка от частотника.

## gpiodetect, gpioset, gpioget, gpiomon — выводы платы {#gpio}

```console norun
$ gpiodetect
$ gpioinfo gpiochip0
$ gpioget gpiochip0 17
$ gpioset --mode=time --sec=1 gpiochip0 27=1
$ gpiomon --num-events=3 gpiochip0 17
```

Пакет `gpiod`; так устроены команды версии 1, в версии 2 микросхему указывают через `-c`: `gpioget -c gpiochip0 17`. Номер линии — это **номер внутри микросхемы**, а не номер ножки разъёма: сверяйтесь со схемой платы. Прежний способ через `/sys/class/gpio` устарел.

> [!WARNING]
> Выводы плат рассчитаны на 3,3 В и несколько миллиампер. Реле, клапаны и сигналы 24 В — только через согласующую плату. После завершения `gpioset` состояние вывода не гарантировано: выход, от которого зависит безопасность, под Linux не отдают.

## i2cdetect, i2cget — датчики I2C {#i2c}

```console norun
$ i2cdetect -l
$ sudo i2cdetect -y 1
$ sudo i2cget -y 1 0x48 0x00 w
```

Пакет `i2c-tools`. `i2cdetect -y 1` рисует таблицу адресов шины 1; `UU` — адрес занят драйвером ядра. Пусто — проверьте питание, подтягивающие резисторы и включена ли шина в настройках платы. Слово `i2cget` приходит с переставленными байтами. Опрос всех адресов может сбить капризное устройство: на работающем станке не делайте.

## /boot, dtbo, overlays — включить порты платы {#overlay}

Одноплатный компьютер не узнаёт свои датчики и порты сам: ядру дают **описание оборудования** (*device tree*), а дополнения к нему — *overlay* — включают UART, I2C, SPI или CAN.

- Raspberry Pi: строки `dtoverlay=…`, `dtparam=i2c_arm=on` в `/boot/firmware/config.txt`;
- Armbian: `overlays=…` в `/boot/armbianEnv.txt` или меню `armbian-config`.

Перед правкой сохраните копию файла: ошибка может не дать плате загрузиться, и чинить придётся, вставив карту в другой компьютер. Применяется после перезагрузки.

## ip link, candump, cansend — шина CAN {#can}

```console norun
$ sudo ip link set can0 up type can bitrate 250000
$ candump can0
$ cansend can0 123#DEADBEEF
$ ip -details -statistics link show can0
```

CAN в Linux — сетевой интерфейс; программы — в пакете `can-utils`. Скорость у всех узлов одна. Состояние `BUS-OFF` — слишком много ошибок: не та скорость, нет резисторов 120 Ом на концах или на шине **нет второго узла**, который подтвердил бы приём. Вернуться самому — `restart-ms 100`. Проверить программу без железа — виртуальный `vcan`.

## watchdog, RuntimeWatchdogSec — перезагрузка при зависании {#watchdog}

```text
# /etc/systemd/system.conf.d/watchdog.conf
[Manager]
RuntimeWatchdogSec=20s
RebootWatchdogSec=2min
```

```console norun
$ ls -l /dev/watchdog*
$ sudo systemctl daemon-reexec
$ sudo wdctl
```

Аппаратный таймер перезагрузит плату, если `systemd` перестал его сбрасывать: система зависла совсем. Зависшую **программу** он не заметит — для неё `WatchdogSec` в её службе. Решите заранее, что сделает станок, пока плата перезагружается: выходы должны уйти в безопасное состояние без её участия.
