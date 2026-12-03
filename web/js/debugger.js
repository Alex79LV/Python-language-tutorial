/* Пошаговый отладчик: кнопка «Step» у примеров и задач.

   Debugger.open(host, req) — записывает выполнение программы и показывает его по шагам в элементе host.
     req = {code, stdin, args, files, python, timeout, localOnly} — как для Engine.run.
   Как работает: текст web/py/tracer.py (функция _pytut_debug) склеивается с вызовом
   `_pytut_debug("<код ученика>")` и отправляется обычным Engine.run — в Pyodide или локальному
   Python. Запускатель (runner.py, server.py, pyworker.js) об отладчике не знает. Программа выполняется
   целиком один раз, а затем шаги просматриваются вперёд и назад — это «запись», а не остановка
   на каждой строке: в браузере программу Pyodide нельзя приостановить посреди выполнения.

   Ответ трассировщика — строка `PYTUT_TRACE:{json}` в stdout (формат — в tracer.py).
   Текст интерфейса — английский, как и весь сайт. */
'use strict';
const Debugger = (function () {
  const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  let tracerSource = null;           // текст web/py/tracer.py, загружается один раз

  // Адрес tracer.py — от адреса этого скрипта: страница тестов лежит в другой папке.
  const SCRIPT_URL = document.currentScript ? document.currentScript.src : location.href;

  async function loadTracer() {
    if (tracerSource === null) {
      const r = await fetch(new URL('../py/tracer.py', SCRIPT_URL), { cache: 'no-store' });
      if (!r.ok) throw new Error('cannot load tracer.py: HTTP ' + r.status);
      tracerSource = await r.text();
    }
    return tracerSource;
  }

  /* Программа-обёртка. Код ученика передаётся строкой JSON — это правильная строка Python.
     Pyodide подгружает пакеты по import в тексте программы (loadPackagesFromImports), а внутри строки
     import не виден, поэтому модули программы повторяются в блоке `if False:` — он не выполняется. */
  function wrap(tracer, code) {
    const mods = new Set();
    const re = /^\s*(?:import\s+([\w.]+)|from\s+([\w.]+)\s+import)/gm;
    let m;
    while ((m = re.exec(code)) !== null) {
      const name = (m[1] || m[2]).split('.')[0];
      if (name && !name.startsWith('_')) mods.add(name);
    }
    const imports = mods.size ? 'if False:  # modules of the program, so that Pyodide loads its packages\n' +
      [...mods].map(n => `    import ${n}\n`).join('') : '';
    return `${tracer}\n${imports}\n_pytut_debug(${JSON.stringify(code)})\n`;
  }

  /* Запуск под трассировкой; возвращает {trace} или {error} (текст для показа). */
  async function record(req) {
    let tracer;
    try { tracer = await loadTracer(); } catch (e) { return { error: String(e.message || e) }; }
    const r = await Engine.run(Object.assign({}, req, { code: wrap(tracer, req.code) }));
    if (!r.ok) return { error: r.error || 'error' };
    const line = (r.stdout || '').split('\n').find(l => l.startsWith('PYTUT_TRACE:'));
    if (!line) return { error: (r.stderr || 'The debugger produced no trace.').trim() };
    try {
      const trace = JSON.parse(line.slice('PYTUT_TRACE:'.length));
      trace.engine = r.engine === 'local' ? `Python ${r.python || ''} (local)` : `Pyodide · Python ${r.python || ''}`;
      return { trace };
    } catch (e) {
      return { error: 'The trace is too large to show. Try a smaller input or fewer loop iterations.' };
    }
  }

  /* Рисует просмотрщик записи в host. Шаг: [событие, строка, переменные, стек, длина вывода, return]. */
  function view(host, code, trace) {
    const lines = code.replace(/\n$/, '').split('\n');
    const steps = trace.steps;
    host.innerHTML = `
      <div class="dbg">
        <div class="dbg-bar">
          <button class="btn dbg-first" title="First step">⏮</button>
          <button class="btn dbg-prev" title="Previous step (←)">◀</button>
          <input class="dbg-slider" type="range" min="0" max="${Math.max(steps.length - 1, 0)}" value="0">
          <button class="btn dbg-next" title="Next step (→)">▶</button>
          <button class="btn dbg-last" title="Last step">⏭</button>
          <span class="dbg-pos"></span>
        </div>
        <div class="dbg-body">
          <pre class="dbg-code">${lines.map((l, i) => `<div class="dbg-line" data-n="${i + 1}"><span class="dbg-num">${i + 1}</span>${esc(l) || ' '}</div>`).join('')}</pre>
          <div class="dbg-side">
            <div class="dbg-title">Variables</div><table class="dbg-vars"></table>
            <div class="dbg-title">Call stack</div><div class="dbg-stack"></div>
          </div>
        </div>
        <div class="dbg-title">Output</div><pre class="dbg-out"></pre>
        <div class="dbg-note"></div>
      </div>`;
    const $ = (s) => host.querySelector(s);
    const slider = $('.dbg-slider');
    let pos = 0;

    function show(i) {
      if (!steps.length) return;
      pos = Math.max(0, Math.min(steps.length - 1, i));
      slider.value = pos;
      const [event, lineNo, varsId, stackId, outLen, ret] = steps[pos];
      // «Изменилось» подсвечивается, только если прошлый шаг был в том же вызове функции (та же глубина
      // стека и та же функция наверху): при входе в функцию или возврате переменные другие целиком.
      const stackOf = (s) => trace.stacks[s[3]] || [];
      const sameFrame = (a, b) => a.length === b.length && (!a.length || a[a.length - 1][0] === b[b.length - 1][0]);
      const prev = pos > 0 && sameFrame(stackOf(steps[pos - 1]), stackOf(steps[pos])) ? trace.vars[steps[pos - 1][2]] : null;
      const prevMap = new Map(prev || []);
      const isLast = pos === steps.length - 1;
      host.querySelectorAll('.dbg-line').forEach(el => {
        const n = +el.dataset.n;
        el.classList.toggle('current', n === lineNo && !(isLast && trace.error));
        el.classList.toggle('error', isLast && !!trace.error && n === trace.errorLine);
      });
      const cur = host.querySelector('.dbg-line.current, .dbg-line.error');
      if (cur) cur.scrollIntoView({ block: 'nearest' });
      const what = event === 'line' ? `line ${lineNo} is next` : event === 'return' ? `return from line ${lineNo}`
        : trace.error ? 'stopped with an error' : 'finished';
      $('.dbg-pos').textContent = `step ${pos + 1} of ${steps.length} · ${what}`;
      const vars = trace.vars[varsId] || [];
      $('.dbg-vars').innerHTML = (vars.length ? vars.map(([n, v]) =>
        `<tr class="${prev && prevMap.get(n) !== v ? 'changed' : ''}"><td>${esc(n)}</td><td><code>${esc(v)}</code></td></tr>`).join('')
        : '<tr><td class="dbg-empty">(none)</td></tr>') +
        (event === 'return' ? `<tr class="ret"><td>return</td><td><code>${esc(ret)}</code></td></tr>` : '');
      const stack = trace.stacks[stackId] || [];
      $('.dbg-stack').innerHTML = stack.length
        ? stack.slice().reverse().map(([f, l]) => `<div>${esc(f === '<module>' ? 'main program' : f + '()')} — line ${l}</div>`).join('')
        : '<div class="dbg-empty">(program finished)</div>';
      $('.dbg-out').textContent = trace.out.slice(0, outLen) || ' ';
      let note = '';
      if (isLast && trace.error) note = `${trace.error}${trace.errorLine ? ' (line ' + trace.errorLine + ')' : ''}`;
      if (trace.truncated) note += (note ? ' · ' : '') + `Recorded only the first ${steps.length} steps (limit ${trace.maxSteps}).`;
      const note$ = $('.dbg-note');
      note$.textContent = note + (note ? ' · ' : '') + trace.engine;
      note$.classList.toggle('bad', isLast && !!trace.error);
    }

    slider.addEventListener('input', () => show(+slider.value));
    $('.dbg-first').addEventListener('click', () => show(0));
    $('.dbg-prev').addEventListener('click', () => show(pos - 1));
    $('.dbg-next').addEventListener('click', () => show(pos + 1));
    $('.dbg-last').addEventListener('click', () => show(steps.length - 1));
    host.tabIndex = 0;
    host.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowLeft') { show(pos - 1); e.preventDefault(); }
      if (e.key === 'ArrowRight') { show(pos + 1); e.preventDefault(); }
    });
    show(0);
  }

  /* Записывает выполнение и открывает просмотрщик в host. */
  async function open(host, req) {
    host.hidden = false;
    host.innerHTML = '<div class="status">Recording the run step by step…</div>';
    const res = await record(req);
    if (res.error) {
      host.innerHTML = `<pre class="stderr">${esc(res.error)}</pre>`;
      return null;
    }
    if (!res.trace.steps.length) {
      // Шагов нет: программа не скомпилировалась (SyntaxError) — показываем ошибку и строку.
      const t = res.trace;
      host.innerHTML = `<pre class="stderr">${esc(t.error || 'Nothing to show.')}${t.errorLine ? ' (line ' + t.errorLine + ')' : ''}</pre>`;
      return res.trace;
    }
    view(host, req.code, res.trace);
    return res.trace;
  }

  return { open, record, wrap };
})();
