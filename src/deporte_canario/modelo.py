"""Modelo de goles y simulación de la clasificación.

Goles del local ~ Poisson(exp(m_div + casa + A_i - D_j)); goles del visitante, igual sin «casa».
A_i y D_j son el ataque y la defensa de cada equipo, con penalización hacia la media de su
división actual: un recién llegado sin historial parte de esa media. Los partidos de la
temporada en curso pesan 1; los de t temporadas atrás pesan `peso**t`. No usa fechas, solo qué
partidos se conocen, así que sirve igual para el pasado y para la temporada en curso.
"""
from dataclasses import dataclass

import numpy as np
from scipy.stats import poisson

from .clasificacion import ordenar

MAX_GOLES = 10


@dataclass(frozen=True)
class Parametros:
    peso: float = 0.5
    penalizacion: float = 10.0
    temporadas: int = 3


@dataclass
class Ajuste:
    equipos: dict[str, int]
    beta: np.ndarray
    cov: np.ndarray
    rho: float
    en_primera: np.ndarray

    def tasas(self, local, visitante, primera: bool, beta=None):
        """Medias de goles (local, visitante). beta puede traer varias muestras en filas."""
        b = np.atleast_2d(self.beta if beta is None else beta)
        n = len(self.equipos)
        i, j = np.asarray(local), np.asarray(visitante)
        ata = b[:, 5:5 + n] + b[:, [3]] * self.en_primera
        dfn = b[:, 5 + n:] + b[:, [4]] * self.en_primera
        base = b[:, [0 if primera else 1]]
        return (np.exp(base + b[:, [2]] + ata[:, i] - dfn[:, j]), np.exp(base + ata[:, j] - dfn[:, i]))


def _tau(lam, mu, rho):
    """Corrección de Dixon y Coles para 0-0, 1-0, 0-1 y 1-1."""
    t = np.ones(lam.shape + (2, 2))
    t[..., 0, 0] = 1 - lam * mu * rho
    t[..., 0, 1] = 1 + lam * rho
    t[..., 1, 0] = 1 + mu * rho
    t[..., 1, 1] = 1 - rho
    return np.maximum(t, 1e-6)


def matriz_marcadores(lam, mu, rho):
    """Probabilidad de cada marcador: [..., goles local, goles visitante]."""
    k = np.arange(MAX_GOLES + 1)
    m = poisson.pmf(k, lam[..., None])[..., :, None] * poisson.pmf(k, mu[..., None])[..., None, :]
    m[..., :2, :2] *= _tau(lam, mu, rho)
    return m / m.sum((-2, -1), keepdims=True)


def ajustar(partidos, temporada: int, division: dict[str, str], p: Parametros) -> Ajuste:
    """partidos: local_id, visitante_id, pl, pv, temporada, competicion_id; solo los conocidos."""
    d = partidos[(partidos.temporada <= temporada) & (partidos.temporada > temporada - 1 - p.temporadas)
                 & ~partidos.adjudicado]
    nombres = sorted(set(d.local_id) | set(d.visitante_id) | set(division))
    pos = {e: i for i, e in enumerate(nombres)}
    n, m = len(nombres), len(d)
    ultima = {}
    for f in d.sort_values("temporada")[["local_id", "competicion_id"]].itertuples(index=False):
        ultima[f.local_id] = f.competicion_id
    ultima.update(division)
    en_primera = np.array([ultima.get(e) == "primera" for e in nombres], float)

    i, j = d.local_id.map(pos).to_numpy(), d.visitante_id.map(pos).to_numpy()
    y = np.concatenate([d.pl.to_numpy(float), d.pv.to_numpy(float)])
    w = np.tile(p.peso ** (temporada - d.temporada.to_numpy(float)), 2)
    primera = (d.competicion_id == "primera").to_numpy(float)
    X = np.zeros((2 * m, 5 + 2 * n))
    ataca, defiende = np.concatenate([i, j]), np.concatenate([j, i])
    X[:, 0], X[:, 1] = np.tile(primera, 2), 1 - np.tile(primera, 2)
    X[:m, 2] = 1
    X[:, 3], X[:, 4] = en_primera[ataca], -en_primera[defiende]
    filas = np.arange(2 * m)
    X[filas, 5 + ataca] = 1
    X[filas, 5 + n + defiende] = -1
    pen = np.r_[1e-4, 1e-4, 1e-4, 1.0, 1.0, np.full(2 * n, p.penalizacion)]

    beta = np.zeros(5 + 2 * n)
    for _ in range(50):
        lam = np.exp(X @ beta)
        grad = X.T @ (w * (y - lam)) - pen * beta
        hess = (X * (w * lam)[:, None]).T @ X + np.diag(pen)
        paso = np.linalg.solve(hess, grad)
        beta += np.clip(paso, -1, 1)
        if np.abs(paso).max() < 1e-8:
            break
    else:
        raise RuntimeError("el ajuste no converge")
    lam = np.exp(X @ beta)
    cov = np.linalg.inv((X * (w * lam)[:, None]).T @ X + np.diag(pen))

    # rho por máxima verosimilitud en rejilla, con las medias ya fijadas.
    gl, gv = y[:m].astype(int), y[m:].astype(int)
    bajos = (gl < 2) & (gv < 2)
    rejilla = np.linspace(-0.2, 0.1, 61)
    ll = [np.sum(w[:m][bajos] * np.log(_tau(lam[:m], lam[m:], r)[bajos, gl[bajos], gv[bajos]])) for r in rejilla]
    return Ajuste(pos, beta, cov, float(rejilla[int(np.argmax(ll))]), en_primera)


def probabilidades(a: Ajuste, local, visitante, primera: bool) -> np.ndarray:
    """Victoria local, empate, victoria visitante."""
    i, j = [a.equipos[e] for e in local], [a.equipos[e] for e in visitante]
    lam, mu = a.tasas(i, j, primera)
    m = matriz_marcadores(lam[0], mu[0], a.rho)
    return np.stack([np.tril(m, -1).sum((1, 2)), np.trace(m, axis1=1, axis2=2), np.triu(m, 1).sum((1, 2))], 1)


def muestrear(a: Ajuste, muestras: int, semilla: int) -> np.ndarray:
    """Fuerzas posibles según su incertidumbre. La liga y el playoff usan las mismas."""
    return np.random.default_rng([semilla, 1]).multivariate_normal(a.beta, a.cov, size=muestras, method="cholesky")


def simular(a: Ajuste | None, liga, primera: bool, n_sim: int, semilla: int, muestras: int = 200,
            tasas_fijas: tuple[float, float] | None = None, ajuste_puntos=None):
    """Simula lo que falta de una liga. liga: local_id, visitante_id, pl, pv (NaN = por jugar).

    La incertidumbre de los parámetros entra con `muestras` extracciones de su distribución
    aproximada. Devuelve (equipos, puntos[sim, equipo], puesto[sim, equipo]).
    """
    rng = np.random.default_rng(semilla)
    eq = sorted(set(liga.local_id))
    pos = {e: k for k, e in enumerate(eq)}
    n = len(eq)
    i, j = liga.local_id.map(pos).to_numpy(), liga.visitante_id.map(pos).to_numpy()
    jugado = liga.pl.notna().to_numpy()
    gl = np.full((n_sim, n, n), -1, dtype=np.int16)
    gv = gl.copy()
    gl[:, i[jugado], j[jugado]] = liga.pl[jugado].to_numpy(int)
    gv[:, i[jugado], j[jugado]] = liga.pv[jugado].to_numpy(int)
    pi, pj = i[~jugado], j[~jugado]
    if len(pi):
        if tasas_fijas:
            lam = np.full((1, len(pi)), tasas_fijas[0])
            mu = np.full((1, len(pi)), tasas_fijas[1])
            rho = 0.0
        else:
            mapa = np.array([a.equipos[e] for e in eq])
            betas = muestrear(a, muestras, semilla)
            lam, mu = a.tasas(mapa[pi], mapa[pj], primera, betas)
            rho = a.rho
        for k, bloque in enumerate(np.array_split(np.arange(n_sim), len(lam))):
            if k % 100 == 0:                       # por tandas, para no llenar la memoria
                acum = matriz_marcadores(lam[k:k + 100], mu[k:k + 100], rho).reshape(-1, len(pi), (MAX_GOLES + 1) ** 2).cumsum(-1)
            u = rng.random((len(bloque), len(pi)))
            for f in range(len(pi)):
                c = np.minimum(np.searchsorted(acum[k % 100, f], u[:, f]), (MAX_GOLES + 1) ** 2 - 1)
                gl[bloque, pi[f], pj[f]], gv[bloque, pi[f], pj[f]] = np.divmod(c, MAX_GOLES + 1)
    puntos, puesto = ordenar(gl, gv, ajuste_puntos)
    return eq, puntos, puesto


FILIALES = {"real-sociedad-b", "barcelona-b", "athletic-club-b", "villarreal-cf-b", "sevilla-atletico",
            "real-madrid-castilla", "atletico-de-madrid-b", "malaga-cf-b", "mallorca-b", "celta-fortuna"}


def _p_pasa_el_mejor(a: Ajuste, eq: list[str], betas: np.ndarray) -> np.ndarray:
    """[muestra, i, j]: probabilidad de que i, mejor clasificado, elimine a j a doble partido.

    La vuelta es en casa de i. Si hay empate se juega prórroga (un tercio de partido, en casa
    de i); si sigue el empate pasa i. Es la regla vigente en 2026-27.
    """
    n, k = len(eq), np.array([a.equipos[e] for e in eq])
    i, j = np.repeat(np.arange(n), n), np.tile(np.arange(n), n)

    def dif(lam, mu, rho):
        m = matriz_marcadores(lam, mu, rho)
        g = np.arange(MAX_GOLES + 1)
        d = np.zeros(m.shape[:-2] + (2 * MAX_GOLES + 1,))
        for x in g:
            for y in g:
                d[..., x - y + MAX_GOLES] += m[..., x, y]
        return d                                   # diferencia a favor del local

    vi, vj = a.tasas(k[i], k[j], False, betas)      # vuelta, i en casa
    ij, ii = a.tasas(k[j], k[i], False, betas)      # ida, j en casa
    vuelta, ida = dif(vi, vj, a.rho), dif(ij, ii, a.rho)[..., ::-1]   # ambas a favor de i
    # P(ida + vuelta > 0) y P(= 0)
    cola = np.cumsum(vuelta[..., ::-1], -1)[..., ::-1]
    gana = np.zeros(vuelta.shape[:-1])
    empata = np.einsum("...k,...k->...", ida, vuelta[..., ::-1])
    for x in range(2 * MAX_GOLES + 1):
        necesita = 2 * MAX_GOLES - x + 1            # índice mínimo de la vuelta para ganar
        if necesita <= 2 * MAX_GOLES:
            gana += ida[..., x] * cola[..., necesita]
    prorroga = dif(vi / 3, vj / 3, 0.0)
    return (gana + empata * prorroga[..., MAX_GOLES:].sum(-1)).reshape(-1, n, n)


def ascensos(a: Ajuste, eq: list[str], puesto: np.ndarray, semilla: int, muestras: int = 200):
    """Ascenso directo, plaza de playoff y ascenso total por simulación. Los filiales no suben.

    semilla y muestras deben ser las de simular(): cada simulación juega el playoff con las
    mismas fuerzas con las que jugó la liga.
    """
    rng = np.random.default_rng(semilla + 1)
    betas = muestrear(a, muestras, semilla)
    pasa = np.concatenate([_p_pasa_el_mejor(a, eq, b) for b in np.array_split(betas, max(1, muestras // 50))])
    s, n = puesto.shape
    muestra = np.concatenate([np.full(len(b), k) for k, b in enumerate(np.array_split(np.arange(s), muestras))])
    clave = puesto + 1000 * np.array([e in FILIALES for e in eq])
    orden = np.argsort(clave, axis=1)
    directo, playoff, sube = (np.zeros((s, n), bool) for _ in range(3))
    f = np.arange(s)
    directo[f[:, None], orden[:, :2]] = True
    playoff[f[:, None], orden[:, 2:6]] = True
    t = orden[:, 2:6]

    def cruce(x, y):                                # x, y: posición 0-3 dentro del playoff
        mejor, peor = np.minimum(x, y), np.maximum(x, y)
        p = pasa[muestra, t[f, mejor], t[f, peor]]
        return np.where(rng.random(s) < p, mejor, peor)

    final = cruce(cruce(np.zeros(s, int), np.full(s, 3)), cruce(np.ones(s, int), np.full(s, 2)))
    sube[f, t[f, final]] = True
    return directo, playoff, sube | directo
