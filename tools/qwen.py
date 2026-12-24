"""Побочные задания локальным моделям qwen3.5:9b и qwen4:35b-a3b через Ollama (http://127.0.0.1:11434).

Модель черновая: её ответы — сырьё для учебника, а не готовый текст. Всё, что из них попадает
в уроки, проходит обычную проверку (`python build.py --check`, /tests/) и просмотр.

Запуск:
    python tools/qwen.py "вопрос"                  # один вопрос, ответ в stdout
    python tools/qwen.py -f prompt.txt             # вопрос из файла (UTF-8)
    python tools/qwen.py -f prompt.txt -o out.md   # ответ в файл
    python tools/qwen.py --think "вопрос"          # с рассуждением модели (дольше)
    python tools/qwen.py -m qwen4 "вопрос"         # большая модель: точнее, но занимает почти всю память
    python tools/qwen.py --ping                    # есть ли сервер и модель, скорость

Сеть: только локальный сервер Ollama, наружу ничего не уходит.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

OLLAMA = "http://127.0.0.1:11434"
MODEL = "qwen3.5:9b"
BIG_MODEL = "qwen4:35b-a3b"
TIMEOUT = 3600         # секунд на ответ: рассуждение на 9 токенах в секунду идёт десятки минут

# Сколько из 32 слоёв модели держать на видеокарте (Quadro T1000, 4 ГБ). Другие программы занимают
# на ней всего около 0,13 ГБ (tools/gpu-free.ps1 показывает, кто именно); почти всё остальное —
# слои модели и рабочие буферы самой Ollama. Замер 28.11.2026, генерация, токенов в секунду:
# автоматический выбор Ollama — 4,2 (кладёт на видеокарту всего 1,5 ГБ), только процессор — 4,7,
# 16 слоёв — 7,0, 20 — 8,5, 22 — 7,5…9,1 (от замера к замеру), 24 — 8,0, 26 — 5,9, все 33 — 3,7.
# Больше ~22 слоёв видеопамять переполняется, драйвер выносит часть в общую память, и становится
# медленнее; меньший num_batch (256, 128, 64) это не исправляет. 20 — с запасом.
# Переменная окружения PYTUT_QWEN_GPU_LAYERS задаёт своё число (0 — только процессор).
GPU_LAYERS = int(os.environ.get("PYTUT_QWEN_GPU_LAYERS", "20"))

# Настройки qwen4:35b-a3b (замер 24.12.2026, tools/qwen_bench.py). Модель угадывает токены вперёд
# (draft_num_predict); её собственная настройка 4 на этом ноутбуке невыгодна: принимается 29 % догадок.
# При 4 слоях на видеокарте, токенов в секунду: 4 токена вперёд — 6,2, 2 — 7,7…9,6, 1 — 9,5…10,1, без догадок — 8,0.
# Слои на скорость почти не влияют (0 — 6,7, 4 — 6,2, 8 — 5,1 при исходной настройке), но 4 слоя оставляют
# на ~1 ГБ больше свободной памяти. Свободной памяти нужно ~21 ГБ, во время работы остаётся ~3 ГБ.
BIG_OPTIONS = {"num_gpu": 4, "draft_num_predict": 1}


def ask(prompt, system="", think=False, ctx=8192, temperature=0.3, model=MODEL):
    """Отправляет вопрос модели и возвращает (ответ, статистика).

    system — системная инструкция; think — разрешить рассуждение модели (оно не входит в ответ);
    ctx — размер контекста в токенах (на скорость почти не влияет: у модели полное внимание только
    в каждом четвёртом слое, кэш контекста маленький); temperature — разброс ответов (меньше — предсказуемее).
    model — имя модели в Ollama; число слоёв на видеокарте — GPU_LAYERS, у BIG_MODEL — BIG_OPTIONS (см. выше).
    Статистика: {"tokens": число токенов ответа, "seconds": время генерации, "tps": токенов в секунду}.
    Ошибка сети или сервера — исключение RuntimeError с понятным текстом.
    """
    messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    options = {"num_ctx": ctx, "temperature": temperature,
               **(BIG_OPTIONS if model == BIG_MODEL else {"num_gpu": GPU_LAYERS})}
    body = json.dumps({"model": model, "messages": messages, "stream": False, "think": think,
                       "options": options}).encode("utf-8")
    req = urllib.request.Request(OLLAMA + "/api/chat", data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            data = json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError) as e:
        raise RuntimeError(f"Ollama is not available at {OLLAMA}: {e}")
    tokens = data.get("eval_count", 0)
    seconds = data.get("eval_duration", 0) / 1e9
    return data["message"]["content"], {"tokens": tokens, "seconds": round(seconds, 1),
                                        "tps": round(tokens / seconds, 1) if seconds else 0}


def ping(model=MODEL):
    """Печатает, запущен ли сервер, есть ли модель model, и меряет скорость на коротком ответе."""
    with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=10) as r:
        names = [m["name"] for m in json.loads(r.read().decode("utf-8"))["models"]]
    print("models:", ", ".join(names) or "none")
    if model not in names:
        print(f"{model} is not installed: ollama pull {model}")
        return
    t0 = time.time()
    answer, stats = ask("Ответь одним предложением: что такое список в Python?", model=model)
    print(f"answer: {answer.strip()}")
    print(f"{stats['tokens']} tokens, {stats['tps']} tokens/s, total {time.time() - t0:.1f} s (with loading)")


def main():
    """Разбирает аргументы командной строки и выполняет запрос."""
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt", nargs="?", default="")
    ap.add_argument("-f", "--file", help="read the prompt from a UTF-8 file")
    ap.add_argument("-o", "--out", help="write the answer to a file")
    ap.add_argument("--system", default="", help="system instruction")
    ap.add_argument("--think", action="store_true", help="let the model reason first (slower)")
    ap.add_argument("-m", "--model", choices=("qwen3.5", "qwen4"), default="qwen3.5", help="which local model to ask")
    ap.add_argument("--ping", action="store_true", help="check the server and measure speed")
    a = ap.parse_args()
    model = BIG_MODEL if a.model == "qwen4" else MODEL
    if a.ping:
        return ping(model)
    prompt = open(a.file, encoding="utf-8").read() if a.file else a.prompt
    if not prompt:
        ap.error("no prompt")
    answer, stats = ask(prompt, a.system, a.think, model=model)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(answer)
    else:
        print(answer)
    print(f"[{stats['tokens']} tokens, {stats['tps']} tokens/s, {stats['seconds']} s]", file=sys.stderr)


if __name__ == "__main__":
    main()
