(() => {
const D = window.DATOS, NS = 'http://www.w3.org/2000/svg';
const OCRE = '#C46E14', AZUL = '#0080A0', GRIS = '#A9B4B5', LINEA = '#DDD6C9', PAPEL = '#FFFDF9';
const nf = (x, d = 0) => x == null ? '–' : x.toLocaleString('es-ES', {minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: 'always'});
const pct = p => p == null ? '–' : p === 0 ? '0 %' : p < .01 ? '<1 %' : p > .99 ? '>99 %' : nf(100 * p) + ' %';
const $ = s => document.querySelector(s);
const el = (t, a = {}, h) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (h != null) e.textContent = h; return e; };
const globo = document.createElement('div'); globo.id = 'globo'; globo.hidden = true; document.body.append(globo);
function avisa(nodo, texto) {
  const pon = e => { globo.textContent = texto; globo.hidden = false;
    const x = e.clientX ?? nodo.getBoundingClientRect().x, y = e.clientY ?? nodo.getBoundingClientRect().y;
    globo.style.left = Math.max(8, Math.min(x + 14, innerWidth - globo.offsetWidth - 8)) + 'px';
    globo.style.top = Math.max(8, y - globo.offsetHeight - 12) + 'px'; };
  nodo.addEventListener('pointermove', pon); nodo.addEventListener('pointerdown', pon);
  nodo.addEventListener('pointerleave', () => globo.hidden = true);
}
const ticks = (max, n = 5) => { const b = max / n, p = 10 ** Math.floor(Math.log10(b)), s = [1, 2, 2.5, 5, 10].find(k => k * p >= b) * p; const r = []; for (let v = 0; v <= max + s * .001; v += s) r.push(+v.toFixed(6)); if (r.at(-1) < max) r.push(+(r.at(-1) + s).toFixed(6)); return r; };
function tabla(cab, filas, yo) {
  const t = document.createElement('table'), h = t.createTHead().insertRow();
  cab.forEach(c => { const th = document.createElement('th'); th.scope = 'col'; th.textContent = c; h.append(th); });
  const b = t.createTBody(); filas.forEach((f, i) => { const r = b.insertRow(); if (yo && yo(i)) r.className = 'yo'; f.forEach(c => r.insertCell().textContent = c); });
  return t;
}
// Monta un gráfico en <figure id=…>: dibuja(svg, ancho) y su tabla equivalente.
function grafico(id, {alto, dibuja, cab, filas, leyenda}) {
  const f = document.getElementById(id); if (!f) return;
  const z = f.querySelector('.lienzo'); z.replaceChildren();
  if (leyenda) { const l = document.createElement('div'); l.className = 'leyenda'; leyenda.forEach(([c, t]) => { const s = document.createElement('span'), i = document.createElement('i'); i.style.background = c; s.append(i, t); l.append(s); }); z.append(l); }
  const caja = document.createElement('div'), tab = document.createElement('div'); tab.className = 'tabla'; tab.hidden = true; tab.append(tabla(cab, filas)); z.append(caja, tab);
  const pinta = () => { const w = Math.max(280, caja.clientWidth || 600), H = typeof alto === 'function' ? alto(w) : alto, s = el('svg', {viewBox: `0 0 ${w} ${H}`, role: 'img', 'aria-label': f.querySelector('h3').textContent}); dibuja(s, w, H); caja.replaceChildren(s); };
  const b = f.querySelector('button'); b.textContent = 'Ver tabla'; b.onclick = () => { tab.hidden = !tab.hidden; caja.hidden = !tab.hidden; b.textContent = tab.hidden ? 'Ver tabla' : 'Ver gráfico'; if (tab.hidden) pinta(); };
  pinta(); let ant = innerWidth; addEventListener('resize', () => { if (innerWidth !== ant && !caja.hidden) { ant = innerWidth; pinta(); } });
}
function eje(s, w, H, m, tk, fmt) { const max = tk.at(-1), y = v => H - m.b - (v / max) * (H - m.b - m.t);
  tk.forEach(v => { s.append(el('line', {x1: m.l, x2: w - m.r, y1: y(v), y2: y(v), stroke: LINEA}), el('text', {x: m.l - 8, y: y(v) + 4, 'text-anchor': 'end'}, fmt(v))); }); return y; }
const barra = (x, y, a, h) => { const r = Math.min(4, a / 2, h); return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + a - r}Q${x + a},${y} ${x + a},${y + r}V${y + h}Z`; };
// Columnas. d: [{x, y, color, globo, valor}]
function columnas(id, d, {fmt = v => nf(v), max, cab, filas, leyenda, alto = 300, etiqueta = () => false, cada}) {
  grafico(id, {alto, cab, filas, leyenda, dibuja(s, w, H) {
    const m = {l: 44, r: 6, t: 22, b: 30}, y = eje(s, w, H, m, ticks(max ?? Math.max(...d.map(q => q.y))), fmt), p = (w - m.l - m.r) / d.length, a = Math.min(24, p - 2);
    const salto = cada ?? Math.ceil(d.length * 48 / (w - m.l));
    d.forEach((q, i) => { const x = m.l + i * p + (p - a) / 2, h = y(0) - y(q.y);
      if (q.y != null) { if (h > 0) s.append(el('path', {d: barra(x, y(q.y), a, h), fill: q.color})); if (etiqueta(q, i)) s.append(el('text', {x: x + a / 2, y: y(q.y) - 6, 'text-anchor': 'middle', class: 'fuerte'}, q.valor ?? fmt(q.y))); }
      if ((d.length - 1 - i) % salto === 0) s.append(el('text', {x: x + a / 2, y: H - 10, 'text-anchor': 'middle'}, q.x));
      const z = el('rect', {x: m.l + i * p, y: m.t, width: p, height: H - m.t - m.b, class: 'zona'}); avisa(z, q.globo); s.append(z); });
  }});
}
// Mancuernas: casa frente a fuera, una fila por temporada.
function mancuernas(id, d, {fmt, max, cab, filas}) {
  grafico(id, {alto: 30 + d.length * 24, cab, filas, leyenda: [[OCRE, 'En casa'], [AZUL, 'Fuera']], dibuja(s, w, H) {
    const l = 66, r = 14, x = v => l + (v / max) * (w - l - r);
    ticks(max).filter(v => v <= max).forEach(v => s.append(el('line', {x1: x(v), x2: x(v), y1: 4, y2: H - 22, stroke: LINEA}), el('text', {x: x(v), y: H - 6, 'text-anchor': 'middle'}, fmt(v))));
    d.forEach((q, i) => { const y = 16 + i * 24; s.append(el('text', {x: 0, y: y + 4}, q.x), el('line', {x1: x(q.a), x2: x(q.b), y1: y, y2: y, stroke: GRIS, 'stroke-width': 2}));
      [[q.b, AZUL], [q.a, OCRE]].forEach(([v, c]) => s.append(el('circle', {cx: x(v), cy: y, r: 6, fill: c, stroke: PAPEL, 'stroke-width': 2})));
      const z = el('rect', {x: 0, y: y - 12, width: w, height: 24, class: 'zona'}); avisa(z, q.globo); s.append(z); });
  }});
}
// Líneas. series: [{nombre, color, v:[…]}]; invertida para puestos.
function lineas(id, series, {alto = 320, invertida, max, nombreX, fmt = v => nf(v), cab, filas}) {
  grafico(id, {alto, cab, filas, leyenda: series.map(s => [s.color, s.nombre]), dibuja(s, w, H) {
    const m = {l: 40, r: 14, t: 12, b: 34}, n = Math.max(...series.map(q => q.v.length)), x = i => m.l + (i / (n - 1)) * (w - m.l - m.r);
    let y; if (invertida) { y = v => m.t + ((v - 1) / (max - 1)) * (H - m.t - m.b); [1, 5, 10, 15, max].forEach(v => s.append(el('line', {x1: m.l, x2: w - m.r, y1: y(v), y2: y(v), stroke: LINEA}), el('text', {x: m.l - 8, y: y(v) + 4, 'text-anchor': 'end'}, v + '.º'))); }
    else y = eje(s, w, H, m, ticks(max ?? Math.max(...series.flatMap(q => q.v))), fmt);
    [0, 9, 18, 27, n - 1].forEach(i => i < n && s.append(el('text', {x: x(i), y: H - 10, 'text-anchor': i ? (i === n - 1 ? 'end' : 'middle') : 'start'}, (i ? '' : nombreX + ' ') + (i + 1))));
    series.forEach(q => { s.append(el('path', {d: 'M' + q.v.map((v, i) => x(i) + ',' + y(v)).join('L'), fill: 'none', stroke: q.color, 'stroke-width': 2, 'stroke-linejoin': 'round'})); s.append(el('circle', {cx: x(q.v.length - 1), cy: y(q.v.at(-1)), r: 4.5, fill: q.color, stroke: PAPEL, 'stroke-width': 2})); });
    const g = (w - m.l - m.r) / (n - 1); for (let i = 0; i < n; i++) { const z = el('rect', {x: x(i) - g / 2, y: m.t, width: g, height: H - m.t - m.b, class: 'zona'}); avisa(z, `${nombreX} ${i + 1}\n` + series.filter(q => q.v[i] != null).map(q => `${q.nombre}: ${fmt(q.v[i])}${invertida ? '.º' : ''}`).join('\n')); s.append(z); }
  }});
}
const opciones = (sel, v, act) => { sel.replaceChildren(...v.map(([a, b]) => new Option(b, a, false, a === act))); };
const fichas = (id, v) => { const c = document.getElementById(id); if (c) c.replaceChildren(...v.map(([n, t]) => { const d = document.createElement('div'), b = document.createElement('b'), s = document.createElement('span'); b.textContent = n; s.textContent = t; d.append(b, s); return d; })); };
const DIV = {primera: 'Primera', segunda: 'Segunda', acb: 'ACB', 'primera-feb': 'Primera FEB'};

// ---- UD Las Palmas
if ($('#ud-historia')) {
  const colorDiv = c => c === 'primera' ? OCRE : AZUL;
  const general = () => { const f = $('#f-comp').value, d = D.ud.filter(t => f === 'todas' || t.comp === f), ley = [[OCRE, 'Primera'], [AZUL, 'Segunda']].filter((_, i) => f === 'todas' || (f === 'primera') === !i);
    columnas('ud-historia', d.map(t => ({x: t.etiqueta, y: t.ppp, color: colorDiv(t.comp), globo: `${t.etiqueta} · ${DIV[t.comp]}\n${nf(t.ppp, 2)} puntos por partido\n${t.puntos} puntos, ${t.puesto}.º de ${t.equipos}${t.completa ? '' : ' (en curso)'}\n${t.v} V, ${t.e} E, ${t.d} D`})), {fmt: v => nf(v, 1), max: 2, leyenda: ley, cab: ['Temporada', 'Liga', 'PJ', 'V', 'E', 'D', '% V', 'GF', 'GC', 'Dif.', 'Puntos', 'Por partido', 'Puesto'], filas: d.map(t => [t.etiqueta, DIV[t.comp], t.pj, t.v, t.e, t.d, nf(t.pct, 1), t.favor, t.contra, t.favor - t.contra, t.puntos, nf(t.ppp, 2), t.puesto + '.º'])});
    columnas('ud-goles', d.map(t => { const g = (t.favor - t.contra) / t.pj; return {x: t.etiqueta, y: t.favor / t.pj, color: colorDiv(t.comp), globo: `${t.etiqueta} · ${DIV[t.comp]}\nA favor: ${t.favor} (${nf(t.favor / t.pj, 2)} por partido)\nEn contra: ${t.contra} (${nf(t.contra / t.pj, 2)})\nDiferencia: ${t.favor - t.contra}`}; }), {fmt: v => nf(v, 1), leyenda: ley, cab: ['Temporada', 'Liga', 'A favor', 'En contra', 'A favor por partido', 'En contra por partido'], filas: d.map(t => [t.etiqueta, DIV[t.comp], t.favor, t.contra, nf(t.favor / t.pj, 2), nf(t.contra / t.pj, 2)])});
    mancuernas('ud-campo', d.map(t => ({x: t.etiqueta, a: t.casa_ppp, b: t.fuera_ppp, globo: `${t.etiqueta} · ${DIV[t.comp]}\nEn casa: ${nf(t.casa_ppp, 2)} (${t.casa_v} V, ${t.casa_e} E, ${t.casa_d} D)\nFuera: ${nf(t.fuera_ppp, 2)} (${t.fuera_v} V, ${t.fuera_e} E, ${t.fuera_d} D)`})), {fmt: v => nf(v, 1), max: 2.5, cab: ['Temporada', 'Liga', 'Casa: puntos por partido', 'Casa: GF-GC', 'Fuera: puntos por partido', 'Fuera: GF-GC'], filas: d.map(t => [t.etiqueta, DIV[t.comp], nf(t.casa_ppp, 2), `${t.casa_f}-${t.casa_c}`, nf(t.fuera_ppp, 2), `${t.fuera_f}-${t.fuera_c}`])}); };
  const una = () => { const t = D.ud.find(q => q.etiqueta === $('#f-temp').value), r = Object.fromEntries(D.rachas.filter(q => q.etiqueta === t.etiqueta).map(q => [q.tipo, q.n]));
    fichas('ud-fichas', [[t.puesto + '.º', `en ${DIV[t.comp]}${t.completa ? '' : ', en curso'}`], [t.puntos, `puntos en ${t.pj} partidos`], [`${t.v}-${t.e}-${t.d}`, 'victorias, empates y derrotas'], [`${t.favor}-${t.contra}`, 'goles a favor y en contra'], ...('sin perder' in r ? [[r.victorias ?? 0, 'victorias seguidas, la mejor racha'], [r['sin perder'], 'partidos seguidos sin perder'], [r.derrotas ?? 0, 'derrotas seguidas, la peor racha']] : [])]);
    $('#ud-sin-fechas').hidden = 'sin perder' in r; };
  const dos = () => { const a = $('#f-a').value, b = $('#f-b').value, s = [[a, OCRE], [b, AZUL]].filter(([k], i) => !i || k !== a).map(([k, c]) => ({nombre: `${k} (${DIV[D.jornadas[k].comp]})`, color: c, d: D.jornadas[k]})), n = Math.max(...s.map(q => q.d.puntos.length));
    const filas = c => [...Array(n)].map((_, i) => [i + 1, ...s.map(q => q.d[c][i] ?? '–')]);
    lineas('ud-puntos', s.map(q => ({...q, v: q.d.puntos})), {nombreX: 'Jornada', cab: ['Jornada', ...s.map(q => q.nombre)], filas: filas('puntos')});
    lineas('ud-puesto', s.map(q => ({...q, v: q.d.puesto})), {nombreX: 'Jornada', invertida: true, max: Math.max(...s.map(q => q.d.equipos)), cab: ['Jornada', ...s.map(q => q.nombre)], filas: filas('puesto')}); };
  opciones($('#f-temp'), D.ud.map(t => [t.etiqueta, t.etiqueta]).reverse(), D.ud.at(-1).etiqueta);
  const j = Object.keys(D.jornadas).reverse().map(k => [k, `${k} · ${DIV[D.jornadas[k].comp]}`]); opciones($('#f-a'), j, '2022-23'); opciones($('#f-b'), j, '2014-15');
  $('#f-comp').onchange = general; $('#f-temp').onchange = una; $('#f-a').onchange = $('#f-b').onchange = dos; general(); una(); dos();
  columnas('ud-canarios', D.canarios.map(c => ({x: c.etiqueta, y: c.pct, color: OCRE, valor: nf(c.pct) + ' %', globo: `${c.etiqueta}\n${c.nacidos_en_canarias} de ${c.con_lugar} con lugar de nacimiento conocido\nPlantilla: ${c.plantilla}`})), {fmt: v => nf(v) + ' %', max: 80, cada: innerWidth < 500 ? 3 : 1, etiqueta: (q, i) => innerWidth > 700 || i === 0 || i === D.canarios.length - 1, cab: ['Temporada', 'Plantilla', 'Con lugar conocido', 'Nacidos en Canarias', '%'], filas: D.canarios.map(c => [c.etiqueta, c.plantilla, c.con_lugar, c.nacidos_en_canarias, nf(c.pct, 1)])});
}
// ---- Granca
if ($('#gr-historia')) {
  const d = D.granca, col = t => t.comp === 'acb' ? OCRE : AZUL;
  columnas('gr-historia', d.map(t => ({x: t.etiqueta, y: t.pct, color: col(t), valor: nf(t.pct) + ' %', globo: `${t.etiqueta} · ${DIV[t.comp]}\n${t.v} victorias y ${t.d} derrotas${t.completa ? '' : t.comp === 'acb' ? ' (liga suspendida)' : ' (en curso)'}\nDiferencia: ${nf((t.favor - t.contra) / t.pj, 1)} puntos por partido`})), {fmt: v => nf(v) + ' %', max: 100, leyenda: [[OCRE, 'ACB'], [AZUL, 'Primera FEB (en curso)']], etiqueta: (q, i) => i === d.length - 1 || (i === d.length - 2 && innerWidth > 700), cab: ['Temporada', 'Liga', 'PJ', 'V', 'D', '% V', 'Puntos a favor', 'En contra', 'Diferencia por partido'], filas: d.map(t => [t.etiqueta, DIV[t.comp], t.pj, t.v, t.d, nf(t.pct, 1), nf(t.favor), nf(t.contra), nf((t.favor - t.contra) / t.pj, 1)])});
  mancuernas('gr-campo', d.map(t => ({x: t.etiqueta, a: t.casa_pct, b: t.fuera_pct, globo: `${t.etiqueta} · ${DIV[t.comp]}\nEn casa: ${t.casa_v}-${t.casa_d} (${nf(t.casa_pct)} %)\nFuera: ${t.fuera_v}-${t.fuera_d} (${nf(t.fuera_pct)} %)`})), {fmt: v => nf(v) + ' %', max: 100, cab: ['Temporada', 'Liga', 'Casa', '% casa', 'Fuera', '% fuera'], filas: d.map(t => [t.etiqueta, DIV[t.comp], `${t.casa_v}-${t.casa_d}`, nf(t.casa_pct, 1), `${t.fuera_v}-${t.fuera_d}`, nf(t.fuera_pct, 1)])});
  const J = D.jugadores, M = [['puntos', 'Puntos'], ['rebotes', 'Rebotes'], ['asistencias', 'Asistencias'], ['robos', 'Robos'], ['tapones', 'Tapones'], ['valoracion', 'Valoración']];
  const comp = () => { const a = J.find(q => q.jugador === $('#j-a').value), b = J.find(q => q.jugador === $('#j-b').value), k = $('#j-modo').value; const v = (j, m) => j[k === '40' ? m + '_40' : m];
    const f = [['Partidos', a.partidos, b.partidos], ['Minutos por partido', nf(a.minutos, 1), nf(b.minutos, 1)], ...M.map(([m, t]) => [t, nf(v(a, m), 1), nf(v(b, m), 1)]), ['% tiros de campo', nf(100 * a.pct_tiros, 1), nf(100 * b.pct_tiros, 1)], ['% triples', nf(100 * a.pct_triples, 1), nf(100 * b.pct_triples, 1)], ['% tiros libres', nf(100 * a.pct_libres, 1), nf(100 * b.pct_libres, 1)]];
    $('#j-tabla').replaceChildren(tabla(['', a.jugador, b.jugador], f)); const c = [a, b].filter(q => q.muestra_corta).map(q => q.jugador); $('#j-aviso').hidden = !c.length; $('#j-aviso').textContent = c.length ? `Muestra corta: ${[...new Set(c)].join(' y ')}. Con menos de 10 partidos o 10 minutos de media, las cifras por 40 minutos engañan.` : ''; };
  const o = J.map(q => [q.jugador, q.jugador]); opciones($('#j-a'), o, J[0].jugador); opciones($('#j-b'), o, J[1].jugador); ['#j-a', '#j-b', '#j-modo'].forEach(q => $(q).onchange = comp); comp();
}
// ---- Simulador
if ($('#si-puesto')) {
  const P = D.proyeccion, sel = $('#s-eq'); opciones(sel, P.map(p => [p.equipo_id, p.nombre]), 'las-palmas');
  const pinta = () => { const p = P.find(q => q.equipo_id === sel.value), d = D.distribucion[p.equipo_id];
    fichas('si-fichas', [[pct(p.p_ascenso), 'sube a Primera'], [pct(p.p_directo), 'sube directo (1.º o 2.º)'], [pct(p.p_playoff), 'juega el playoff'], [pct(p.p_descenso), 'baja'], [nf(p.puntos_esperados), 'puntos esperados'], [`${nf(p.puntos_p10)}–${nf(p.puntos_p90)}`, 'puntos en 8 de cada 10 simulaciones']]);
    const zona = v => v <= 2 ? OCRE : v <= 6 ? '#F0A840' : v >= 19 ? '#0A3440' : GRIS;
    columnas('si-puesto', d.puesto.map(([v, q]) => ({x: v + '.º', y: 100 * q, color: zona(v), globo: `${v}.º: ${pct(q)}`})), {fmt: v => nf(v) + ' %', leyenda: [[OCRE, 'Ascenso directo'], ['#F0A840', 'Playoff'], [GRIS, 'Sigue en Segunda'], ['#0A3440', 'Descenso']], cab: ['Puesto', 'Probabilidad'], filas: d.puesto.map(([v, q]) => [v + '.º', nf(100 * q, 1) + ' %'])});
    const min = d.puntos[0][0], max = d.puntos.at(-1)[0], mapa = new Map(d.puntos); const todos = [...Array(max - min + 1)].map((_, i) => [min + i, mapa.get(min + i) ?? 0]);
    columnas('si-puntos', todos.map(([v, q]) => ({x: v, y: 100 * q, color: v >= p.puntos_p10 && v <= p.puntos_p90 ? AZUL : GRIS, globo: `${v} puntos: ${pct(q)}`})), {fmt: v => nf(v) + ' %', leyenda: [[AZUL, '8 de cada 10 simulaciones'], [GRIS, 'Resto']], cab: ['Puntos', 'Probabilidad'], filas: todos.map(([v, q]) => [v, nf(100 * q, 1) + ' %'])}); };
  sel.onchange = pinta; pinta();
  $('#si-tabla').append(tabla(['Equipo', 'Puntos esperados', '8 de cada 10', 'Directo', 'Playoff', 'Sube', 'Baja'], P.map(p => [p.nombre, nf(p.puntos_esperados), `${nf(p.puntos_p10)}–${nf(p.puntos_p90)}`, pct(p.p_directo), pct(p.p_playoff), pct(p.p_ascenso), pct(p.p_descenso)]), i => P[i].equipo_id === 'las-palmas'));
  const V = D.validacion, REF = ['modelo', 'regresion', 'iguales', 'ritmo'], CAB = ['Liga y momento', 'Modelo', 'Regresión', 'Todos iguales', 'Seguir al mismo ritmo'];
  const errores = (que, d) => tabla(CAB, V.finales.map(f => [`${DIV[f.competicion]}, jornada ${f.corte}`, ...REF.map(r => nf(f[`mae_${que}_${r}`], d))]));
  $('#si-error').append(errores('puntos', 1)); $('#si-error-puesto').append(errores('puesto', 2));
  $('#si-brier').append(tabla(['Partidos', 'N.º', 'Modelo', 'Frecuencias', 'Elo', 'Mejora sobre frecuencias (IC 95 %)', 'Mejora sobre Elo (IC 95 %)'], V.partidos.map(f => [f.grupo, nf(f.partidos), nf(f.brier, 3), nf(f.brier_base, 3), nf(f.brier_elo, 3), `${nf(f.mejora, 3)} (${nf(f.mejora_lo, 3)} a ${nf(f.mejora_hi, 3)})`, `${nf(f.elo, 3)} (${nf(f.elo_lo, 3)} a ${nf(f.elo_hi, 3)})`])));
  $('#si-ud').append(tabla(['Temporada', 'Tras la jornada', 'Puntos previstos', 'Puntos reales', 'Puesto previsto', 'Puesto real', 'Dentro del margen'], V.ud.filter(u => u.corte === 19).map(u => [`${u.temporada}-${String(u.temporada + 1).slice(2)}`, u.corte, nf(u.puntos_modelo), u.puntos_reales, nf(u.puesto_modelo) + '.º', u.puesto_real + '.º', u.dentro_puntos_80 ? 'Sí' : 'No'])));
  grafico('si-calibra', {alto: w => Math.min(380, w), leyenda: [[OCRE, 'Primera'], [AZUL, 'Segunda']], cab: ['Liga', 'Probabilidad que dio el modelo', 'Veces que ocurrió', 'Casos'], filas: V.calibracion.map(c => [DIV[c.comp], nf(100 * c.p) + ' %', nf(100 * c.y) + ' %', nf(c.n)]), dibuja(s, w, H) { const m = {l: 44, r: 12, t: 10, b: 40}, x = v => m.l + v / .8 * (w - m.l - m.r), y = eje(s, w, H, m, [0, .2, .4, .6, .8], v => nf(100 * v) + ' %'); [0, .2, .4, .6, .8].forEach(v => s.append(el('text', {x: x(v), y: H - 20, 'text-anchor': 'middle'}, nf(100 * v) + ' %'))); s.append(el('text', {x: w - m.r, y: H - 3, 'text-anchor': 'end'}, 'Probabilidad que dio el modelo')); s.append(el('line', {x1: x(0), y1: y(0), x2: x(.8), y2: y(.8), stroke: '#4C6870', 'stroke-width': 1.5, 'stroke-dasharray': '6 4'})); V.calibracion.forEach(c => { const p = el('circle', {cx: x(c.p), cy: y(c.y), r: 6, fill: c.comp === 'primera' ? OCRE : AZUL, stroke: PAPEL, 'stroke-width': 2}); avisa(p, `${DIV[c.comp]}\nDio ${nf(100 * c.p)} %\nOcurrió el ${nf(100 * c.y)} %\n${nf(c.n)} casos`); s.append(p); }); }});
}
// ---- Asistencia
if ($('#as-temporada')) {
  const A = D.asistencia, med = v => { v = [...v].sort((a, b) => a - b); const n = v.length; return n % 2 ? v[(n - 1) / 2] : (v[n / 2 - 1] + v[n / 2]) / 2; }, mean = v => v.reduce((a, b) => a + b, 0) / v.length;
  const grupos = (f, d = A) => { const g = new Map(); d.forEach(a => { const k = f(a); g.has(k) ? g.get(k).push(a.asistencia) : g.set(k, [a.asistencia]); }); return [...g].map(([k, v]) => ({k, n: v.length, media: mean(v), mediana: med(v), min: Math.min(...v), max: Math.max(...v)})); };
  const cab = ['', 'Partidos', 'Media', 'Mediana', 'Mínimo', 'Máximo'], fila = g => [g.k, g.n, nf(g.media), nf(g.mediana), nf(g.min), nf(g.max)];
  const t = grupos(a => a.etiqueta), covid = k => k === '2019-20' || k === '2021-22';
  columnas('as-temporada', t.map(g => ({x: g.k, y: g.mediana, color: covid(g.k) ? GRIS : A.find(a => a.etiqueta === g.k).competicion.startsWith('Primera') ? OCRE : AZUL, valor: nf(g.mediana), globo: `${g.k}\nMediana: ${nf(g.mediana)}\nMedia: ${nf(g.media)}\nPartidos con cifra: ${g.n}`})), {etiqueta: () => innerWidth > 600, leyenda: [[OCRE, 'Primera'], [GRIS, 'Segunda, con temporada afectada por la pandemia']], cab, filas: t.map(fila)});
  const pri = A.filter(a => a.competicion.startsWith('Primera')), dias = ['', 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'];
  const franja = a => !a.hora ? 'Sin hora' : a.hora < '15:00' ? 'Antes de las 15:00' : a.hora < '18:00' ? '15:00 a 17:59' : a.hora < '20:30' ? '18:00 a 20:29' : '20:30 o más tarde';
  $('#as-dia').append(tabla(cab, grupos(a => dias[a.dia], pri).sort((a, b) => dias.indexOf(a.k) - dias.indexOf(b.k)).map(fila)));
  $('#as-hora').append(tabla(cab, grupos(franja, pri).sort((a, b) => a.k === 'Antes de las 15:00' ? -1 : b.k === 'Antes de las 15:00' ? 1 : a.k.localeCompare(b.k)).map(fila)));
  const r = grupos(a => a.rival, pri).filter(g => g.n >= 3).sort((a, b) => b.mediana - a.mediana); $('#as-rival').append(tabla(cab, r.map(fila)));
}
})();
