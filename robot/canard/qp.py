"""Programmation quadratique : minimiser 1/2 xᵀPx + qᵀx avec l ≤ Ax ≤ u, P semi-définie positive.

Méthode de points intérieurs (prédicteur-correcteur de Mehrotra), matrices pleines. Elle converge en une
dizaine d'itérations, sans réglage. Suffisant pour les quelque 100 inconnues d'une trajectoire ; au-delà,
préférer un solveur creux comme OSQP.
"""
from __future__ import annotations

import numpy as np

MAX_ITERATIONS = 50


class NoSolution(Exception):
    """Contraintes incompatibles, ou calcul trop long."""


def _step(v: np.ndarray, dv: np.ndarray) -> float:
    """Plus grand pas qui garde v positif."""
    falling = dv < 0
    return min(1.0, float((-v[falling] / dv[falling]).min())) if falling.any() else 1.0


@np.errstate(over="ignore", divide="ignore", invalid="ignore")  # un problème sans solution diverge : détecté plus bas
def solve(P: np.ndarray, q: np.ndarray, A: np.ndarray, l: np.ndarray, u: np.ndarray, tol: float = 1e-7) -> np.ndarray:
    if (l > u).any():
        raise NoSolution("bornes inversées")
    equal = u - l < 1e-9
    lower, upper = ~equal & np.isfinite(l), ~equal & np.isfinite(u)
    E, f = A[equal], u[equal]
    G, h = np.vstack([A[upper], -A[lower]]), np.concatenate([u[upper], -l[lower]])
    n, m, k = len(q), len(h), len(f)
    x, y, z, s = np.zeros(n), np.zeros(k), np.ones(m), np.ones(m)
    scale_d, scale_p = 1 + np.abs(q).max(), 1 + max(np.abs(h).max(initial=0), np.abs(f).max(initial=0))
    kkt = np.zeros((n + k, n + k))
    kkt[n:, :n], kkt[:n, n:] = E, E.T
    for _ in range(MAX_ITERATIONS):
        dual = P @ x + q + G.T @ z + E.T @ y
        primal, fixed = G @ x + s - h, E @ x - f
        mu = float(s @ z) / max(1, m)
        if (np.abs(dual).max() < tol * scale_d and mu < tol * scale_d
                and max(np.abs(primal).max(initial=0), np.abs(fixed).max(initial=0)) < tol * scale_p):
            return x
        kkt[:n, :n] = P + (G.T * (z / s)) @ G

        def direction(target: np.ndarray):
            """Pas de Newton vers s·z = s·z - target."""
            right = np.concatenate([-dual - G.T @ ((z * primal - target) / s), -fixed])
            d = np.linalg.solve(kkt, right)
            dx = d[:n]
            return dx, d[n:], (z * (G @ dx + primal) - target) / s, -primal - G @ dx

        try:
            _, _, dz, ds = direction(s * z)
            after = float((s + _step(s, ds) * ds) @ (z + _step(z, dz) * dz)) / max(1, m)
            sigma = (after / mu) ** 3 if mu > 0 else 0.0
            dx, dy, dz, ds = direction(s * z + ds * dz - sigma * mu)
        except np.linalg.LinAlgError as e:
            raise NoSolution(str(e)) from None
        a = min(1.0, 0.99 * min(_step(s, ds), _step(z, dz))) if m else 1.0
        x, y, z, s = x + a * dx, y + a * dy, z + a * dz, s + a * ds
        if not np.isfinite(x).all():
            break
    raise NoSolution("contraintes incompatibles ou calcul trop long")
