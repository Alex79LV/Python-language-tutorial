---
id: lx-net
title: Сеть и SSH
group: Система
branch: linux
track: main
summary: Адреса и маршруты, проверить связь по шагам, постоянный адрес, SSH с ключами, копирование, скачивание, защита портов.
---

## ip — адреса, интерфейсы, маршруты {#ip}

```console norun
$ ip -br addr
$ ip route
$ ip neigh
$ sudo ip addr add 192.168.1.50/24 dev eth0
$ sudo ip link set eth0 up
$ ip -s link show eth0
```

```console
$ ip -br addr show lo | tr -s ' '
lo UNKNOWN 127.0.0.1/8 10.255.255.254/32 ::1/128
$ ip route get 127.0.0.1 | head -1 | sed 's/ uid.*//'
local 127.0.0.1 dev lo src 127.0.0.1
```

- `ip -br addr` — коротко: имя, состояние, адреса. `eth0`, `enp3s0`, `end0` — провод, `wlan0`, `wlp2s0` — Wi-Fi, `lo` — сам себе;
- `default via …` в `ip route` — шлюз; нет такой строки — нет выхода в интернет;
- `ip neigh` — кто виден в своей сети и их MAC-адреса; `FAILED` — не отвечает;
- изменения командой `ip` **исчезают после перезагрузки**: удобно для пробы.

Старые `ifconfig`, `route`, `arp`, `netstat` заменены на `ip` и `ss`.

## ping, getent, resolvectl, traceroute — проверить связь {#ping}

```console
$ ping -c 1 -W 1 127.0.0.1 | sed -n 2p | sed 's/time=.*/time=.../'
64 bytes from 127.0.0.1: icmp_seq=1 ttl=64 time=...
$ getent hosts localhost | tr -s ' '
::1 localhost
```

Идите от близкого к далёкому — первое, что не ответило, и сломано:

1. `ip -br addr` — есть ли адрес, поднят ли интерфейс (`UP`);
2. `ping` шлюза — работает ли кабель и своя сеть;
3. `ping -c 3 1.1.1.1` — есть ли интернет;
4. `getent hosts debian.org` — работает ли DNS. Адреса отвечают, а имена нет — виноват он: смотрите `resolvectl status`;
5. порт нужной службы — следующая статья.

Не всякое устройство отвечает на `ping`: молчание ещё не значит, что его нет.

## ss, nc — порты {#ss}

```console
$ (timeout 2 nc -l 127.0.0.1 5020 > got.txt &) ; sleep 0.5
$ ss -Hltn 'sport = :5020' | awk '{print $1, $4}'
LISTEN 127.0.0.1:5020
$ echo hello | nc -q 1 127.0.0.1 5020; cat got.txt
hello
$ nc -z -w 1 127.0.0.1 5021; echo "code $?"
code 1
```

- `ss -tlnp` — какие порты слушают и какие программы (чужие видно с `sudo`); `-u` — UDP, без `-l` — открытые соединения;
- `127.0.0.1:5020` — служба доступна только с этой машины, `0.0.0.0:5020` — отовсюду;
- `nc -zv адрес 502` — открыт ли порт. «Connection refused» — машина есть, службы нет; ожидание без ответа — пакет не дошёл или его отбросил фильтр;
- Modbus TCP — 502, SSH — 22, HTTP — 80 и 443, OPC UA — 4840.

## netplan, nmcli, systemd-networkd — постоянный адрес {#static}

Чем управляется сеть, зависит от системы; двух хозяев сразу быть не должно.

**Ubuntu Server** — файл `/etc/netplan/*.yaml`, отступы — пробелами:

```text
network:
  version: 2
  ethernets:
    eth0:
      addresses: [192.168.1.50/24]
      routes:
        - to: default
          via: 192.168.1.1
      nameservers:
        addresses: [192.168.1.1]
```

**Рабочий стол, Raspberry Pi OS** — NetworkManager. **Armbian, Debian без рабочего стола** — бывает `systemd-networkd`, файл `/etc/systemd/network/10-eth0.network`:

```text
[Match]
Name=eth0

[Network]
Address=192.168.1.50/24
Gateway=192.168.1.1
DNS=192.168.1.1
```

```console norun
$ sudo netplan try
$ nmcli device status
$ sudo nmcli con mod "Wired connection 1" ipv4.addresses 192.168.1.50/24 ipv4.method manual
$ sudo nmcli con up "Wired connection 1"
$ networkctl status eth0
```

> [!WARNING]
> Меняя сеть по SSH, можно отрезать себя от машины. `netplan try` сам вернёт старое через 120 секунд, если не подтвердить. С другими способами заранее поставьте откат: `sudo shutdown -r +5` — и отмените `sudo shutdown -c`, когда вошли по новому адресу (правку до проверки делайте временной, командой `ip`).

В сети станка обычно нет DHCP и шлюза: адрес задают вручную, строку `Gateway` не пишут.

## ssh — войти на другую машину {#ssh}

```console norun
$ ssh user@192.168.1.50
$ ssh -p 2222 user@host 'uptime; df -h /'
$ ssh -L 8080:localhost:80 user@host
$ ssh -J user@gateway user@192.168.10.5
```

- С командой в конце — выполнить её и выйти;
- `-L 8080:localhost:80` — веб-страница той машины откроется здесь как `localhost:8080`;
- `-J` — через промежуточную машину;
- сеанс завис — `Enter`, `~`, `.` разрывают его.

Частые машины записывают в `~/.ssh/config` — и пишут просто `ssh press`:

```text
Host press
    HostName 192.168.1.50
    User operator
    IdentityFile ~/.ssh/id_ed25519
    ServerAliveInterval 30
```

«REMOTE HOST IDENTIFICATION HAS CHANGED» — ключ машины другой. Если её переустановили — `ssh-keygen -R адрес`; если нет — разберитесь, туда ли вы подключаетесь.

## ssh-keygen, ssh-copy-id — вход по ключу {#sshkey}

```console
$ ssh-keygen -q -t ed25519 -N '' -C laptop -f key
$ ls key*
key
key.pub
$ stat -c '%a %n' key
600 key
$ cut -d' ' -f1,3 key.pub
ssh-ed25519 laptop
```

```console norun
$ ssh-copy-id -i ~/.ssh/id_ed25519.pub user@192.168.1.50
```

Два файла: **закрытый** ключ остаётся у вас и никому не передаётся, **открытый** (`.pub`) дописывается на той стороне в `~/.ssh/authorized_keys`. Для ключа, которым входит человек, задайте пароль: здесь он пустой только ради примера.

Просит пароль, хотя ключ скопирован, — почти всегда права: папка `~/.ssh` — 700, `authorized_keys` — 600, домашняя папка не открыта на запись другим. Подробности покажет `ssh -v`.

Убедившись, что ключ работает, вход по паролю выключают: `PasswordAuthentication no` в `/etc/ssh/sshd_config.d/`. Старый сеанс не закрывайте, пока не войдёте новым.

## scp, rsync — копировать между машинами {#rsync}

```console
$ mkdir -p src/sub && echo 1 > src/a.txt && echo 2 > src/sub/b.txt && echo tmp > src/x.tmp
$ rsync -a --exclude='*.tmp' src/ copy/
$ find copy -type f | sort
copy/a.txt
copy/sub/b.txt
$ rm src/a.txt
$ rsync -a --delete --dry-run -i --exclude='*.tmp' src/ copy/ | grep deleting
*deleting   a.txt
```

```console norun
$ scp report.pdf user@host:/tmp/
$ scp -r user@host:/var/log/myapp ./logs
$ rsync -avz --partial project/ user@host:/srv/project/
```

`rsync` передаёт только изменённое и продолжает после обрыва (`--partial`).

- **Косая черта в конце источника важна**: `src/` — содержимое папки, `src` — сама папка;
- `--delete` удаляет на той стороне лишнее. Сначала всегда `--dry-run`: перепутанные местами источник и цель сотрут данные;
- `-a` — с правами и временем, `-v` — показывать, `-z` — сжимать.

## curl, wget — скачать и проверить веб-адрес {#curl}

```console
$ echo '{"speed": 120}' > status.json
$ (timeout 5 python3 -m http.server 8099 --bind 127.0.0.1 >/dev/null 2>&1 &) ; sleep 1
$ curl -s http://127.0.0.1:8099/status.json
{"speed": 120}
$ curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8099/none
404
$ curl -sf http://127.0.0.1:8099/none; echo "code $?"
code 22
```

```console norun
$ curl -fLO https://example.com/file.tar.gz
$ curl -X POST -H 'Content-Type: application/json' -d '{"on": true}' http://192.168.1.60/api
$ wget -c https://example.com/big.iso
```

- `-f` — считать ответ 404 или 500 ошибкой: **в скриптах обязателен**, иначе вместо файла сохранится страница с ошибкой;
- `-L` — идти по перенаправлениям, `-O` — сохранить под тем же именем, `-I` — только заголовки, `-m 10` — не дольше 10 секунд;
- `wget -c` — докачать.

Команду вида `curl … | sudo bash` из интернета сначала скачайте и прочитайте.

## ufw, nft — закрыть лишние порты {#ufw}

```console norun
$ sudo ufw allow OpenSSH
$ sudo ufw allow from 192.168.1.0/24 to any port 502 proto tcp
$ sudo ufw enable
$ sudo ufw status numbered
$ sudo nft list ruleset
```

Сначала **разрешите SSH**, потом включайте — иначе потеряете доступ. По умолчанию входящее закрыто, исходящее открыто. `ufw` — простая оболочка в Ubuntu; в Red Hat — `firewall-cmd`; под ними `nftables`.

Modbus, OPC UA без защиты и веб-панели станков не умеют проверять, кто к ним пришёл: не открывайте их в интернет, доступ — через VPN или SSH.

## tcpdump — посмотреть пакеты {#tcpdump}

```console norun
$ sudo tcpdump -ni eth0 port 502
$ sudo tcpdump -ni eth0 -w trace.pcap host 192.168.1.10
```

`-n` — не превращать адреса в имена, `-i` — интерфейс, `-X` — с содержимым. Файл `-w` открывают в Wireshark на своём компьютере. Так видно, уходит ли запрос и приходит ли ответ, — спор «виновата программа или сеть» решается за минуту.
