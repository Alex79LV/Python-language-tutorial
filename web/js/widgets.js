/* Виджеты урока: редактор с запуском (Playground), вопросы (quiz), задачи с автопроверкой, файлы урока.

   Зависит от CodeMirror 5 (режим python), Engine (web/js/engine.js), Debugger (web/js/debugger.js — кнопка Step)
   и marked (через md, который передаёт app.js).
   Весь текст интерфейса — английский, подсказки к ошибкам Python — русские (Engine.hint). */
'use strict';
const Widgets = (function () {
  const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /* Создаёт редактор CodeMirror в элементе el. readOnly — только просмотр (листинг norun).
     onRun вызывается по Ctrl+Enter. Возвращает экземпляр CodeMirror. */
  function makeEditor(el, code, readOnly, onRun) {
    const cm = CodeMirror(el, {
      value: code.replace(/\n$/, ''), mode: 'python', lineNumbers: true, readOnly: !!readOnly,
      indentUnit: 4, tabSize: 4, indentWithTabs: false, matchBrackets: true, autoCloseBrackets: !readOnly,
      viewportMargin: Infinity,
      extraKeys: {
        // Tab вставляет 4 пробела (или сдвигает выделение): отступы в Python — только пробелами.
        Tab: (c) => c.somethingSelected() ? c.indentSelection('add') : c.replaceSelection('    ', 'end'),
        'Shift-Tab': (c) => c.indentSelection('subtract'),
        'Ctrl-Enter': () => onRun && onRun(), 'Cmd-Enter': () => onRun && onRun(),
      },
    });
    return cm;
  }

  const HEX_LIMIT = 256;   // сколько первых байтов двоичного файла показывать

  /* Декодирует base64 файла, записанного программой, в текст UTF-8 (неверные байты — �).
     Нулевой байт — признак двоичного файла (struct, sqlite3): вместо мусора показывается
     дамп первых HEX_LIMIT байтов: адрес, 16 байтов в шестнадцатеричной записи, символы ASCII. */
  function b64text(b64) {
    const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
    if (bytes.includes(0)) {
      const lines = [];
      for (let i = 0; i < Math.min(bytes.length, HEX_LIMIT); i += 16) {
        const row = [...bytes.slice(i, Math.min(i + 16, HEX_LIMIT))];
        const hex = row.map(b => b.toString(16).padStart(2, '0')).join(' ');
        const text = row.map(b => (b >= 32 && b < 127 ? String.fromCharCode(b) : '.')).join('');
        lines.push(i.toString(16).padStart(4, '0') + '  ' + hex.padEnd(47) + '  ' + text);
      }
      if (bytes.length > HEX_LIMIT) lines.push(`… first ${HEX_LIMIT} bytes`);
      return lines.join('\n');
    }
    return new TextDecoder('utf-8').decode(bytes);
  }

  /* Рисует результат запуска в элементе out: stdout, stderr (traceback), русскую подсказку,
     записанные файлы и строку состояния (код завершения, время, движок). */
  function showResult(out, r) {
    out.hidden = false;
    if (!r.ok) {
      out.innerHTML = `<pre class="stderr">${esc(r.error || 'error')}</pre>`;
      return;
    }
    let html = '';
    if (r.stdout) html += `<pre class="stdout">${esc(r.stdout)}</pre>`;
    if (r.stderr) html += `<pre class="stderr">${esc(r.stderr)}</pre>`;
    if (!r.stdout && !r.stderr) html += '<pre class="stdout empty">(no output)</pre>';
    const h = r.stderr ? Engine.hint(r.stderr) : '';
    if (h) html += `<div class="hint-ru">${esc(h)}</div>`;
    for (const [name, data] of Object.entries(r.files || {})) {
      // Картинки (графики matplotlib — figure_N.png, результаты cv2.imwrite) показываются как есть.
      const img = /\.(png|jpe?g|gif|bmp)$/i.exec(name);
      const body = img ? `<img class="outimg" alt="${esc(name)}" src="data:image/${img[1].toLowerCase().replace('jpg', 'jpeg')};base64,${data}">`
        : `<pre>${esc(b64text(data))}</pre>`;
      html += `<div class="outfile"><div class="outfile-name">${esc(name)} (written by the program)</div>${body}</div>`;
    }
    const eng = r.engine === 'local' ? `Python ${r.python || ''} (local)` : 'Pyodide · Python ' + (r.python || Engine.state.pyodideVersion);
    html += `<div class="status ${r.exitCode ? 'bad' : ''}">exit code ${r.exitCode} · ${r.timeMs} ms · ${esc(eng)}</div>`;
    out.innerHTML = html;
  }

  /* Параметры запуска от раздела курса и блока: версия локального Python, таймаут, «только локально». */
  function runOpts(opts) {
    return { python: opts.python || '', timeout: opts.timeout || 0, localOnly: !!opts.localOnly };
  }

  /* Пример с кнопкой Run. opts: {code, stdin, args, getFiles, python, timeout, localOnly}.
     Ввод можно поменять в поле stdin. */
  class Playground {
    constructor(parent, opts) {
      this.opts = opts;
      const box = document.createElement('div');
      box.className = 'playground';
      box.innerHTML = `<div class="editor"></div>
        <div class="toolbar">
          <button class="btn primary run" title="Run (Ctrl+Enter)">▶ Run</button>
          <button class="btn step" title="Run step by step: see every line, the variables and the output">⏯ Step</button>
          <button class="btn reset" title="Restore the original code">Reset</button>
          <label class="stdin-toggle"><input type="checkbox"${opts.stdin ? ' checked' : ''}> stdin</label>
          ${opts.args && opts.args.length ? `<span class="args">args: <code>${esc(opts.args.join(' '))}</code></span>` : ''}
          <span class="spacer"></span><span class="engine-note">${opts.localOnly ? 'local Python only' : ''}</span>
        </div>
        <textarea class="stdin" rows="3" placeholder="Program input: one value per line" spellcheck="false"${opts.stdin ? '' : ' hidden'}></textarea>
        <div class="output" hidden></div>
        <div class="debug" hidden></div>`;
      parent.appendChild(box);
      this.box = box;
      this.cm = makeEditor(box.querySelector('.editor'), opts.code, false, () => this.run());
      this.stdin = box.querySelector('.stdin');
      this.stdin.value = opts.stdin || '';
      this.out = box.querySelector('.output');
      box.querySelector('.run').addEventListener('click', () => this.run());
      box.querySelector('.step').addEventListener('click', () => this.step());
      box.querySelector('.reset').addEventListener('click', () => {
        this.cm.setValue(opts.code.replace(/\n$/, ''));
        this.out.hidden = true;
        box.querySelector('.debug').hidden = true;
      });
      box.querySelector('.stdin-toggle input').addEventListener('change', (e) => { this.stdin.hidden = !e.target.checked; });
    }
    async run() {
      const btn = this.box.querySelector('.run');
      btn.disabled = true;
      this.out.hidden = false;
      // В браузере первый запуск с numpy, cv2, sklearn ждёт загрузки пакетов — предупреждаем об этом.
      const inBrowser = Engine.current() === 'pyodide' && !this.opts.localOnly;
      const pkgs = /^\s*(import|from)\s+(numpy|cv2|sklearn|scipy|matplotlib|pandas|PIL)\b/m.test(this.cm.getValue());
      this.out.innerHTML = `<div class="status">${inBrowser && Engine.state.pyodide !== 'ready' ? 'Loading Python in the browser…'
        : inBrowser && pkgs ? 'Loading packages and running…' : 'Running…'}</div>`;
      let stdin = this.stdin.hidden ? '' : this.stdin.value;
      if (stdin && !stdin.endsWith('\n')) stdin += '\n';
      const r = await Engine.run(Object.assign({ code: this.cm.getValue() + '\n', stdin, args: this.opts.args,
        files: this.opts.getFiles ? this.opts.getFiles() : {} }, runOpts(this.opts)));
      showResult(this.out, r);
      btn.disabled = false;
    }
    /* Пошаговый просмотр (Debugger): программа выполняется под трассировкой, обычный вывод скрывается —
       он есть внутри отладчика, по шагам. */
    async step() {
      const btn = this.box.querySelector('.step');
      btn.disabled = true;
      this.out.hidden = true;
      let stdin = this.stdin.hidden ? '' : this.stdin.value;
      if (stdin && !stdin.endsWith('\n')) stdin += '\n';
      await Debugger.open(this.box.querySelector('.debug'), Object.assign({ code: this.cm.getValue() + '\n', stdin,
        args: this.opts.args, files: this.opts.getFiles ? this.opts.getFiles() : {} }, runOpts(this.opts)));
      btn.disabled = false;
    }
  }

  /* Листинг без запуска (```python norun). */
  function listing(parent, code) {
    const d = document.createElement('div');
    d.className = 'playground listing';
    parent.appendChild(d);
    makeEditor(d, code, true);
  }

  /* Файл урока (```file имя): его видят все примеры урока; правка сразу передаётся через onChange. */
  function fileCard(name, content, onChange) {
    const d = document.createElement('div');
    d.className = 'filecard';
    d.innerHTML = `<div class="filecard-name">📄 ${esc(name)} <small>(lesson file, editable)</small></div><textarea spellcheck="false"></textarea>`;
    const ta = d.querySelector('textarea');
    ta.value = content;
    ta.rows = Math.min(12, content.split('\n').length + 1);
    ta.addEventListener('input', () => onChange(ta.value));
    return d;
  }

  /* Вопросы урока. key — ключ для сохранения ответов в прогрессе; md — функции разметки из app.js. */
  function renderQuiz(parent, block, key, md, progress) {
    const box = document.createElement('div');
    box.className = 'quiz';
    box.innerHTML = '<div class="quiz-title">Check yourself</div>';
    block.questions.forEach((q, qi) => {
      const qk = `${key}.${qi}`;
      const d = document.createElement('div');
      d.className = 'question';
      let html = `<div class="q">${md.inline(q.q)}</div>`;
      if (q.code) html += `<pre class="qcode">${esc(q.code.replace(/\n$/, ''))}</pre>`;
      if (q.options.length) {
        html += q.options.map((o, oi) => `<label class="option"><input type="radio" name="${esc(qk)}" value="${oi}"> <span>${md.inline(o.text)}</span></label>`).join('');
      } else {
        html += `<div class="answer-row"><input type="text" class="answer" spellcheck="false" placeholder="Your answer"> <button class="btn check">Check</button></div>`;
      }
      html += `<div class="explain" hidden></div>`;
      d.innerHTML = html;
      const explain = d.querySelector('.explain');
      const verdict = (ok) => {
        d.classList.toggle('right', ok);
        d.classList.toggle('wrong', !ok);
        explain.hidden = false;
        explain.innerHTML = `<b>${ok ? 'Correct.' : 'Not quite.'}</b> ${md.inline(q.explain)}`;
        progress.setQuiz(qk, ok);
      };
      if (q.options.length) {
        d.querySelectorAll('input[type=radio]').forEach(inp => inp.addEventListener('change', () => verdict(q.options[+inp.value].ok)));
      } else {
        const inp = d.querySelector('.answer');
        // Сравнение без учёта регистра и лишних пробелов: «4» и « 4 » — один ответ.
        const norm = (s) => s.trim().replace(/\s+/g, ' ').toLowerCase();
        const check = () => verdict(q.answers.some(a => norm(a) === norm(inp.value)));
        d.querySelector('.check').addEventListener('click', check);
        inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') check(); });
      }
      box.appendChild(d);
    });
    parent.appendChild(box);
  }

  /* Комментарии и строки Python убираются перед проверкой правил ---rules.
     То же выражение — PY_NOISE в build.py; менять их нужно вместе. */
  const PY_NOISE = /("""|''')[\s\S]*?\1|#[^\n]*|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'/g;
  function codeOnly(src) { return src.replace(PY_NOISE, (s) => s[0] === '#' ? ' ' : s[0] + s[0]); }

  /* Сравнение вывода как в build.py (normalize): без пробелов в концах строк и пустых строк в конце. */
  function normalize(s) { return String(s).replace(/\r\n/g, '\n').replace(/\n+$/, '').split('\n').map(l => l.replace(/\s+$/, '')).join('\n'); }

  /* Совпадает ли вывод с ожидаемым. tol > 0 — сравнение с допуском (раздел AI): текст между числами
     должен совпасть точно, а числа — с относительной погрешностью tol (и абсолютной tol около нуля).
     Нужно потому, что numpy в браузере (WebAssembly) и на компьютере (x86, OpenBLAS) может
     разойтись в последних знаках. Та же логика — same_output в build.py. */
  const NUM = /[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?/g;
  function sameOutput(got, want, tol) {
    if (got === want) return true;
    if (!tol) return false;
    const textA = got.replace(NUM, '#'), textB = want.replace(NUM, '#');
    if (textA !== textB) return false;
    const a = got.match(NUM) || [], b = want.match(NUM) || [];
    return a.length === b.length && a.every((x, i) => {
      const u = parseFloat(x), v = parseFloat(b[i]);
      return Math.abs(u - v) <= tol * Math.max(1, Math.abs(u), Math.abs(v));
    });
  }

  /* Номер первой строки, где вывод отличается от ожидаемого (с 1), для пояснения ученику. */
  function firstDiff(got, want) {
    const a = got.split('\n'), b = want.split('\n');
    for (let i = 0; i < Math.max(a.length, b.length); i++) if (a[i] !== b[i]) return i + 1;
    return 0;
  }

  /* Задача с автопроверкой. Код ученика сохраняется в localStorage (pytut.code.<id>).
     opts — параметры запуска раздела (python, timeout; см. runOpts); task.localOnly и task.approx —
     из шапки задачи (local: yes, approx: 1e-6). */
  function renderTask(parent, task, lessonId, md, progress, getFiles, opts) {
    const runWith = Object.assign(runOpts(opts || {}), task.localOnly ? { localOnly: true } : {});
    const KEY = 'pytut.code.' + task.id;
    let saved = null;
    try { saved = localStorage.getItem(KEY); } catch (e) {}
    const box = document.createElement('div');
    box.className = 'task' + (progress.isSolved(task.id) ? ' solved' : '');
    box.innerHTML = `<div class="task-head"><span class="task-badge">Exercise</span> <b>${esc(task.title)}</b><span class="task-done">✓ solved</span></div>
      <div class="task-text md">${md.block(task.text)}</div>
      <div class="editor"></div>
      <div class="toolbar">
        <button class="btn primary check" title="Run all tests (Ctrl+Enter)">✓ Check</button>
        <button class="btn run">▶ Run</button>
        <button class="btn step" title="Run step by step with the stdin below">⏯ Step</button>
        <button class="btn reset">Reset</button>
        ${task.hints.length ? '<button class="btn hint">Hint</button>' : ''}
        <button class="btn solution">Solution</button>
        <span class="spacer"></span>
      </div>
      <textarea class="stdin" rows="2" placeholder="stdin for Run" spellcheck="false"></textarea>
      <div class="hints"></div>
      <div class="results" hidden></div>
      <div class="output" hidden></div>
      <div class="debug" hidden></div>
      <div class="solution-box" hidden></div>`;
    parent.appendChild(box);
    const cm = makeEditor(box.querySelector('.editor'), saved != null ? saved : task.starter, false, () => check());
    cm.on('change', () => { try { localStorage.setItem(KEY, cm.getValue()); } catch (e) {} });
    const stdinBox = box.querySelector('.stdin');
    stdinBox.value = task.tests[0].stdin;
    stdinBox.hidden = !task.tests.some(t => t.stdin);
    const results = box.querySelector('.results');
    const out = box.querySelector('.output');
    const files = () => Object.assign({}, getFiles ? getFiles() : {}, task.files);

    async function check() {
      const btn = box.querySelector('.check');
      btn.disabled = true;
      out.hidden = true;
      results.hidden = false;
      const code = cm.getValue() + '\n';
      const broken = task.rules.filter(r => new RegExp(r.re).test(codeOnly(code)) !== (r.kind === 'require'));
      let html = broken.map(r => `<div class="test fail"><b>Rule:</b> ${md.inline(r.text)}</div>`).join('');
      results.innerHTML = html + '<div class="status">Testing…</div>';
      let passed = 0;
      for (let i = 0; i < task.tests.length; i++) {
        const t = task.tests[i];
        const r = await Engine.run(Object.assign({ code, stdin: t.stdin, args: t.args, files: files() }, runWith));
        const got = r.ok ? normalize(r.stdout) : '';
        const want = normalize(t.stdout);
        const ok = r.ok && r.exitCode === 0 && sameOutput(got, want, task.approx);
        if (ok) passed++;
        let detail = '';
        if (!ok) {
          if (t.stdin) detail += `<div class="label">stdin</div><pre>${esc(t.stdin)}</pre>`;
          if (t.args.length) detail += `<div class="label">args</div><pre>${esc(t.args.join(' '))}</pre>`;
          detail += `<div class="label">expected</div><pre>${esc(want)}</pre>`;
          if (!r.ok) detail += `<div class="label">error</div><pre class="stderr">${esc(r.error)}</pre>`;
          else {
            detail += `<div class="label">your output${got !== want ? ` (first difference in line ${firstDiff(got, want)})` : ''}</div><pre>${esc(got) || '(no output)'}</pre>`;
            if (r.stderr) detail += `<pre class="stderr">${esc(r.stderr)}</pre>` + (Engine.hint(r.stderr) ? `<div class="hint-ru">${esc(Engine.hint(r.stderr))}</div>` : '');
          }
        }
        html += `<div class="test ${ok ? 'pass' : 'fail'}"><b>Test ${i + 1}: ${ok ? 'passed' : 'failed'}</b>${detail}</div>`;
        results.innerHTML = html + (i + 1 < task.tests.length ? '<div class="status">Testing…</div>' : '');
      }
      const all = passed === task.tests.length && !broken.length;
      results.innerHTML = `<div class="summary ${all ? 'pass' : 'fail'}">${all ? '🎉 All tests passed!' : `Passed ${passed} of ${task.tests.length} tests` + (broken.length ? `, ${broken.length} rule(s) broken` : '')}</div>` + html;
      if (all) {
        progress.setSolved(task.id, lessonId);
        box.classList.add('solved');
      }
      btn.disabled = false;
    }

    box.querySelector('.check').addEventListener('click', check);
    box.querySelector('.run').addEventListener('click', async () => {
      out.hidden = false;
      out.innerHTML = '<div class="status">Running…</div>';
      let stdin = stdinBox.value;
      if (stdin && !stdin.endsWith('\n')) stdin += '\n';
      showResult(out, await Engine.run(Object.assign({ code: cm.getValue() + '\n', stdin, args: task.tests[0].args, files: files() }, runWith)));
    });
    box.querySelector('.step').addEventListener('click', async (e) => {
      // Отладчик задачи берёт ввод из поля stdin и аргументы первого теста — как кнопка Run.
      e.target.disabled = true;
      out.hidden = true;
      let stdin = stdinBox.value;
      if (stdin && !stdin.endsWith('\n')) stdin += '\n';
      await Debugger.open(box.querySelector('.debug'),
        Object.assign({ code: cm.getValue() + '\n', stdin, args: task.tests[0].args, files: files() }, runWith));
      e.target.disabled = false;
    });
    box.querySelector('.reset').addEventListener('click', () => {
      if (confirm('Replace your code with the starter code?')) cm.setValue(task.starter.replace(/\n$/, ''));
    });
    let shownHints = 0;
    const hintBtn = box.querySelector('.hint');
    if (hintBtn) hintBtn.addEventListener('click', () => {
      // Подсказки открываются по одной: сначала намёк, потом подробнее.
      if (shownHints >= task.hints.length) return;
      const d = document.createElement('div');
      d.className = 'callout tip';
      d.innerHTML = `<div class="callout-title">Hint ${shownHints + 1}</div>${md.block(task.hints[shownHints])}`;
      box.querySelector('.hints').appendChild(d);
      shownHints++;
      if (shownHints >= task.hints.length) hintBtn.disabled = true;
    });
    box.querySelector('.solution').addEventListener('click', (e) => {
      const sb = box.querySelector('.solution-box');
      if (sb.hidden && !progress.isSolved(task.id) && !confirm('Show the reference solution? Try to solve the exercise first.')) return;
      sb.hidden = !sb.hidden;
      if (!sb.hidden && !sb.firstChild) makeEditor(sb, task.solution, true);
      e.target.textContent = sb.hidden ? 'Solution' : 'Hide solution';
    });
  }

  return { esc, makeEditor, Playground, listing, fileCard, renderQuiz, renderTask, codeOnly, normalize, showResult, sameOutput };
})();
