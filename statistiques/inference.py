# ============================================================
# AI Hub — Inferential Statistics Module (Chapter 2)
# ============================================================
# Pure calculation functions: no Django here, so they are easy to test.
# scipy is only used for the distributions (it replaces the printed tables).

import math

import numpy as np
from scipy import stats as sp_stats

from . import calculs

TWO_SIDED, RIGHT, LEFT = 'two-sided', 'right', 'left'


# ── z-score ─────────────────────────────────────────────────

def z_score(x, mu, sigma):
    """z = (x − μ) / σ"""
    if sigma <= 0:
        raise ValueError("L'écart type σ doit être supérieur à 0.")
    return (x - mu) / sigma


def interpret_z(z):
    a = abs(z)
    if a > 3:
        return 'Valeur exceptionnelle : environ 0.3 % des cas sont aussi loin de la moyenne.'
    if a > 2:
        return 'Valeur rare : moins de 5 % des cas sont aussi loin de la moyenne.'
    if a >= 1:
        return 'Un peu éloignée de la moyenne, mais encore courante.'
    return 'Valeur ordinaire, proche de la moyenne.'


# ── Sample summary ──────────────────────────────────────────

def ecart_type_echantillon(data):
    """Sample standard deviation: n − 1 in the denominator (≠ chapter 1, which uses n)."""
    n = len(data)
    if n < 2:
        raise ValueError('Il faut au moins 2 valeurs.')
    m = calculs.moyenne(data)
    return (sum((x - m) ** 2 for x in data) / (n - 1)) ** 0.5


def erreur_standard(s, n):
    return s / math.sqrt(n)


def choose_test(n, sigma_known):
    """z if σ is known or the sample is large (n ≥ 30), otherwise Student's t."""
    return 'z' if sigma_known or n >= 30 else 't'


# ── Distributions, critical values, p-values ────────────────

def distribution(kind, df=None):
    if kind == 'z':
        return sp_stats.norm()
    if df is None or df < 1:
        raise ValueError("Les degrés de liberté doivent être d'au moins 1.")
    return sp_stats.t(df) if kind == 't' else sp_stats.chi2(df)


def critical_value(kind, alpha, tail=TWO_SIDED, df=None):
    """Positive critical value (the sign is handled by the tail)."""
    q = alpha / 2 if tail == TWO_SIDED and kind != 'chi2' else alpha
    return float(distribution(kind, df).isf(q))


def p_value(kind, stat, tail=TWO_SIDED, df=None):
    d = distribution(kind, df)
    if kind == 'chi2' or tail == RIGHT:
        return float(d.sf(stat))
    if tail == LEFT:
        return float(d.cdf(stat))
    return min(1.0, 2 * float(d.sf(abs(stat))))


def evidence(p):
    if p <= 0.01:
        return 'Preuve forte contre H₀'
    if p <= 0.05:
        return 'Preuve modérée contre H₀'
    if p <= 0.10:
        return 'Preuve faible contre H₀'
    return 'Aucune preuve contre H₀'


# ── Test of a mean (z or t) and confidence interval ─────────

def mean_test(xbar, mu0, s, n, alpha, tail=TWO_SIDED, kind='z'):
    if s <= 0:
        raise ValueError("L'écart type doit être supérieur à 0.")
    if n < 2:
        raise ValueError("La taille de l'échantillon n doit être d'au moins 2.")
    df = n - 1 if kind == 't' else None
    se = erreur_standard(s, n)
    stat = (xbar - mu0) / se
    p = p_value(kind, stat, tail, df)
    return {
        'kind': kind, 'df': df, 'se': se, 'stat': stat, 'p': p,
        'critical': critical_value(kind, alpha, tail, df),
        'reject': p <= alpha,
    }


def confidence_interval(xbar, s, n, alpha, kind='z'):
    if s <= 0:
        raise ValueError("L'écart type doit être supérieur à 0.")
    if n < 2:
        raise ValueError("La taille de l'échantillon n doit être d'au moins 2.")
    crit = critical_value(kind, alpha, TWO_SIDED, n - 1 if kind == 't' else None)
    se = erreur_standard(s, n)
    margin = crit * se
    return {'critical': crit, 'se': se, 'margin': margin,
            'low': xbar - margin, 'high': xbar + margin}


def simulate_intervals(mu, sigma, n, alpha, count, seed=None):
    """Draw `count` samples from N(μ, σ) and build one interval (S, z) per sample."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(count):
        sample = rng.normal(mu, sigma, n)
        ci = confidence_interval(float(sample.mean()), float(sample.std(ddof=1)), n, alpha,
                                 choose_test(n, False))
        out.append({'mean': float(sample.mean()), 'low': ci['low'], 'high': ci['high'],
                    'hit': ci['low'] <= mu <= ci['high']})
    return out


# ── Chi-squared ─────────────────────────────────────────────

def _chi2_sum(observed, expected):
    return sum((o - e) ** 2 / e for o, e in zip(observed, expected))


def chi2_independence(table, alpha):
    """table: list of rows of observed counts."""
    rows = [sum(r) for r in table]
    cols = [sum(c) for c in zip(*table)]
    total = sum(rows)
    if len(rows) < 2 or len(cols) < 2:
        raise ValueError('Le tableau doit avoir au moins 2 lignes et 2 colonnes.')
    if min(rows) == 0 or min(cols) == 0:
        raise ValueError('Une ligne ou une colonne du tableau a un total de 0.')
    expected = [[r * c / total for c in cols] for r in rows]
    stat = sum(_chi2_sum(o, e) for o, e in zip(table, expected))
    return _chi2_result(stat, (len(rows) - 1) * (len(cols) - 1), alpha,
                        [e for r in expected for e in r],
                        expected=expected, rows=rows, cols=cols, total=total)


def chi2_goodness(observed, weights, alpha):
    """weights: theoretical counts, percentages or ratios, rescaled to the observed total."""
    if len(observed) < 2:
        raise ValueError('Il faut au moins 2 catégories.')
    if len(weights) != len(observed):
        raise ValueError(f'{len(observed)} effectifs observés mais {len(weights)} valeurs théoriques.')
    if min(weights) <= 0 or sum(observed) == 0:
        raise ValueError('Les valeurs théoriques et le total observé doivent être supérieurs à 0.')
    total = sum(observed)
    expected = [w * total / sum(weights) for w in weights]
    return _chi2_result(_chi2_sum(observed, expected), len(observed) - 1, alpha,
                        expected, expected=expected, total=total)


def _chi2_result(stat, df, alpha, flat, **extra):
    p = p_value('chi2', stat, df=df)
    return {'stat': stat, 'df': df, 'p': p, 'reject': p <= alpha,
            'critical': critical_value('chi2', alpha, df=df),
            'valid': min(flat) >= 5, 'min_expected': min(flat), **extra}
