"""Выполняет команды из статей справочника о Linux в Ubuntu (WSL) и записывает или сверяет их вывод.

Запуск из корня учебника (нужен WSL с Ubuntu; права root не нужны и не используются):
    python tools/linux_check.py                 # сверить вывод во всех статьях content/ref/3*.md
    python tools/linux_check.py --fill          # записать настоящий вывод в блоки console
    python tools/linux_check.py --only lx-text  # только файлы, в имени которых есть подстрока

В статьях команды пишутся блоками:
    ```console          команды «$ …» и под ними вывод; выполняются и сверяются дословно
    ```console live     выполняются, но вывод зависит от машины и времени: --fill записывает его,
                        если под командами ещё ничего нет, а сверяется только, что команды отработали
    ```console norun    не выполняются: нужны права root, устройство или вторая машина
Продолжение команды на следующих строках начинается с «> » (как приглашение bash).

Все блоки одной статьи («## …») выполняются по порядку в одной оболочке bash, в пустой папке /tmp/lab,
которую скрипт создаёт и удаляет: файлы и переменные из первого блока видны в следующих. Имя
пользователя и компьютера в выводе заменяются на user и host: репозиторий публичный.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "content" / "ref"
BLOCK = re.compile(r"^```console([^\n]*)\n(.*?)^```[ \t]*$", re.M | re.S)
MARK = "@@lab@@"                  # отделяет вывод одной команды от другой
TIMEOUT = 60                      # секунд на все статьи одного файла


def split_commands(text):
    """Делит содержимое блока на команды: [(строки команды как в статье, текст для bash)]; вывод отбрасывает."""
    out = []
    for line in text.split("\n"):
        if line.startswith("$ "):
            out.append(([line], [line[2:]]))
        elif line.startswith("> ") and out and out[-1][2:] == () and len(out[-1][0]) == len(out[-1][1]):
            out[-1][0].append(line)
            out[-1][1].append(line[2:])
        elif out:
            # первая же строка вывода закрывает команду: дальше «> » — это уже вывод
            out[-1] = (out[-1][0], out[-1][1], True)
    return [(c[0], "\n".join(c[1])) for c in out]


def articles(text):
    """Статьи файла: [(начало, конец)] по строкам «## …»; вступление — тоже статья."""
    starts = [0] + [m.start() for m in re.finditer(r"^## ", text, re.M)]
    return [(a, b) for a, b in zip(starts, starts[1:] + [len(text)]) if b > a]


def bash_script(groups):
    """Скрипт bash: каждая группа команд — в своей оболочке и в новой пустой папке /tmp/lab.

    Команды передаются через heredoc в файл и выполняются eval — так cd и переменные сохраняются,
    а ошибка одной команды не останавливает остальные. stdout и stderr идут вместе, как на экране.
    """
    out = ["export LC_ALL=C.UTF-8 LANG=C.UTF-8 TZ=UTC PAGER=cat COLUMNS=100", "umask 022"]
    for commands in groups:
        out.append("(rm -rf /tmp/lab /tmp/lab.cmd; mkdir /tmp/lab /tmp/lab.cmd; cd /tmp/lab")
        for i, command in enumerate(commands):
            out.append(f"cat > /tmp/lab.cmd/{i} <<'LAB_END_OF_COMMAND'\n{command}\nLAB_END_OF_COMMAND")
        out.append(f"for lab_i in $(seq 0 {len(commands) - 1}); do")
        out.append('  eval "$(cat /tmp/lab.cmd/$lab_i)" 2>&1 </dev/null; lab_rc=$?')
        out.append(f'  printf "\\n{MARK} %s\\n" "$lab_rc"')
        out.append("done)")
    out.append("rm -rf /tmp/lab /tmp/lab.cmd")
    return "\n".join(out) + "\n"


def run(groups):
    """Выполняет группы команд в WSL. Возвращает [[(вывод, код возврата), …] для каждой группы]."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "lab.sh"
        path.write_text("echo \"$(id -un) $(hostname)\"\n" + bash_script(groups), encoding="utf-8", newline="\n")
        drive, rest = path.as_posix().split(":", 1)
        done = subprocess.run(["wsl.exe", "-d", "Ubuntu", "--", "bash", f"/mnt/{drive.lower()}{rest}"],
                              capture_output=True, timeout=TIMEOUT)
    text = done.stdout.decode("utf-8", errors="replace")
    first, _, text = text.partition("\n")
    user, host = first.split()
    text = re.sub(rf"\b{re.escape(user)}\b", "user", text)
    text = re.sub(rf"\b{re.escape(host)}\b", "host", text)
    # Сообщения самой оболочки начинаются с пути к временному скрипту — на экране там было бы «bash: »;
    # строка procps о «странном размере экрана» — следствие запуска без терминала.
    text = re.sub(r"^/mnt/\S*/lab\.sh: line \d+: ", "bash: ", text, flags=re.M)
    text = re.sub(r"^your \d+x\d+ screen size is bogus.*\n", "", text, flags=re.M)
    parts = re.split(rf"\n{MARK} (\d+)\n", text)
    results = list(zip(parts[0::2], map(int, parts[1::2])))
    out = []
    for commands in groups:
        out.append(results[:len(commands)])
        results = results[len(commands):]
    if any(len(r) != len(g) for r, g in zip(out, groups)):
        raise SystemExit("the shell stopped early:\n" + text[-1500:] + done.stderr.decode("utf-8", "replace")[-500:])
    return out


def process(path, fill):
    """Обрабатывает один файл; при fill переписывает блоки. Возвращает число расхождений."""
    raw = path.read_bytes().decode("utf-8")
    text = raw.replace("\r\n", "\n")
    plan, groups = [], []                       # plan: (номер группы, блок, вид, команды)
    for start, end in articles(text):
        commands = []
        for m in BLOCK.finditer(text, start, end):
            kind = m.group(1).strip()
            if kind not in ("", "live", "norun"):
                raise SystemExit(f"{path.name}: unknown option: console {kind}")
            cmds = split_commands(m.group(2))
            plan.append((len(groups), m, kind, cmds))
            if kind != "norun":
                commands += [c for _, c in cmds]
        groups.append(commands)
    results = run([g for g in groups if g])
    queue = {i: list(r) for i, r in zip([i for i, g in enumerate(groups) if g], results)}
    bad, edits = 0, []
    for group, m, kind, cmds in plan:
        if kind == "norun":
            continue
        lines = []
        for shown, _ in cmds:
            output, code = queue[group].pop(0)
            lines += shown + [l.rstrip() for l in output.rstrip("\n").split("\n")] if output.strip("\n") else shown
        new = "\n".join(lines) + "\n"
        old = m.group(2)
        empty = all(l.startswith(("$ ", "> ")) for l in old.strip("\n").split("\n"))
        if new != old and (kind == "" or (fill and empty)):
            if fill:
                edits.append((m.start(2), m.end(2), new))
            else:
                bad += 1
                print(f"DIFF {path.name}:{text[:m.start()].count(chr(10)) + 1}\n--- article\n{old}--- now\n{new}")
    for a, b, new in reversed(edits):
        text = text[:a] + new + text[b:]
    if edits:
        path.write_bytes((text.replace("\n", "\r\n") if "\r\n" in raw else text).encode("utf-8"))
    print(f"{path.name}: {sum(len(g) for g in groups)} commands, {len(edits)} blocks written, {bad} differences")
    return bad


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""
    folder = Path(sys.argv[sys.argv.index("--dir") + 1]) if "--dir" in sys.argv else REF
    files = [p for p in sorted(folder.glob("3*.md")) + sorted(folder.glob("4*.md")) if only in p.name]
    sys.exit(1 if sum(process(p, "--fill" in sys.argv) for p in files) else 0)


if __name__ == "__main__":
    main()
