// «¿Y si…?»: repite la liga en el navegador con las mismas fuerzas que usa el modelo en Python.
(() => {
const F = window.FUERZAS, SIMS = 4000, GRUPOS = F.base.length;
const N = F.equipos.length, UD = F.equipos.indexOf('las-palmas'), TFE = F.equipos.indexOf('tenerife');
// Azar con semilla: el mismo escenario da siempre el mismo resultado.
const azar = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const poisson = (l, r) => { const L = Math.exp(-l); let k = 0, p = r(); while (p > L && k < 10) { k++; p *= r(); } return k; };
const tasas = (g, i, j) => { const b = F.base[g]; return [Math.exp(b + F.casa[g] + F.ataque[g][i] - F.defensa[g][j]), Math.exp(b + F.ataque[g][j] - F.defensa[g][i])]; };
const signo = (a, b) => a > b ? 'L' : a < b ? 'V' : 'X';
// Marcador con la corrección de Dixon y Coles por aceptación y rechazo; `pide` obliga a un signo.
function marcador(l, m, r, pide) {
  const tau = (x, y) => x > 1 || y > 1 ? 1 : x ? (y ? 1 - F.rho : 1 + m * F.rho) : (y ? 1 + l * F.rho : 1 - l * m * F.rho), tope = Math.max(1, tau(0, 0), tau(0, 1), tau(1, 0), tau(1, 1));
  for (;;) { const x = poisson(l, r), y = poisson(m, r); if ((!pide || signo(x, y) === pide) && r() * tope <= tau(x, y)) return [x, y]; }
}
function ordena(gl, gv) {
  const pts = new Int32Array(N), dg = new Int32Array(N), gf = new Int32Array(N);
  for (let i = 0; i < N; i++) { pts[i] = F.sanciones[i]; }
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) if (i !== j) { const a = gl[i * N + j], b = gv[i * N + j]; pts[i] += a > b ? 3 : a === b ? 1 : 0; pts[j] += b > a ? 3 : a === b ? 1 : 0; dg[i] += a - b; dg[j] += b - a; gf[i] += a; gf[j] += b; }
  const entre = (i, G, dif) => { let s = 0; for (const j of G) if (j !== i) { const a = gl[i * N + j], b = gv[i * N + j], c = gl[j * N + i], d = gv[j * N + i]; s += dif ? a - b + d - c : (a > b ? 3 : a === b ? 1 : 0) + (d > c ? 3 : c === d ? 1 : 0); } return s; };
  const parte = (G, f) => { const m = new Map(); G.forEach(i => { const v = f(i); m.has(v) ? m.get(v).push(i) : m.set(v, [i]); }); return [...m].sort((a, b) => b[0] - a[0]).map(q => q[1]); };
  // Si un criterio separa a alguien, se vuelve a empezar con los que siguen igualados.
  const desata = G => { if (G.length < 2) return G; for (const d of [false, true]) { const t = parte(G, i => entre(i, G, d)); if (t.length > 1) return t.flatMap(desata); } return [...G].sort((a, b) => dg[b] - dg[a] || gf[b] - gf[a]); };
  return [parte([...Array(N).keys()], i => pts[i]).flatMap(desata), pts];
}
function pasa(g, mejor, peor, r) { // ida en casa del peor; vuelta y prórroga en casa del mejor
  const [a, b] = tasas(g, peor, mejor), [c, d] = tasas(g, mejor, peor), ida = marcador(a, b, r), vta = marcador(c, d, r); let x = ida[1] + vta[0] - ida[0] - vta[1];
  if (!x) x = poisson(c / 3, r) - poisson(d / 3, r); return x >= 0; }
function simula(fijos, sims = SIMS) {
  const r = azar(2026), gl0 = new Int16Array(N * N), gv0 = new Int16Array(N * N); F.jugados.forEach(([i, j, a, b]) => { gl0[i * N + j] = a; gv0[i * N + j] = b; });
  const o = {sube: 0, directo: 0, playoff: 0, baja: 0, puntos: 0, puesto: new Array(N).fill(0), sims};
  for (let s = 0; s < sims; s++) { const g = s % GRUPOS, gl = gl0.slice(), gv = gv0.slice();
    for (const [i, j] of F.pendientes) { const [l, m] = tasas(g, i, j), [x, y] = marcador(l, m, r, fijos.get(i * N + j)); gl[i * N + j] = x; gv[i * N + j] = y; }
    const [orden, pts] = ordena(gl, gv), p = orden.indexOf(UD); o.puesto[p]++; o.puntos += pts[UD]; if (p >= N - 4) o.baja++;
    const c = [...orden.filter(i => !F.filiales[i])], q = c.indexOf(UD);
    if (q < 2) { o.directo++; o.sube++; } else if (q < 6) { o.playoff++; const t = c.slice(2, 6), A = pasa(g, t[0], t[3], r) ? 0 : 3, B = pasa(g, t[1], t[2], r) ? 1 : 2, m = Math.min(A, B), n = Math.max(A, B); if (t[pasa(g, t[m], t[n], r) ? m : n] === UD) o.sube++; } }
  return o;
}
window.ESCENARIOS = {simula, UD, TFE, N};
const caja = document.getElementById('es-rivales'); if (!caja) return;
const {$, nf, pct, camiseta} = window.G, nombre = Object.fromEntries(DATOS.proyeccion.map(p => [p.equipo_id, p.nombre]));
const mios = F.pendientes.filter(([i, j]) => i === UD || j === UD).map(([i, j]) => ({i, j, casa: i === UD, rival: i === UD ? j : i, r: ''})).sort((a, b) => (b.rival === TFE) - (a.rival === TFE) || nombre[F.equipos[a.rival]].localeCompare(nombre[F.equipos[b.rival]], 'es') || b.casa - a.casa);
const TXT = {'': 'Sin decidir', G: 'Gana la UD', E: 'Empate', P: 'Pierde la UD'}; let base;
const pinta = (o, id) => $(id).replaceChildren(...[[pct(o.sube / o.sims), 'sube a Primera'], [pct(o.playoff / o.sims), 'juega el playoff'], [pct(o.baja / o.sims), 'baja'], [nf(o.puntos / o.sims), 'puntos esperados']].map(([n, t]) => { const d = document.createElement('div'), b = document.createElement('b'), s = document.createElement('span'); b.textContent = n; s.textContent = t; d.append(b, s); return d; }));
function calcula() { const f = new Map(); mios.forEach(m => m.r && f.set(m.i * N + m.j, m.r === 'E' ? 'X' : (m.r === 'G') === m.casa ? 'L' : 'V')); const o = f.size ? simula(f) : base; pinta(o, '#es-fichas');
  const d = 100 * (o.sube - base.sube) / o.sims; $('#es-texto').textContent = !f.size ? 'Toca un partido para fijar su resultado.' : `Con ${f.size === 1 ? 'ese resultado' : `esos ${f.size} resultados`}, las opciones de subir ${Math.abs(d) < 1 ? 'casi no cambian' : `${d > 0 ? 'suben' : 'bajan'} ${nf(Math.abs(d))} ${Math.round(Math.abs(d)) === 1 ? 'punto' : 'puntos'}`}.`; }
let espera; const pronto = () => { clearTimeout(espera); $('#es-texto').textContent = 'Calculando…'; espera = setTimeout(calcula, 30); };
mios.forEach(m => { const b = document.createElement('button'), t = document.createElement('span'), s = document.createElement('small'); b.type = 'button'; t.append(nombre[F.equipos[m.rival]]); t.append(s); b.append(camiseta(F.equipos[m.rival], ''), t); m.pon = r => { m.r = r; b.dataset.r = r; s.textContent = `${m.casa ? 'En casa' : 'Fuera'} · ${TXT[r]}`; }; m.pon(''); b.onclick = () => { m.pon({'': 'G', G: 'E', E: 'P', P: ''}[m.r]); pronto(); }; caja.append(b); });
const todo = f => () => { mios.forEach(m => m.pon(f(m))); pronto(); };
$('#es-derbis').onclick = todo(m => m.rival === TFE ? 'G' : ''); $('#es-pierde').onclick = todo(m => m.rival === TFE ? 'P' : ''); $('#es-casa').onclick = todo(m => m.casa ? 'G' : ''); $('#es-nada').onclick = todo(() => '');
base = simula(new Map()); calcula();
})();
