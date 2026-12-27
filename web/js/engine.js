/* Запуск программ: Pyodide в браузере или эталонный CPython через локальный сервер.

   Engine.run(req, which) → Promise<результат>
     req   = {code, stdin, args, files, python?, timeout?, localOnly?}  (см. run ниже)
     which = 'pyodide' | 'local' (по умолчанию — выбранный пользователем Engine.current)
   Результат одинаков для обоих движков (так же отвечает /api/run в server.py):
     {ok: true, stdout, stderr, exitCode, files: {имя: base64}, timeMs, engine}
     {ok: false, stage: 'setup' | 'run', error, engine}   — не удалось запустить или превышено время.

   Pyodide живёт в модульном воркере web/js/pyworker.js. Запуски идут строго по очереди.
   Если программа не уложилась в PYODIDE_TIMEOUT, воркер уничтожается и создаётся заново:
   иначе бесконечный цикл остановить нельзя. Загрузка Pyodide занимает несколько секунд,
   и таймаут отсчитывается только с момента, когда воркер готов. */
'use strict';
const Engine = (function () {
  const PYODIDE_TIMEOUT = 10000;     // мс на одну программу в браузере (req.timeout — свой, в секундах)
  const PACKAGE_TIMEOUT = 180000;    // мс на подгрузку пакетов перед запуском
  const KEY = 'pytut.engine';
  const listeners = [];              // функции, которые узнают об изменении состояния (шапка сайта)

  const state = {
    pyodide: 'idle',                 // idle | loading | ready | failed
    pyodideVersion: '',
    pyodideError: '',
    server: null,                    // {python: '3.15.2'} или null, если сервера нет
  };

  function notify() { for (const f of listeners) f(state); }

  /* ---------------------------------------------------------------- воркер Pyodide */
  let worker = null;
  let readyPromise = null;           // выполняется, когда воркер прислал ready или failed
  let seq = 0;
  const pending = new Map();         // id запуска → resolve

  // Адрес воркера вычисляется от адреса этого файла: страница тестов лежит в другой папке.
  const SCRIPT_URL = document.currentScript ? document.currentScript.src : '';

  function workerUrl() { return new URL('pyworker.js', SCRIPT_URL || location.href); }

  function ensureWorker() {
    if (!worker) {
      state.pyodide = 'loading';
      notify();
      worker = new Worker(workerUrl(), { type: 'module' });
      readyPromise = new Promise((resolve) => {
        worker.onmessage = (e) => {
          const m = e.data;
          if (m.type === 'ready') {
            state.pyodide = 'ready'; state.pyodideVersion = m.version; notify(); resolve(true);
          } else if (m.type === 'failed') {
            state.pyodide = 'failed'; state.pyodideError = m.error; notify(); resolve(false);
          } else if (m.type === 'started' && pending.has(m.id)) {
            pending.get(m.id).started();          // пакеты подгружены: пошёл отсчёт таймаута
          } else if (m.type === 'result' && pending.has(m.id)) {
            const job = pending.get(m.id);
            pending.delete(m.id);
            job.done(m.result);
          }
        };
        worker.onerror = (e) => {
          state.pyodide = 'failed'; state.pyodideError = e.message || 'worker error'; notify(); resolve(false);
        };
      });
    }
    return readyPromise;
  }

  /* Уничтожает зависший воркер; ожидающие запуски получают ошибку таймаута. */
  function killWorker(reason) {
    if (worker) worker.terminate();
    worker = null;
    readyPromise = null;
    for (const job of pending.values()) job.done({ ok: false, stage: 'run', error: reason });
    pending.clear();
    state.pyodide = 'idle';
    notify();
  }

  let queue = Promise.resolve();     // цепочка запусков: следующий ждёт предыдущий

  function runPyodide(req) {
    const job = queue.then(async () => {
      const ok = await ensureWorker();
      if (!ok) return { ok: false, stage: 'setup', error: 'Pyodide failed to load: ' + state.pyodideError };
      const id = ++seq;
      const limit = req.timeout ? req.timeout * 1000 : PYODIDE_TIMEOUT;
      return await new Promise((resolve) => {
        // Пока подгружаются пакеты (numpy, scipy… — десятки мегабайт при первом запуске),
        // действует запасной таймаут PACKAGE_TIMEOUT; после 'started' — таймаут самой программы.
        let timer = setTimeout(() => killWorker('Loading Python packages took too long.'), PACKAGE_TIMEOUT);
        pending.set(id, {
          started() {
            clearTimeout(timer);
            timer = setTimeout(() => killWorker(
              `The program ran longer than ${limit / 1000} s and was stopped (an endless loop?).`), limit);
          },
          done(r) { clearTimeout(timer); resolve(r); },
        });
        worker.postMessage({ type: 'run', id, code: req.code, stdin: req.stdin || '', args: req.args || [], files: req.files || {} });
      });
    });
    queue = job.catch(() => {});
    return job;
  }

  /* ---------------------------------------------------------------- локальный сервер */
  async function runLocal(req) {
    try {
      const r = await fetch('/api/run', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code: req.code, stdin: req.stdin || '', args: req.args || [], files: req.files || {},
          python: req.python || '', timeout: req.timeout || 0 }),
      });
      return await r.json();
    } catch (e) {
      return { ok: false, stage: 'setup', error: 'The local server is not available. Start: python server.py' };
    }
  }

  async function detectServer() {
    try {
      const r = await fetch('/api/ping', { cache: 'no-store' });
      state.server = r.ok ? await r.json() : null;
    } catch (e) { state.server = null; }
    if (current() === 'local' && !state.server) setCurrent('pyodide');
    notify();
    return state.server;
  }

  /* ---------------------------------------------------------------- выбор движка */
  function current() {
    let v = null;
    try { v = localStorage.getItem(KEY); } catch (e) {}
    return v === 'local' ? 'local' : 'pyodide';
  }
  function setCurrent(v) {
    try { localStorage.setItem(KEY, v); } catch (e) {}
    notify();
  }

  /* Запускает программу. req.localOnly — пример только для локального Python (в Pyodide нет PyTorch,
     потоков, сокетов, subprocess и sqlite3):
     он всегда идёт на сервер, а без сервера возвращается понятная ошибка. req.python — версия
     локального Python ("3.14" для раздела AI), req.timeout — секунды на программу. */
  async function run(req, which) {
    let eng = which || current();
    if (req.localOnly) {
      if (!state.server) {
        return { ok: false, stage: 'setup', engine: 'local',
          error: 'This example uses something the browser Python does not have (threads, sockets, subprocess, sqlite3 or PyTorch).\n' +
                 'Start the local server (python server.py) to run it with the local Python.' };
      }
      eng = 'local';
    }
    const r = eng === 'local' ? await runLocal(req) : await runPyodide(req);
    r.engine = eng;
    r.python = eng === 'local' ? localVersion(req.python) : state.pyodideVersion;
    return r;
  }

  /* Полная версия локального Python, которым сервер выполнит запрос ("3.14.6"). */
  function localVersion(key) {
    const s = state.server;
    if (!s) return '';
    return (key && s.pythons && s.pythons[key]) || s.python;
  }

  /* ---------------------------------------------------------------- подсказки к ошибкам */
  // Русская подсказка к исключению из последней строки traceback. Сам traceback остаётся английским.
  const HINTS = {
    SyntaxError: 'Синтаксическая ошибка: Python не смог разобрать строку. Проверьте скобки, кавычки и двоеточия; стрелка ^ показывает, где разбор остановился.',
    IndentationError: 'Ошибка отступа: тело if, for, def и других блоков сдвигается на 4 пробела, все строки блока — одинаково.',
    TabError: 'В отступах смешаны табуляции и пробелы. Используйте только пробелы.',
    NameError: 'Имя не определено: переменная ещё не создана, имя написано с опечаткой или забыты кавычки у строки.',
    TypeError: 'Операция не подходит для этого типа: например, число складывают со строкой. Преобразуйте значение: int(), float(), str().',
    ValueError: 'Значение подходящего типа, но неверное: например, int("abc") или int("3.5") — дробную строку переводят float(); число переменных слева при распаковке должно совпасть с числом значений.',
    ZeroDivisionError: 'Деление на ноль.',
    IndexError: 'Индекс за пределами последовательности: у списка из n элементов индексы от 0 до n - 1.',
    KeyError: 'В словаре нет такого ключа.',
    AttributeError: 'У объекта нет такого атрибута или метода: проверьте имя и тип объекта.',
    EOFError: 'Программа ждала ещё строку ввода, а он закончился. Проверьте поле stdin.',
    RecursionError: 'Слишком глубокая рекурсия: функция вызывает себя без условия остановки.',
    ModuleNotFoundError: 'Модуль не найден: проверьте имя в import.',
    ImportError: 'Не удалось импортировать имя из модуля.',
    UnboundLocalError: 'Локальная переменная используется до присваивания: внутри функции ей что-то присваивается ниже.',
    FileNotFoundError: 'Файл не найден: проверьте имя файла.',
    OverflowError: 'Результат слишком велик для float.',
    AssertionError: 'Условие assert оказалось ложным.',
    KeyboardInterrupt: 'Программа прервана.',
  };
  function errorName(stderr) {
    const lines = String(stderr || '').trim().split('\n').filter(l => l.trim());
    const m = lines.length ? /^([\w.]+)(?::|$)/.exec(lines[lines.length - 1]) : null;
    return m ? m[1].split('.').pop() : '';
  }
  function hint(stderr) { return HINTS[errorName(stderr)] || ''; }

  return {
    state, run, current, setCurrent, detectServer, hint, errorName,
    onChange(f) { listeners.push(f); },
    preload() { ensureWorker(); },         // начать загрузку Pyodide заранее, пока ученик читает
    TIMEOUT: PYODIDE_TIMEOUT,
  };
})();
