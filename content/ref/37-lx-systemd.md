---
id: lx-systemd
title: Службы, журнал, расписание
group: Система
branch: linux
track: main
summary: Управлять службами, сделать службу из своей программы, читать журнал, запускать по расписанию, время и выключение.
---

`systemd` запускает систему и следит за службами. Каждая описана файлом-**юнитом**: службы `.service`, расписания `.timer`, подключения дисков `.mount`.

## systemctl — управлять службами {#systemctl}

```console norun
$ systemctl status ssh
$ sudo systemctl restart ssh
$ sudo systemctl enable --now myapp
$ sudo systemctl disable --now myapp
$ systemctl --failed
$ systemctl list-units --type=service --state=running
```

- `start`, `stop`, `restart` — **сейчас**; `enable`, `disable` — **при загрузке**. Это разное: `enable` без `--now` ничего не запустит;
- `reload` — перечитать настройки, не останавливаясь (умеют не все);
- `mask` — запретить запуск совсем, даже другими службами;
- `status` — состояние, PID и последние строки журнала.

```console
$ systemctl is-active systemd-journald
active
$ systemctl is-active no-such-service; echo "code $?"
inactive
code 4
```

В скриптах проверяйте `is-active` и `is-enabled`: их ответ предназначен для программ.

## /etc/systemd/system — служба из своей программы {#unit}

Файл `/etc/systemd/system/myapp.service`:

```text
[Unit]
Description=Data logger
After=network-online.target
Wants=network-online.target

[Service]
User=myapp
WorkingDirectory=/opt/myapp
ExecStart=/usr/bin/python3 -u /opt/myapp/main.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```console norun
$ sudo systemctl daemon-reload
$ sudo systemctl enable --now myapp
$ journalctl -u myapp -f
```

- Путь в `ExecStart` — **полный**; это не оболочка: `|`, `>`, `&&` не работают (нужны — `/bin/sh -c '…'`);
- `After` задаёт порядок, но не требует запуска; за это отвечают `Wants` и `Requires`;
- `-u` у Python — печатать сразу, иначе строки журнала задержатся;
- исправили файл — `daemon-reload`, потом `restart`;
- переменные: `Environment=MODE=prod` или `EnvironmentFile=/etc/myapp.env`.

Чужой юнит не правят, а дополняют: `sudo systemctl edit ssh` — создаст добавку, которая переживёт обновление пакета. Проверка файла — `systemd-analyze verify файл`:

```console
$ printf '[Service]\nExecStart=main.py\n' > bad.service
$ systemd-analyze verify ./bad.service 2>&1 | head -1 | cut -c1-90
bad.service: Command main.py is not executable: No such file or directory
```

Чтобы зависшую программу тоже перезапускали, добавьте `WatchdogSec=30` и `Type=notify`: программа должна регулярно сообщать, что жива (`sd_notify`, `WATCHDOG=1`).

## journalctl — журнал {#journalctl}

```console norun
$ journalctl -u myapp -n 50 --no-pager
$ journalctl -u myapp -f
$ journalctl -b -p err
$ journalctl -b -1 -e
$ journalctl --since '2026-12-24 08:00' --until '09:30'
$ journalctl -k
```

| Параметр | Что показывает |
|---|---|
| `-u служба` | только её |
| `-f` | новое по мере появления |
| `-b`, `-b -1` | с этой загрузки, с прошлой: почему перезагрузилось |
| `-p err` | ошибки и серьёзнее |
| `-k` | сообщения ядра, как `dmesg` |
| `-o short-iso` | с полной датой |

Прошлые загрузки видны, только если журнал хранится на диске: должна существовать папка `/var/log/journal`. На платах с SD-картой журнал нередко держат в памяти, и после отключения питания он пропадает.

Размер ограничивают `SystemMaxUse=200M` в `/etc/systemd/journald.conf`, почистить сейчас — `sudo journalctl --vacuum-size=200M`.

## logger — своя запись в журнал {#logger}

```console norun
$ logger -t backup -p user.err 'disk is full'
$ journalctl -t backup -n 1
```

`-t` — метка, `-p` — важность. Всё, что служба печатает на экран, попадает в журнал и так.

## .timer, OnCalendar — запуск по расписанию {#timer}

Рядом с `backup.service` (у него `Type=oneshot`) кладут `backup.timer`:

```text
[Timer]
OnCalendar=*-*-* 02:30
Persistent=true

[Install]
WantedBy=timers.target
```

Включают **таймер**, а не службу: `sudo systemctl enable --now backup.timer`. `Persistent=true` — выполнить пропущенное, если в 2:30 компьютер был выключен. `OnBootSec=2min` и `OnUnitActiveSec=10min` — через время после загрузки и повторять. Список — `systemctl list-timers`.

Расписание проверяют заранее:

```console
$ systemd-analyze calendar --base-time='2026-12-24 12:00' 'Mon..Fri 07:45' | grep -E 'Normalized|Next'
Normalized form: Mon..Fri *-*-* 07:45:00
    Next elapse: Fri 2026-12-25 07:45:00 UTC
$ systemd-analyze calendar --base-time='2026-12-24 12:00' '*:0/15' | grep -E 'Normalized|Next'
Normalized form: *-*-* *:00/15:00
    Next elapse: Thu 2026-12-24 12:15:00 UTC
```

## crontab, cron — расписание по-старому {#cron}

```console norun
$ crontab -e
$ crontab -l
```

```text
# minute hour day month weekday  command
30 2 * * *      /usr/local/bin/backup.sh >> /var/log/backup.log 2>&1
*/15 * * * 1-5  /usr/local/bin/poll.sh
@reboot         /usr/local/bin/start.sh
```

Три причины, почему «в терминале работает, а в cron нет»: другой `PATH` (пишите полные пути), другая текущая папка, а знак `%` надо писать как `\%`. Пропущенный запуск cron не повторит.

## timedatectl, date, hostnamectl — часы и имя {#date}

```console
$ date -d '2026-12-24 15:04:05 UTC' '+%Y-%m-%d %H:%M:%S %s'
2026-12-24 15:04:05 1798124645
$ date -d @1798124645 -Is
2026-12-24T15:04:05+00:00
$ date -d '2026-12-24 +10 days' +%F
2027-01-03
$ TZ=Europe/Riga date -d '2026-12-24 12:00 UTC' '+%H:%M %Z'
14:00 EET
```

```console norun
$ timedatectl
$ sudo timedatectl set-timezone Europe/Riga
$ sudo timedatectl set-ntp true
$ sudo hostnamectl hostname machine-7
```

У одноплатных компьютеров часто нет часов с батарейкой: без сети время после включения неверное. Тогда ошибаются журналы, расписания и проверка сертификатов (`apt` и `curl` отказывают).

## reboot, shutdown, systemd-analyze — загрузка и выключение {#reboot}

```console norun
$ sudo systemctl reboot
$ sudo shutdown -h +10 'maintenance'
$ sudo shutdown -c
$ systemd-analyze blame | head
$ systemd-analyze critical-chain
$ last -x reboot | head -3
```

`shutdown -h +10` — через 10 минут, `-c` — отменить. `systemd-analyze blame` показывает, какие службы запускались дольше всех, `critical-chain` — какая цепочка задержала загрузку.

Удалённую машину перезагружайте, только если рядом есть человек: не поднявшуюся вернёт лишь питание. Перед этим проверьте `/etc/fstab` командой `sudo findmnt --verify`.
