---
id: lx-process
title: Процессы
group: Система
branch: linux
track: main
summary: Что запущено, кто занял процессор и память, остановить, оставить работать, задать приоритет.
---

Процесс — работающая программа; у него есть номер **PID** и родитель **PPID**. Первый процесс, номер 1, — `systemd`.

## ps, pgrep — что запущено {#ps}

```console
$ ps -p 1 -o pid,ppid,user,comm
    PID    PPID USER     COMMAND
      1       0 root     systemd
$ sleep 300 &
$ pgrep -c -x sleep | grep -c '[1-9]'
1
$ ps -o comm,args -C sleep | tail -1
sleep           sleep 300
$ kill %1
```

- `ps aux` — все процессы: владелец, `%CPU`, `%MEM`, `RSS` — занятая память в КБ, `STAT`;
- `ps -ef --forest` — деревом, кто кого запустил;
- `ps -eo pid,etime,rss,comm --sort=-rss | head` — самые прожорливые по памяти;
- `pgrep -af слово` — найти по имени вместе с командной строкой.

Буквы `STAT`: `R` работает, `S` ждёт, `D` ждёт диск или устройство (не убивается), `Z` — «зомби»: завершился, а родитель этого не заметил, `T` остановлен.

## top, htop — вживую {#top}

```console norun
$ top
$ top -b -n 1 | head -15
$ htop
```

В `top`: `P` — по процессору, `M` — по памяти, `1` — каждое ядро, `k` — убить, `q` — выйти. `-b -n 1` — один снимок текстом, для журнала.

**Load average** — сколько процессов в среднем работает **или ждёт диск** за 1, 5 и 15 минут. Сравнивайте с числом ядер (`nproc`): 4 на четырёх ядрах — занято полностью, 12 — очередь. Высокая нагрузка при свободном процессоре значит, что ждут диск: смотрите `wa` в строке `%Cpu`.

## kill, pkill, killall — остановить {#kill}

```console
$ sleep 300 & pid=$!
$ kill $pid; wait $pid; echo "code $?"
code 143
$ (sleep 300 & kill -9 $!; wait $!) 2>/dev/null; echo "code $?"
code 137
$ kill -l 15 9 2 1
TERM
KILL
INT
HUP
```

| Сигнал | Смысл |
|---|---|
| `TERM` (15) | вежливая просьба, по умолчанию: программа сохранит данные и выйдет |
| `INT` (2) | как `Ctrl+C` |
| `HUP` (1) | терминал закрыт; многие службы перечитывают настройки |
| `KILL` (9) | убить сразу: ничего не сохранится, временные файлы останутся |
| `STOP`, `CONT` | заморозить и продолжить |

Сначала `kill PID`, подождать несколько секунд, и только потом `kill -9`. Код возврата убитой — 128 + номер сигнала. `pkill -f шаблон` убивает по командной строке: сначала посмотрите тем же `pgrep -af шаблон`.

## &, jobs, fg, bg, nohup — фоновая работа {#jobs}

```console
$ sleep 100 &
$ jobs | sed 's/  */ /g'
[1]+ Running sleep 100 &
$ kill %1; wait 2>/dev/null; echo done
done
```

- `команда &` — запустить в фоне; `Ctrl+Z` — приостановить, `bg` — продолжить в фоне, `fg` — вернуть;
- при закрытии терминала фоновые программы обычно гибнут. `nohup команда > журнал 2>&1 &` переживёт, `disown` отвязывает уже запущенную;
- для долгой работы по SSH удобнее `tmux`, а для постоянной нужна служба `systemd`.

## tmux — сеанс, который не рвётся {#tmux}

```console norun
$ tmux new -s work
$ tmux ls
$ tmux attach -t work
```

Связь оборвалась — программы внутри работают, и к ним возвращаются через `attach`. Клавиши — после `Ctrl+B`: `d` — отсоединиться, `c` — новое окно, `n` — следующее, `%` и `"` — разделить, стрелки — перейти, `[` — листать назад (`q` — выйти).

## nice, renice, chrt, taskset — приоритет {#nice}

```console
$ nice -n 10 bash -c 'nice'
10
$ nice -n -5 true
nice: cannot set niceness: Permission denied
$ taskset -c 0 bash -c 'taskset -cp $$' | sed 's/.*list: /cores: /'
cores: 0
$ chrt -p $$ | sed -n '1s/.*policy: //p'
SCHED_OTHER
```

`nice` — от −20 (важнее всех) до 19 (уступает всем); уменьшать может только администратор. `ionice -c3` — читать диск, лишь когда он свободен: для резервных копий.

`chrt -f 50 программа` — режим **реального времени**: вытесняет обычные процессы. Зациклившаяся программа в нём может намертво занять ядро. `taskset -c 3` привязывает к ядру.

Обычный Linux не гарантирует срок ответа: за миллисекундами в станке следит ПЛК или микроконтроллер, а не программа под Linux.

## free, uptime — память и время работы {#free}

```console live
$ free -h
               total        used        free      shared  buff/cache   available
Mem:            15Gi       569Mi        14Gi       3.5Mi       398Mi        14Gi
Swap:          4.0Gi          0B       4.0Gi
$ uptime
 10:15:15 up 0 min,  1 user,  load average: 0.00, 0.00, 0.00
```

Смотрите столбец **available**, а не `free`: свободную память система занимает под кэш файлов (`buff/cache`) и отдаёт по первому требованию. Плохо, когда мал `available` и растёт `Swap used`.

Память кончилась совсем — ядро убивает самый прожорливый процесс: `journalctl -k | grep -i 'out of memory'`.

## lsof, fuser — кто держит файл или порт {#lsof}

```console
$ sleep 100 < /etc/hostname &
$ lsof -t /etc/hostname | wc -l
1
$ kill %1
```

```console norun
$ sudo lsof -i :502
$ sudo lsof /dev/ttyUSB0
$ sudo lsof +L1
$ fuser -v /mnt/usb
```

- `-i :порт` — какая программа слушает порт;
- имя устройства — кто занял последовательный порт («Device or resource busy»);
- `+L1` — удалённые, но открытые файлы: место на диске они ещё занимают;
- `fuser -v папка` — почему диск не отключается («target is busy»).

## timeout, watch, time — ограничить, повторять, измерить {#timeout}

```console
$ timeout 1 sleep 5; echo "code $?"
code 124
```

```console live
$ time seq 1 1000000 | wc -l
1000000

real	0m0.014s
user	0m0.004s
sys	0m0.013s
```

```console norun
$ watch -n 1 -d 'ip -br addr'
```

`timeout` убивает программу через заданное время, код 124 — не успела. `watch` перезапускает команду каждую секунду, `-d` подсвечивает изменения. `time`: `real` — прошло по часам, `user` и `sys` — занимала процессор.
