---
id: lx-disk
title: Диски и архивы
group: Система
branch: linux
track: main
summary: Разделы и подключение, fstab, проверка, образ SD-карты, подкачка, архивы и контрольные суммы.
---

Диск → разделы → файловая система → папка, к которой она подключена. Имена: `/dev/sda` — SATA и USB, `/dev/nvme0n1` — NVMe, `/dev/mmcblk0` — SD-карта; разделы — `sda1`, `mmcblk0p1`.

## lsblk, blkid, findmnt — какие диски есть {#lsblk}

```console norun
$ lsblk -f
$ sudo blkid /dev/sdb1
$ findmnt /mnt/usb
```

```console
$ findmnt -n -o FSTYPE /proc
proc
```

`lsblk -f` — дерево дисков с файловыми системами, метками и точками подключения. **Имена меняются**: воткнули вторую флешку — и `sdb` стала `sdc`. Поэтому в настройках пишут `UUID` или метку. Перед опасной командой сверяйте **размер** диска.

## mount, umount — подключить и отключить {#mount}

```console norun
$ sudo mkdir -p /mnt/usb
$ sudo mount /dev/sdb1 /mnt/usb
$ sudo mount -o remount,ro /
$ sudo umount /mnt/usb
```

- Прежнее содержимое папки на время подключения не видно, но не пропадает;
- «target is busy» при отключении — кто-то держит файлы или стоит в этой папке: `fuser -v /mnt/usb`;
- флешку вынимайте после `umount`: запись идёт через кэш, и `sync` дожидается её конца;
- у FAT и exFAT нет владельцев: укажите `-o uid=1000,gid=1000`;
- система вдруг стала «Read-only» — ядро заметило ошибки диска: смотрите `dmesg`, карта памяти, скорее всего, умирает.

## /etc/fstab — подключать при загрузке {#fstab}

```text
# what                                     where      type  options                        dump pass
UUID=2f1c9c1e-0b6d-4a55-9f3e-5f0f7f6f1b11  /data      ext4  defaults,noatime,nofail        0    2
//192.168.1.5/share                        /mnt/nas   cifs  credentials=/etc/nas.cred,nofail,x-systemd.automount  0  0
tmpfs                                      /var/tmp/x tmpfs size=64M                       0    0
```

```console norun
$ sudo findmnt --verify
$ sudo systemctl daemon-reload
$ sudo mount -a
```

> [!WARNING]
> Ошибка в `fstab` может остановить загрузку. Для всего, кроме корня, пишите **`nofail`** и проверяйте `findmnt --verify` и `mount -a` **до** перезагрузки.

`noatime` не записывает время чтения — меньше износ SD-карты. Пароль сетевой папки держат в отдельном файле с правами 600.

## mkfs, fsck, tune2fs — создать и проверить файловую систему {#mkfs}

```console
$ truncate -s 20M disk.img
$ /usr/sbin/mkfs.ext4 -q -L data disk.img
$ file disk.img | grep -o 'ext4 filesystem data'
ext4 filesystem data
$ /usr/sbin/blkid -s LABEL -o value disk.img
data
$ /usr/sbin/e2fsck -f -n disk.img 2>/dev/null | tail -1 | cut -d' ' -f1-3
data: 11/5120 files
```

`mkfs` **стирает** раздел без вопросов. Потренироваться можно на файле, как здесь. `ext4` — обычный выбор; `vfat` и `exfat` — чтобы читалось в Windows.

`fsck` запускают только на **отключённом** разделе: на работающем он его испортит. Корень проверяется при загрузке. `ext4` держит 5 % места для администратора — на диске с данными уменьшите: `sudo tune2fs -m 1 /dev/sdb1`.

## fdisk, parted — разделы {#fdisk}

```console norun
$ sudo fdisk -l /dev/sdb
$ sudo fdisk /dev/sdb
$ sudo growpart /dev/mmcblk0 1 && sudo resize2fs /dev/mmcblk0p1
```

В `fdisk`: `p` — показать, `n` — новый, `d` — удалить, `g` — новая таблица GPT. Ничего не записывается, пока не нажать **`w`**; `q` — выйти без изменений. Последняя строка растягивает раздел и файловую систему на всю карту — после записи образа на карту побольше.

## dd — образ диска и SD-карты {#dd}

```console
$ dd if=/dev/zero of=zero.bin bs=1M count=2 status=none
$ stat -c %s zero.bin
2097152
```

```console norun
$ sudo dd if=image.img of=/dev/sdX bs=4M conv=fsync status=progress
$ sudo dd if=/dev/sdX bs=4M status=progress | gzip > card.img.gz
$ gunzip -c card.img.gz | sudo dd of=/dev/sdX bs=4M conv=fsync status=progress
```

> [!WARNING]
> `of=` — диск, который будет **стёрт** целиком. Ошибка в одной букве уничтожает систему. Сверьте `lsblk` до и после того, как вставили карту.

Пишут на весь диск (`sdX`), а не на раздел (`sdX1`), и предварительно отключают его разделы. `conv=fsync` дождётся настоящей записи. Копию снимайте с карты, на которой система **не работает**. Умирающий диск копирует `ddrescue`.

## swapon, sysctl — подкачка {#swap}

```console norun
$ sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile
$ sudo mkswap /swapfile && sudo swapon /swapfile
$ swapon --show
$ sudo sysctl vm.swappiness=10
```

Подкачка спасает от нехватки памяти ценой скорости. Чтобы осталась после перезагрузки, нужна строка в `fstab`: `/swapfile none swap sw 0 0`. На SD-карте подкачка быстро её изнашивает: лучше `zram` — сжатая память. Постоянные настройки ядра — файл в `/etc/sysctl.d/`.

## smartctl — здоровье диска {#smart}

```console norun
$ sudo smartctl -H -A /dev/sda
$ sudo smartctl -t short /dev/sda
```

Пакет `smartmontools`. Плохие признаки: растут `Reallocated_Sector_Ct` и `Current_Pending_Sector`, у SSD `Percentage Used` близко к 100. У SD-карт такого отчёта нет: следите за ошибками `mmc` в `dmesg`.

## tar — архив папки {#tar}

```console
$ mkdir -p proj/src && echo 1 > proj/src/a.c && echo 2 > proj/README && echo 3 > proj/x.o
$ tar -czf proj.tar.gz --exclude='*.o' proj
$ tar -tf proj.tar.gz | sort
proj/
proj/README
proj/src/
proj/src/a.c
$ mkdir out && tar -xf proj.tar.gz -C out
$ ls out/proj
README
src
$ tar -xOf proj.tar.gz proj/README
2
```

`c` создать, `x` распаковать, `t` показать; `f` — имя архива **сразу после**; `z` gzip, `J` xz, `--zstd`; при распаковке сжатие определяется само. `-C папка` — куда, `v` — показывать.

Чужой архив сначала посмотрите (`-t`): он может высыпать файлы прямо в текущую папку. Для копии системы добавьте `--numeric-owner` и распаковывайте от администратора, чтобы сохранились владельцы.

## gzip, xz, zstd, zip — сжать файл {#gzip}

```console
$ seq 1 20000 > n.txt
$ gzip -k n.txt && xz -k n.txt
$ ls n.txt*
n.txt
n.txt.gz
n.txt.xz
$ [ $(stat -c %s n.txt.xz) -lt $(stat -c %s n.txt.gz) ] && echo "xz is smaller"
xz is smaller
$ zcat n.txt.gz | tail -1
20000
$ gzip -t n.txt.gz && echo intact
intact
```

Сжимают **один** файл и удаляют исходный, если не дать `-k`. `gzip` — быстро и есть везде, `xz` — меньше, но медленно, `zstd` — быстро и компактно. Для журналов: `zcat`, `zgrep`, `zless`. Архив для Windows — `zip -r архив.zip папка`, `unzip -l` — посмотреть.

## sha256sum, md5sum — файл не изменился {#sha}

```console
$ echo firmware > fw.bin
$ sha256sum fw.bin > SHA256SUMS
$ sha256sum -c SHA256SUMS
fw.bin: OK
$ echo x >> fw.bin
$ sha256sum -c SHA256SUMS 2>/dev/null; echo "code $?"
fw.bin: FAILED
code 1
```

Сравнивайте после скачивания, копирования на флешку и перед прошивкой. `md5sum` ловит случайную порчу, но не подмену. Совпадение суммы, взятой с того же сайта, что и файл, не защищает от взлома сайта — для этого подписи (`gpg --verify`).
