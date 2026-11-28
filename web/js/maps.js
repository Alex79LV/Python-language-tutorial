/* Карты языка Python — две отдельные страницы учебника:
     #/flow/<id>  блок-схемы конструкций с пошаговым проходом примера (renderFlow);
     #/deps/<id>  граф зависимостей понятий языка, их ключевых слов и функций (renderDeps).
   Данные (CHARTS, GROUPS, CONCEPTS) — в web/js/maps-data.js (window.MapData), здесь — код,
   который рисует их в SVG. Код рисования взят из учебника по Си (c-tutorial/web/js/maps.js);
   дальше он развивается здесь: поведение карт правится в этом файле, данные — только в maps-data.js.
   Программы здесь не выполняются: шаги примеров записаны заранее в поле trace.
   Наружу выдаётся объект window.Maps; маршруты и контекст ctx задаёт app.js. */
'use strict';
(function () {
  // Экранирует текст для вставки в HTML: подписи содержат <, > и & из кода.
  const esc = (s) => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  // Пространство имён SVG: через обычный createElement элементы SVG не рисуются.
  const SVGNS = 'http://www.w3.org/2000/svg';
  const { CHARTS, GROUPS, CONCEPTS } = window.MapData;

  /* =================================================================== общие функции */
  /* Создаёт SVG-элемент tag с атрибутами attrs и, если задан parent, добавляет его туда.
     Возвращает созданный элемент. */
  function svgEl(tag, attrs, parent) {
    const e = document.createElementNS(SVGNS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  /* Возвращает HTML ссылок на уроки ids. Уроки, которых нет в ctx.lessons, пропускаются,
     чтобы карта не давала битых ссылок, если урок переименуют или уберут из курса. */
  function lessonLinks(ids, ctx) {
    return ids.filter(id => ctx.lessons[id]).map(id =>
      `<a class="map-lesson" href="#/l/${encodeURIComponent(id)}"><span class="num">${esc(ctx.lessonNumber(id))}</span>${esc(ctx.lessons[id].title)}</a>`).join('');
  }
  /* Возвращает HTML кнопки «New window»; hash — адрес карты, который она откроет.
     Обработчик вешает bindNewWindow. */
  function newWindowButton(hash) {
    return `<button class="btn map-newwin" data-hash="${esc(hash)}" title="Open this map in a separate window">
      <svg viewBox="0 0 24 24" width="15" height="15"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>New window</button>`;
  }
  /* Подключает кнопки «New window» внутри root. Адрес берётся из data-hash в момент нажатия,
     поэтому его можно менять после отрисовки (так делает select на странице зависимостей). */
  function bindNewWindow(root) {
    root.querySelectorAll('.map-newwin').forEach(b => b.addEventListener('click', () => {
      const url = location.href.split('#')[0] + b.dataset.hash;
      // Имя «cmap-…» постоянно для каждой карты: повторное нажатие использует уже открытое окно.
      // По этому же имени app.js узнаёт отдельное окно и ставит класс solo.
      const w = window.open(url, 'cmap-' + b.dataset.hash.split('/')[1], 'width=1300,height=880');
      // null означает, что браузер заблокировал всплывающее окно.
      if (w) w.focus();
    }));
  }

  /* =================================================================== страница блок-схем */
  // Сетка схемы в единицах SVG: шаг колонок CW и строк RH, поля PADX и PADY.
  // CH_W — приблизительная ширина знака моноширинного шрифта 12.5px, по ней считается ширина узла.
  const CW = 210, RH = 86, PADX = 30, PADY = 24, CH_W = 7.4;

  /* Считает размер узла n по самой длинной строке его текста; возвращает {w, h} в единицах SVG.
     Ромб условия шире остальных: к его углам места для текста почти не остаётся. */
  function measure(n) {
    const len = Math.max(...n.text.split('\n').map(s => s.length));
    if (n.shape === 'cond') return { w: Math.max(150, len * CH_W * 1.55 + 46), h: 62 };
    if (n.shape === 'start' || n.shape === 'end') return { w: Math.max(96, len * CH_W + 34), h: 36 };
    return { w: Math.max(120, len * CH_W + 32), h: 42 };
  }

  /* Переводит сетку схемы ch в координаты. Возвращает {nodes, width, height}: узлы по id с центром
     (x, y) и размером (w, h) и размер всего рисунка. DOM не трогает. */
  function layoutChart(ch) {
    const nodes = {};
    let maxX = 0, maxY = 0;
    for (const [id, shape, text, col, row, line] of ch.nodes) {
      const n = { id, shape, text, col, row, line, x: PADX + col * CW + CW / 2, y: PADY + row * RH + RH / 2 };
      Object.assign(n, measure(n));
      nodes[id] = n;
      maxX = Math.max(maxX, n.x + n.w / 2);
      maxY = Math.max(maxY, n.y + n.h / 2);
    }
    // Обходные рёбра могут идти правее всех узлов, поэтому ширина учитывает и точки via.
    for (const e of ch.edges) for (const [vx] of (e[2] && e[2].via) || []) maxX = Math.max(maxX, PADX + vx * CW + CW / 2 + 10);
    return { nodes, width: maxX + PADX, height: maxY + PADY };
  }

  /* Возвращает точку [x, y], где ребро касается стороны p (t, b, l, r) узла n.
     У параллелограмма io боковые стороны наклонены, и середина стороны сдвинута на 6 внутрь. */
  function port(n, p) {
    if (p === 't') return [n.x, n.y - n.h / 2];
    if (p === 'b') return [n.x, n.y + n.h / 2];
    if (p === 'l') return [n.x - n.w / 2 + (n.shape === 'io' ? 6 : 0), n.y];
    return [n.x + n.w / 2 - (n.shape === 'io' ? 6 : 0), n.y];
  }

  /* Строит ломаную ребра e из горизонтальных и вертикальных отрезков: от порта fp первого узла через
     точки via к порту tp второго. L — результат layoutChart. Возвращает массив точек [x, y]. */
  function edgePoints(L, e) {
    const [f, t, o = {}] = e;
    const fp = o.fp || 'b', tp = o.tp || 't';
    const a = port(L.nodes[f], fp), b = port(L.nodes[t], tp);
    const via = (o.via || []).map(([c, r]) => [PADX + c * CW + CW / 2, PADY + r * RH + RH / 2]);
    const vert = (p) => p === 't' || p === 'b';
    const pts = [a];
    const chain = [...via, b];
    let cur = a;
    chain.forEach((q, i) => {
      const first = i === 0, last = i === chain.length - 1;
      // Точки не на одной прямой, нужен излом. Где он, решают порты: из верха и низа узла
      // выходим и входим вертикально, из боков — горизонтально.
      if (cur[0] !== q[0] && cur[1] !== q[1]) {
        if (first && last) {
          // Прямое ребро без via: одинаковые направления дают два излома посередине, разные — один угол.
          if (vert(fp) && vert(tp)) { const my = (cur[1] + q[1]) / 2; pts.push([cur[0], my], [q[0], my]); }
          else if (!vert(fp) && !vert(tp)) { const mx = (cur[0] + q[0]) / 2; pts.push([mx, cur[1]], [mx, q[1]]); }
          else if (vert(fp)) pts.push([cur[0], q[1]]);
          else pts.push([q[0], cur[1]]);
        } else if (first) pts.push(vert(fp) ? [cur[0], q[1]] : [q[0], cur[1]]);
        else if (last) pts.push(vert(tp) ? [q[0], cur[1]] : [cur[0], q[1]]);
        else pts.push([q[0], cur[1]]);
      }
      pts.push(q);
      cur = q;
    });
    return pts;
  }

  /* Рисует узел n в группе g: фигуру по форме и текст по центру. Возвращает созданный <g>;
     paint() потом меняет его классы on и seen. */
  function drawNode(g, n) {
    const { x, y, w, h } = n;
    const grp = svgEl('g', { class: `fc-node fc-${n.shape}`, 'data-id': n.id }, g);
    if (n.shape === 'cond') svgEl('polygon', { points: `${x},${y - h / 2} ${x + w / 2},${y} ${x},${y + h / 2} ${x - w / 2},${y}` }, grp);
    else if (n.shape === 'io') svgEl('polygon', { points: `${x - w / 2 + 12},${y - h / 2} ${x + w / 2},${y - h / 2} ${x + w / 2 - 12},${y + h / 2} ${x - w / 2},${y + h / 2}` }, grp);
    else if (n.shape === 'start' || n.shape === 'end') svgEl('rect', { x: x - w / 2, y: y - h / 2, width: w, height: h, rx: h / 2 }, grp);
    else {
      svgEl('rect', { x: x - w / 2, y: y - h / 2, width: w, height: h, rx: 4 }, grp);
      // Вызов функции по традиции блок-схем отмечают двойными боковыми линиями.
      if (n.shape === 'call') {
        svgEl('line', { x1: x - w / 2 + 9, y1: y - h / 2, x2: x - w / 2 + 9, y2: y + h / 2, class: 'fc-inner' }, grp);
        svgEl('line', { x1: x + w / 2 - 9, y1: y - h / 2, x2: x + w / 2 - 9, y2: y + h / 2, class: 'fc-inner' }, grp);
      }
    }
    const lines = n.text.split('\n');
    lines.forEach((s, i) => {
      const t = svgEl('text', { x, y: y + (i - (lines.length - 1) / 2) * 15 + 4.5, 'text-anchor': 'middle' }, grp);
      t.textContent = s;
    });
    return grp;
  }

  /* Рисует схему ch и добавляет её в host. Возвращает {svg, L, nodeEls, edgeEls}:
     раскладку, элементы узлов по id и список рёбер {f, t, el} для подсветки шагов. */
  function renderChartSvg(ch, host) {
    const L = layoutChart(ch);
    const svg = svgEl('svg', { viewBox: `0 0 ${L.width} ${L.height}`, class: 'fc-svg', role: 'img', 'aria-label': `Flowchart: ${ch.title}` });
    svg.style.width = L.width + 'px';
    const defs = svgEl('defs', {}, svg);
    // Наконечников два: цвет маркера задаётся в нём самом, поэтому активному ребру нужен отдельный.
    for (const [idm, cls] of [['fc-arrow', 'fc-arrowhead'], ['fc-arrow-on', 'fc-arrowhead on']]) {
      const m = svgEl('marker', { id: idm, viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse' }, defs);
      svgEl('path', { d: 'M0,0 L10,5 L0,10 z', class: cls }, m);
    }
    // Порядок групп — порядок слоёв: рёбра под узлами, подписи рёбер поверх всего.
    const ge = svgEl('g', {}, svg), gn = svgEl('g', {}, svg), gl = svgEl('g', {}, svg);
    const edgeEls = [];
    for (const e of ch.edges) {
      const pts = edgePoints(L, e);
      const o = e[2] || {};
      const path = svgEl('polyline', { points: pts.map(p => p.join(',')).join(' '), class: 'fc-edge' + (o.dash ? ' dash' : ''), 'marker-end': 'url(#fc-arrow)' }, ge);
      edgeEls.push({ f: e[0], t: e[1], el: path });
      if (o.label) {
        // Подпись ставится у начала ребра, по его первому отрезку: так видно, из какой ветки оно вышло.
        const [p0, p1] = pts;
        const horiz = p0[1] === p1[1];
        const dir = horiz ? Math.sign(p1[0] - p0[0]) || 1 : Math.sign(p1[1] - p0[1]) || 1;
        const lx = horiz ? p0[0] + dir * 8 : p0[0] + 7;
        const ly = horiz ? p0[1] - 7 : p0[1] + dir * 15;
        const t = svgEl('text', { x: lx, y: ly, class: 'fc-label', 'text-anchor': horiz && dir < 0 ? 'end' : 'start' }, gl);
        t.textContent = o.label;
      }
    }
    const nodeEls = {};
    for (const id in L.nodes) nodeEls[id] = drawNode(gn, L.nodes[id]);
    host.appendChild(svg);
    return { svg, L, nodeEls, edgeEls };
  }

  /* Разбирает строку трассы «узел:пояснение|узел:пояснение» в массив шагов {n, note}.
     Разделителем считается только «|», за которым идёт имя узла с двоеточием: в самих пояснениях
     встречается операция «||», и простое split('|') разрезало бы их на несуществующие узлы. */
  function parseTrace(s) {
    return s.split(/\|(?=\w+:)/).map(item => {
      const i = item.indexOf(':');
      return { n: item.slice(0, i), note: item.slice(i + 1) };
    });
  }

  // Таймер автопрохода (Play). Он общий для модуля: при переходе к другой схеме renderFlow
  // останавливает таймер предыдущей.
  let flowTimer = null;
  /* Отрисовывает страницу блок-схем в main. id — схема из CHARTS, при неизвестном берётся первая.
     ctx: lessons, lessonNumber, md и mdInline (разметка Markdown) — передаёт app.js.
     Побочные эффекты: заменяет содержимое main и заголовок вкладки, вешает keydown на document. */
  function renderFlow(main, id, ctx) {
    clearInterval(flowTimer);
    const ch = CHARTS.find(c => c.id === id) || CHARTS[0];
    document.title = `${ch.title} · Flowcharts · Python Tutorial`;
    const groups = [...new Set(CHARTS.map(c => c.group))];
    main.innerHTML = `<div class="map-page">
      <div class="map-head"><div><h1>Flowcharts</h1><p class="map-sub">Блок-схемы конструкций языка. Нажимайте <b>Step</b> (или →), чтобы пройти пример по шагам.</p></div>${newWindowButton('#/flow/' + ch.id)}</div>
      <div class="flow-layout">
        <nav class="flow-list" aria-label="Constructs">${groups.map(g => `<div class="flow-group">${esc(g)}</div>` +
          CHARTS.filter(c => c.group === g).map(c => `<a href="#/flow/${c.id}" class="${c.id === ch.id ? 'active' : ''}">${esc(c.title)}</a>`).join('')).join('')}</nav>
        <section class="flow-main">
          <div class="flow-canvas"></div>
          <div class="flow-legend">
            <span><i class="lg lg-start"></i>start / end</span><span><i class="lg lg-proc"></i>statement</span>
            <span><i class="lg lg-cond"></i>condition</span><span><i class="lg lg-io"></i>input / output</span><span><i class="lg lg-call"></i>function call</span>
          </div>
        </section>
        <aside class="flow-side">
          <h2>${esc(ch.title)}</h2>
          <div class="flow-desc">${ctx.md(ch.desc)}</div>
          <div class="flow-code"></div>
          <div class="flow-controls">
            <button class="btn" data-act="reset" title="Back to the start">⏮</button>
            <button class="btn" data-act="back" title="Previous step (←)">◀</button>
            <button class="btn primary" data-act="step" title="Next step (→)">Step ▶</button>
            <button class="btn" data-act="play" title="Play automatically">Play</button>
          </div>
          <div class="flow-note" aria-live="polite"></div>
          ${ch.lessons.length ? `<div class="map-lessons"><b>Lessons</b>${lessonLinks(ch.lessons, ctx)}</div>` : ''}
        </aside>
      </div></div>`;
    const R = renderChartSvg(ch, main.querySelector('.flow-canvas'));
    // На узком экране схема шире окна: прокручиваем так, чтобы первый узел («start») был по центру,
    // иначе видна только пустая левая часть рисунка.
    const canvasEl = main.querySelector('.flow-canvas');
    const firstNode = R.L.nodes[ch.nodes[0][0]];
    if (R.L.width > canvasEl.clientWidth) canvasEl.scrollLeft = Math.max(0, firstNode.x - canvasEl.clientWidth / 2);
    const codeBox = main.querySelector('.flow-code');
    codeBox.innerHTML = ch.code.map((s, i) => `<div class="fl-line" data-line="${i}"><span class="ln">${i + 1}</span><code>${esc(s) || ' '}</code></div>`).join('');
    const steps = parseTrace(ch.trace);
    const note = main.querySelector('.flow-note');
    // Номер текущего шага; -1 — проход ещё не начат.
    let k = -1;

    /* Приводит схему, код и пояснение в соответствие с шагом k. Подсветка каждый раз строится заново,
       поэтому шаги назад и сброс отдельной обработки не требуют. */
    function paint() {
      Object.values(R.nodeEls).forEach(el => el.classList.remove('on', 'seen'));
      R.edgeEls.forEach(e => { e.el.classList.remove('on'); e.el.setAttribute('marker-end', 'url(#fc-arrow)'); });
      codeBox.querySelectorAll('.fl-line').forEach(l => l.classList.remove('on'));
      for (let i = 0; i < k; i++) R.nodeEls[steps[i].n].classList.add('seen');
      if (k < 0) {
        note.innerHTML = `<span class="step-n">${steps.length} steps</span> Press Step to begin.`;
        return;
      }
      const cur = steps[k];
      R.nodeEls[cur.n].classList.add('on');
      if (k > 0) {
        // Ребра между соседними шагами может не быть (возврат из рекурсии) — тогда светится только узел.
        const e = R.edgeEls.find(x => x.f === steps[k - 1].n && x.t === cur.n);
        if (e) { e.el.classList.add('on'); e.el.setAttribute('marker-end', 'url(#fc-arrow-on)'); }
      }
      const line = R.L.nodes[cur.n].line;
      if (line >= 0) {
        const ln = codeBox.querySelector(`[data-line="${line}"]`);
        if (ln) {
          ln.classList.add('on');
          const top = ln.offsetTop - codeBox.offsetTop;      // прокручиваем только окно кода, а не страницу
          if (top < codeBox.scrollTop || top + ln.offsetHeight > codeBox.scrollTop + codeBox.clientHeight)
            codeBox.scrollTop = top - codeBox.clientHeight / 2;
        }
      }
      note.innerHTML = `<span class="step-n">Step ${k + 1} / ${steps.length}</span> ${ctx.mdInline(cur.note)}`;
    }
    const playBtn = main.querySelector('[data-act="play"]');
    // Останавливает автопроход и возвращает кнопке исходную подпись.
    function stop() { clearInterval(flowTimer); flowTimer = null; playBtn.textContent = 'Play'; }
    /* Выполняет команду a: step, back, reset или play (повторный play — пауза) и перерисовывает шаг.
       Любая ручная команда прерывает автопроход. */
    function act(a) {
      if (a !== 'play') stop();
      if (a === 'step') k = Math.min(k + 1, steps.length - 1);
      else if (a === 'back') k = Math.max(k - 1, -1);
      else if (a === 'reset') k = -1;
      else if (a === 'play') {
        if (flowTimer) { stop(); return; }
        // Play после последнего шага начинает проход сначала.
        if (k >= steps.length - 1) k = -1;
        playBtn.textContent = 'Pause';
        flowTimer = setInterval(() => {
          // Пользователь ушёл со страницы — таймер больше не нужен.
          if (!document.body.contains(playBtn)) { stop(); return; }
          if (k >= steps.length - 1) { stop(); return; }
          k++; paint();
        }, 1100);
      }
      paint();
    }
    main.querySelector('.flow-controls').addEventListener('click', (e) => {
      const b = e.target.closest('[data-act]');
      if (b) act(b.dataset.act);
    });
    main.onkeydown = null;
    /* Стрелки ← и → листают шаги. Обработчик висит на document, чтобы работать без фокуса на схеме.
       При уходе со страницы он снимает себя сам при первом же нажатии клавиши. */
    const onKey = (e) => {
      if (!document.body.contains(playBtn)) { document.removeEventListener('keydown', onKey); return; }
      // В полях ввода и редакторе стрелки должны двигать курсор.
      if (e.target.closest && e.target.closest('input, textarea, .CodeMirror')) return;
      if (e.key === 'ArrowRight') { act('step'); e.preventDefault(); }
      else if (e.key === 'ArrowLeft') { act('back'); e.preventDefault(); }
    };
    document.addEventListener('keydown', onKey);
    bindNewWindow(main);
    paint();
  }

  /* =================================================================== страница зависимостей */
  // Размеры графа в единицах SVG: ширина и высота узла, шаг колонок и строк, поля.
  // Узел узкий и двухстрочный, чтобы весь граф занимал меньше места по ширине.
  const DW = 146, DH = 44, COLW = 184, ROWH = 56, DPAD = 24;
  const DEFAULT_ZOOM = 0.9;      // меньше текст в узлах уже плохо читается; общий вид даёт кнопка Fit
  const LINE_CHARS = 18;         // столько знаков полужирного текста 12.5px помещается в строку узла

  /* Делит название на одну или две строки по пробелам; возвращает массив строк.
     Слово длиннее строки не разрывается. */
  function wrapTitle(title) {
    if (title.length <= LINE_CHARS) return [title];
    const words = title.split(' ');
    let best = [title], bestLen = title.length;
    for (let i = 1; i < words.length; i++) {
      const pair = [words.slice(0, i).join(' '), words.slice(i).join(' ')];
      const len = Math.max(pair[0].length, pair[1].length);
      if (len < bestLen) { best = pair; bestLen = len; }
    }
    return best;
  }

  /* Раскладывает понятия по колонкам и строкам. Возвращает {byId, width, height, levels}: понятия по id
     с координатами центра x, y и списком kids (кто от них зависит), размер рисунка и число уровней. */
  function layoutDeps() {
    const byId = {};
    CONCEPTS.forEach(([id, group, title, deps, cmds, lessons, desc], i) => { byId[id] = { id, group, title, deps, cmds, lessons, desc, i, kids: [] }; });
    for (const n of Object.values(byId)) for (const d of n.deps) byId[d].kids.push(n.id);
    const level = {};
    // Уровень понятия — длина самого длинного пути от корня, с запоминанием в level. Так любая
    // зависимость оказывается левее того, что на ней строится.
    const lv = (id) => level[id] != null ? level[id] : (level[id] = byId[id].deps.length ? 1 + Math.max(...byId[id].deps.map(lv)) : 0);
    Object.keys(byId).forEach(lv);
    const cols = [];
    for (const id in byId) (cols[level[id]] = cols[level[id]] || []).push(id);
    cols.forEach(c => c.sort((a, b) => byId[a].i - byId[b].i));
    const pos = {};
    // Позиция в колонке отсчитывается от её середины, поэтому колонки разной высоты центрированы.
    const setPos = () => cols.forEach(c => c.forEach((id, k) => { pos[id] = k - (c.length - 1) / 2; }));
    setPos();
    // Средняя позиция соседей или null, если соседей нет.
    const avg = (ids) => ids.length ? ids.reduce((s, x) => s + pos[x], 0) / ids.length : null;
    // Уменьшаем пересечения стрелок: колонка сортируется по средней позиции соседей, попеременно
    // слева направо (по зависимостям) и справа налево (по зависящим). Число проходов взято с запасом.
    for (let iter = 0; iter < 6; iter++) {
      const order = iter % 2 === 0 ? cols.map((_, i) => i).slice(1) : cols.map((_, i) => i).reverse().slice(1);
      for (const ci of order) {
        const key = (id) => { const a = avg(iter % 2 === 0 ? byId[id].deps : byId[id].kids); return a == null ? pos[id] : a; };
        cols[ci].sort((a, b) => key(a) - key(b));
        setPos();
      }
    }
    const maxRows = Math.max(...cols.map(c => c.length));
    for (const n of Object.values(byId)) {
      n.x = DPAD + level[n.id] * COLW + DW / 2;
      n.y = DPAD + (pos[n.id] + (maxRows - 1) / 2) * ROWH + DH / 2;
    }
    return { byId, width: DPAD * 2 + (cols.length - 1) * COLW + DW, height: DPAD * 2 + (maxRows - 1) * ROWH + DH, levels: cols.length };
  }

  /* Собирает всё, до чего можно дойти от id по связям key: 'deps' — всё нужное заранее,
     'kids' — всё, что строится на понятии. Возвращает Set без самого id. */
  function closure(byId, id, key) {
    const seen = new Set();
    const walk = (x) => { for (const y of byId[x][key]) if (!seen.has(y)) { seen.add(y); walk(y); } };
    walk(id);
    return seen;
  }

  /* Возвращает порядок изучения понятия id с нуля: массив id, где зависимости стоят раньше
     зависящих от них понятий (обход в глубину), последним — сам id. */
  function learningOrder(byId, id) {
    const need = closure(byId, id, 'deps');
    need.add(id);
    const out = [], done = new Set();
    const visit = (x) => { if (done.has(x)) return; done.add(x); byId[x].deps.forEach(visit); out.push(x); };
    visit(id);
    return out.filter(x => need.has(x));
  }

  // Текущий масштаб графа: 1 — единица SVG равна пикселю.
  let depZoom = 1;
  /* Отрисовывает страницу зависимостей в main. id — понятие, выбранное при открытии (может не быть).
     ctx — тот же, что у renderFlow. Побочные эффекты: заменяет содержимое main и заголовок вкладки;
     при выборе понятия меняет адрес страницы. */
  function renderDeps(main, id, ctx) {
    const G = layoutDeps();
    const byId = G.byId;
    document.title = 'Dependencies · Python Tutorial';
    main.innerHTML = `<div class="map-page">
      <div class="map-head"><div><h1>Dependencies</h1><p class="map-sub">Понятия Python и что нужно знать перед каждым из них. Стрелка ведёт от того, что нужно сначала, к тому, что на нём строится. Нажмите на понятие или найдите ключевое слово или функцию.</p></div>${newWindowButton('#/deps' + (id ? '/' + id : ''))}</div>
      <div class="deps-toolbar">
        <input type="search" class="deps-search" placeholder="Find a keyword or function: for, dict, yield, bisect, np.array…" aria-label="Search concepts, keywords and functions">
        <span class="deps-count"></span>
        <div class="deps-zoom"><button class="btn" data-z="-" title="Zoom out">−</button><button class="btn" data-z="fit" title="Fit to width">Fit</button><button class="btn" data-z="+" title="Zoom in">+</button></div>
      </div>
      <div class="deps-legend">${Object.entries(GROUPS).map(([g, t]) => `<span><i class="lg g-${g}"></i>${esc(t)}</span>`).join('')}</div>
      <div class="deps-layout">
        <div class="deps-canvas"></div>
        <aside class="deps-side"></aside>
      </div></div>`;
    const canvas = main.querySelector('.deps-canvas');
    const side = main.querySelector('.deps-side');
    const svg = svgEl('svg', { viewBox: `0 0 ${G.width} ${G.height}`, class: 'deps-svg', role: 'img', 'aria-label': 'Dependency graph of Python concepts' }, canvas);
    const defs = svgEl('defs', {}, svg);
    const m = svgEl('marker', { id: 'dp-arrow', viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 6, markerHeight: 6, orient: 'auto' }, defs);
    svgEl('path', { d: 'M0,0 L10,5 L0,10 z', class: 'dp-arrowhead' }, m);
    const ge = svgEl('g', {}, svg), gn = svgEl('g', {}, svg);
    const edges = [];
    for (const n of Object.values(byId)) for (const d of n.deps) {
      const a = byId[d];
      const x1 = a.x + DW / 2, y1 = a.y, x2 = n.x - DW / 2 - 2, y2 = n.y;
      // Управляющие точки кривой Безье отстоят по горизонтали: стрелка выходит и входит ровно.
      const dx = Math.max(40, (x2 - x1) * 0.45);
      const p = svgEl('path', { d: `M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}`, class: 'dp-edge', 'marker-end': 'url(#dp-arrow)' }, ge);
      edges.push({ f: d, t: n.id, el: p });
    }
    const nodeEls = {};
    for (const n of Object.values(byId)) {
      const g = svgEl('g', { class: `dp-node g-${n.group}`, 'data-id': n.id, tabindex: 0, role: 'button', 'aria-label': n.title }, gn);
      svgEl('rect', { x: n.x - DW / 2, y: n.y - DH / 2, width: DW, height: DH, rx: 8 }, g);
      svgEl('rect', { x: n.x - DW / 2, y: n.y - DH / 2, width: 6, height: DH, rx: 3, class: 'dp-stripe' }, g);
      const lines = wrapTitle(n.title);
      lines.forEach((line, i) => {
        const t = svgEl('text', { x: n.x + 3, y: n.y + (i - (lines.length - 1) / 2) * 15 + 4.5, 'text-anchor': 'middle' }, g);
        t.textContent = line;
      });
      // Всплывающая подсказка браузера с полным названием.
      const tip = svgEl('title', {}, g);
      tip.textContent = n.title;
      nodeEls[n.id] = g;
    }

    // Задаёт масштаб z в пределах 0.35…2. Меняется только ширина: высоту держит viewBox.
    function applyZoom(z) {
      depZoom = Math.min(2, Math.max(0.35, z));
      svg.style.width = (G.width * depZoom) + 'px';
    }
    // Вписывает граф в ширину окна, но не увеличивает его сверх 100 %.
    function fit() { applyZoom(Math.min(1, (canvas.clientWidth - 4) / G.width)); }

    let selected = null;
    /* Выбирает понятие nid (null или неизвестный id снимает выбор): подсвечивает пути в графе, заполняет
       панель справа и прокручивает граф к узлу. push: false — не менять адрес (открытие страницы),
       'noscroll' — не прокручивать (сейчас не используется), иначе — обычный выбор. */
    function select(nid, push) {
      selected = nid && byId[nid] ? nid : null;
      svg.classList.toggle('has-sel', !!selected);
      Object.values(nodeEls).forEach(el => el.classList.remove('sel', 'anc', 'desc'));
      edges.forEach(e => e.el.classList.remove('e-anc', 'e-desc'));
      // Кнопка «New window» должна открывать то же понятие, что выбрано сейчас.
      const nw = main.querySelector('.map-newwin');
      if (nw) nw.dataset.hash = '#/deps' + (selected ? '/' + selected : '');
      // replaceState не вызывает hashchange: страница не перерисовывается, а «Назад» не копит каждый клик.
      if (push !== false) history.replaceState(null, '', '#/deps' + (selected ? '/' + selected : ''));
      if (!selected) {
        side.innerHTML = `<div class="deps-empty"><h2>Python language map</h2><p>${CONCEPTS.length} concepts, ${edges.length} dependencies, ${G.levels} levels.</p><p>Выберите понятие, чтобы увидеть, что нужно знать до него (подсвечено синим) и что на нём строится (зелёным), а также порядок изучения и уроки.</p></div>`;
        return;
      }
      const anc = closure(byId, selected, 'deps'), desc = closure(byId, selected, 'kids');
      nodeEls[selected].classList.add('sel');
      anc.forEach(x => nodeEls[x].classList.add('anc'));
      desc.forEach(x => nodeEls[x].classList.add('desc'));
      edges.forEach(e => {
        // Подсвечиваются только рёбра внутри цепочки: ведущие к выбранному понятию и идущие от него.
        if ((anc.has(e.f)) && (anc.has(e.t) || e.t === selected)) e.el.classList.add('e-anc');
        if ((desc.has(e.t)) && (desc.has(e.f) || e.f === selected)) e.el.classList.add('e-desc');
      });
      const n = byId[selected];
      const chip = (x) => `<button class="dep-chip g-${byId[x].group}" data-go="${x}">${esc(byId[x].title)}</button>`;
      const path = learningOrder(byId, selected);
      side.innerHTML = `<div class="deps-detail">
        <div class="deps-group g-${n.group}">${esc(GROUPS[n.group])}</div>
        <h2>${esc(n.title)}</h2>
        <div class="flow-desc">${ctx.md(n.desc)}</div>
        <div class="deps-sec"><b>Keywords &amp; functions</b><div class="cmd-chips">${n.cmds.map(c => `<code>${esc(c)}</code>`).join('')}</div></div>
        <div class="deps-sec"><b>Requires</b><div>${n.deps.length ? n.deps.map(chip).join('') : '<span class="muted">nothing — a starting point</span>'}</div></div>
        <div class="deps-sec"><b>Unlocks</b><div>${n.kids.length ? n.kids.map(chip).join('') : '<span class="muted">—</span>'}</div></div>
        ${path.length > 1 ? `<div class="deps-sec"><b>Learning order from scratch</b><ol class="deps-path">${path.map(x => `<li><a href="#/deps/${x}" data-go="${x}" class="${x === selected ? 'cur' : ''}">${esc(byId[x].title)}</a></li>`).join('')}</ol></div>` : ''}
        ${n.lessons.length ? `<div class="map-lessons"><b>Lessons</b>${lessonLinks(n.lessons, ctx)}</div>` : ''}
      </div>`;
      const el = nodeEls[selected];
      if (el && push !== 'noscroll') {
        const bb = byId[selected];
        const cx = bb.x * depZoom - canvas.clientWidth / 2, cy = bb.y * depZoom - canvas.clientHeight / 2;
        // При выборе на странице прокрутка плавная. При открытии (push === false) позиция ставится
        // сразу: выбранный узел должен быть виден с первого показа, без ожидания анимации.
        canvas.scrollTo({ left: Math.max(0, cx), top: Math.max(0, cy), behavior: push === false ? 'auto' : 'smooth' });
      }
    }

    // Повторный клик по выбранному узлу и клик по пустому месту снимают выбор.
    svg.addEventListener('click', (e) => {
      const g = e.target.closest('.dp-node');
      select(g ? (g.dataset.id === selected ? null : g.dataset.id) : null, true);
    });
    // Узлы доступны с клавиатуры: Tab переходит между ними, Enter и пробел выбирают.
    svg.addEventListener('keydown', (e) => {
      const g = e.target.closest && e.target.closest('.dp-node');
      if (g && (e.key === 'Enter' || e.key === ' ')) { select(g.dataset.id); e.preventDefault(); }
    });
    // Понятия в панели справа выбираются на месте, без перехода по ссылке.
    side.addEventListener('click', (e) => {
      const b = e.target.closest('[data-go]');
      if (b) { e.preventDefault(); select(b.dataset.go); }
    });

    const search = main.querySelector('.deps-search'), count = main.querySelector('.deps-count');
    /* Ищет подстроку без учёта регистра в названиях и командах понятий. Помечает найденные узлы классом
       hit, пишет их число и названия. Возвращает найденные понятия (пустой массив без запроса). */
    function doSearch() {
      const q = search.value.trim().toLowerCase();
      Object.values(nodeEls).forEach(el => el.classList.remove('hit'));
      svg.classList.toggle('searching', !!q);
      if (!q) { count.textContent = ''; return []; }
      const hits = Object.values(byId).filter(n => n.title.toLowerCase().includes(q) || n.cmds.some(c => c.toLowerCase().includes(q)));
      hits.forEach(n => nodeEls[n.id].classList.add('hit'));
      count.textContent = hits.length ? `${hits.length} match${hits.length > 1 ? 'es' : ''}: ${hits.map(n => n.title).join(', ')}` : 'no matches';
      return hits;
    }
    search.addEventListener('input', doSearch);
    search.addEventListener('keydown', (e) => {
      // Enter выбирает первое найденное понятие, Escape очищает поиск.
      if (e.key === 'Enter') { const h = doSearch(); if (h.length) select(h[0].id); }
      if (e.key === 'Escape') { search.value = ''; doSearch(); }
    });
    main.querySelector('.deps-zoom').addEventListener('click', (e) => {
      const b = e.target.closest('[data-z]');
      if (!b) return;
      if (b.dataset.z === 'fit') fit(); else applyZoom(depZoom * (b.dataset.z === '+' ? 1.2 : 1 / 1.2));
    });
    bindNewWindow(main);
    applyZoom(DEFAULT_ZOOM);
    // Без выбранного понятия показываем начало графа: корень стоит по центру высоты.
    canvas.scrollTop = Math.max(0, (G.height * depZoom - canvas.clientHeight) / 2);
    select(id, false);
  }

  // CHARTS и CONCEPTS открыты наружу, чтобы данные карт можно было проверить из консоли.
  window.Maps = { renderFlow, renderDeps, CHARTS, CONCEPTS };
})();
