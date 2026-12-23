# ============================================================
# AI Hub — Linear Algebra Module (Chapter 3)
# ============================================================
# Matrices are lists of rows of Fraction, so every step is exact
# (1/3 stays 1/3). numpy is only used to locate eigenvalues.

import math
import re
from fractions import Fraction

import numpy as np

MAX_SIZE = 6
_NUMBER = re.compile(r'[-+]?(\d{1,12}(\.\d{1,8})?|\.\d{1,8})(/\d{1,9})?')


# ── Parsing and display ─────────────────────────────────────

def parse_number(token):
    token = token.replace('−', '-')
    if not _NUMBER.fullmatch(token):
        raise ValueError(f"« {token[:20]} » n'est pas un nombre valide (exemples : 3, -2, 0.5, 1/3).")
    num, _, den = token.partition('/')
    if den and int(den) == 0:
        raise ValueError(f'« {token} » est une division par zéro.')
    return Fraction(num) / (int(den) if den else 1)


def parse_vector(text, name='le vecteur'):
    v = [parse_number(t) for t in re.split(r'[\s,;]+', text.strip()) if t]
    if not v:
        raise ValueError(f'Entrez {name}.')
    if len(v) > MAX_SIZE:
        raise ValueError(f'{name[0].upper()}{name[1:]} est limité à {MAX_SIZE} composantes.')
    return v


def parse_matrix(text, name='la matrice', max_cols=MAX_SIZE):
    """One row per line (or rows separated by ;), values separated by spaces or commas."""
    lines = [ln for ln in re.split(r'[\n;]+', text.replace('|', ' ').strip()) if ln.strip()]
    if not lines:
        raise ValueError(f'Entrez {name}.')
    m = [[parse_number(t) for t in re.split(r'[\s,]+', ln.strip()) if t] for ln in lines]
    if len({len(r) for r in m}) != 1:
        raise ValueError(f'Toutes les lignes de {name} doivent avoir le même nombre de valeurs.')
    if len(m) > MAX_SIZE or len(m[0]) > max_cols:
        raise ValueError(f'{name[0].upper()}{name[1:]} est limitée à {MAX_SIZE} × {max_cols}.')
    return m


def fmt(x):
    """Readable number: fraction when simple, otherwise 4 decimals."""
    if isinstance(x, Fraction) and x.denominator <= 1000:
        return str(x).replace('-', '−')
    x = float(x)
    if x and abs(x) < 1e-4:
        return f'{x:.3g}'.replace('-', '−')
    return f'{x:.4f}'.rstrip('0').rstrip('.').replace('-', '−')


def fmt_matrix(m):
    return [[fmt(x) for x in row] for row in m]


def fmt_vector(v):
    return '(' + ', '.join(fmt(x) for x in v) + ')'


def par(x):
    """Parentheses around negative numbers, for products."""
    return f'({fmt(x)})' if x < 0 else fmt(x)


# ── Basic operations ────────────────────────────────────────

def identity(n):
    return [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]


def dot(u, v):
    if len(u) != len(v):
        raise ValueError(f'Les vecteurs doivent avoir la même taille ({len(u)} et {len(v)}).')
    return sum(a * b for a, b in zip(u, v))


def mat_vec(m, v):
    if len(m[0]) != len(v):
        raise ValueError(f'La matrice a {len(m[0])} colonnes, donc le vecteur doit avoir '
                        f'{len(m[0])} composantes (il en a {len(v)}).')
    return [dot(row, v) for row in m]


def mat_mul(m, n):
    if len(m[0]) != len(n):
        raise ValueError(f'M × N est impossible : M a {len(m[0])} colonne(s) et N a {len(n)} ligne(s).')
    return [[dot(row, col) for col in zip(*n)] for row in m]


def require_square(m):
    if len(m) != len(m[0]) or len(m) < 2:
        raise ValueError(f'La matrice doit être carrée, 2×2 ou plus (elle est {len(m)}×{len(m[0])}).')


# ── Gauss elimination ───────────────────────────────────────

def gauss_jordan(m, ncols):
    """Reduce the first `ncols` columns. Returns (reduced matrix, pivot columns, steps)."""
    a = [row[:] for row in m]
    steps, pivots, r = [], [], 0

    def log(text):
        steps.append({'text': text, 'matrix': [row[:] for row in a]})

    for c in range(ncols):
        if r == len(a):
            break
        candidates = [i for i in range(r, len(a)) if a[i][c] != 0]
        if not candidates:
            continue
        # As in the course: prefer a row that already starts with 1.
        best = next((i for i in candidates if a[i][c] == 1), candidates[0])
        if best != r:
            a[r], a[best] = a[best], a[r]
            log(f'L{r + 1} ↔ L{best + 1}')
        if a[r][c] != 1:
            k = a[r][c]
            a[r] = [x / k for x in a[r]]
            log(f'L{r + 1} ← L{r + 1} / {par(k)}')
        for i in range(len(a)):
            k = a[i][c]
            if i != r and k != 0:
                a[i] = [x - k * y for x, y in zip(a[i], a[r])]
                coef = '' if abs(k) == 1 else f'{fmt(abs(k))}·'
                log(f'L{i + 1} ← L{i + 1} {"−" if k > 0 else "+"} {coef}L{r + 1}')
        pivots.append(c)
        r += 1
    return a, pivots, steps


def solve_system(aug):
    """aug = [A | b]. status is 'unique', 'none' or 'infinite'."""
    n = len(aug[0]) - 1
    if n < 1:
        raise ValueError('Chaque ligne doit contenir les coefficients puis le second membre.')
    reduced, pivots, steps = gauss_jordan(aug, n)
    names = 'abcdef'[:n]
    out = {'steps': steps, 'names': names, 'rank': len(pivots), 'n': n}
    if any(all(x == 0 for x in row[:n]) and row[n] != 0 for row in reduced):
        return {**out, 'status': 'none'}
    free = [j for j in range(n) if j not in pivots]
    if not free:
        return {**out, 'status': 'unique', 'solution': [reduced[i][n] for i in range(n)]}
    exprs = []
    for i, c in enumerate(pivots):
        text = fmt(reduced[i][n])
        for j in free:
            k = -reduced[i][j]
            if k:
                coef = '' if abs(k) == 1 else f'{fmt(abs(k))}·'
                text += f' {"+" if k > 0 else "−"} {coef}{names[j]}'
        exprs.append(f'{names[c]} = {text}')
    return {**out, 'status': 'infinite', 'free': [names[j] for j in free], 'exprs': exprs}


def determinant(m):
    require_square(m)
    a, det = [row[:] for row in m], Fraction(1)
    for c in range(len(a)):
        p = next((i for i in range(c, len(a)) if a[i][c] != 0), None)
        if p is None:
            return Fraction(0)
        if p != c:
            a[c], a[p] = a[p], a[c]
            det = -det
        det *= a[c][c]
        for i in range(c + 1, len(a)):
            k = a[i][c] / a[c][c]
            a[i] = [x - k * y for x, y in zip(a[i], a[c])]
    return det


def inverse(m):
    """Returns (inverse or None, steps on [M | I])."""
    require_square(m)
    n = len(m)
    aug = [row + unit for row, unit in zip(m, identity(n))]
    reduced, pivots, steps = gauss_jordan(aug, n)
    if len(pivots) < n:
        return None, steps
    return [row[n:] for row in reduced], steps


# ── Eigenvalues and eigenvectors ────────────────────────────

def _minus_lambda(m, lam):
    return [[x - lam if i == j else x for j, x in enumerate(row)] for i, row in enumerate(m)]


def null_space(m):
    """Exact basis of {v : Mv = 0}, first non-zero component scaled to 1."""
    n = len(m[0])
    reduced, pivots, _ = gauss_jordan(m, n)
    basis = []
    for f in (j for j in range(n) if j not in pivots):
        v = [Fraction(0)] * n
        v[f] = Fraction(1)
        for i, c in enumerate(pivots):
            v[c] = -reduced[i][f]
        lead = next(x for x in v if x != 0)
        basis.append([x / lead for x in v])
    return basis


def _exact_eigenvalue(m, z):
    """Closest fraction to z that satisfies det(M − λI) = 0 exactly, or None."""
    if abs(z.imag) > 1e-3:
        return None
    found = set()
    for limit in (1, 12, 100, 1000, 10 ** 6):
        lam = Fraction(float(z.real)).limit_denominator(limit)
        if abs(float(lam) - z.real) < 1e-3 and determinant(_minus_lambda(m, lam)) == 0:
            found.add(lam)
    return min(found, key=lambda q: abs(float(q) - z.real)) if found else None


def eigen(m):
    """List of {'value', 'real', 'multiplicity', 'vectors'}, largest eigenvalue first."""
    require_square(m)
    values, vectors = np.linalg.eig(np.array(m, dtype=float))
    scale = max(1.0, float(np.abs(values).max()))
    out = {}
    for k, z in enumerate(np.asarray(values, dtype=complex)):
        exact = _exact_eigenvalue(m, z)
        if exact is not None:
            if exact in out:
                out[exact]['multiplicity'] += 1
            else:
                out[exact] = {'value': exact, 'real': True, 'multiplicity': 1,
                              'vectors': null_space(_minus_lambda(m, exact))}
        elif abs(z.imag) < 1e-9 * scale:
            v = np.real(vectors[:, k])
            v = np.where(np.abs(v) < 1e-10, 0.0, v)
            v = v / v[np.flatnonzero(v)[0]]
            out[('r', k)] = {'value': float(z.real), 'real': True, 'multiplicity': 1,
                             'vectors': [[float(x) for x in v]]}
        else:
            out[('c', k)] = {'value': complex(z), 'real': False, 'multiplicity': 1, 'vectors': []}
    return sorted(out.values(), key=lambda e: (not e['real'], -complex(e['value']).real,
                                               -complex(e['value']).imag))


def interpret_eigenvalue(lam):
    if lam < 0:
        extra = '' if lam == -1 else (' et étirée' if lam < -1 else ' et comprimée')
        return f'Direction inversée (demi-tour de 180°){extra}.'
    if lam == 0:
        return "Direction écrasée sur l'origine (information perdue, lié à det = 0)."
    if lam == 1:
        return 'Aucun changement dans cette direction.'
    return 'Étiré dans cette direction.' if lam > 1 else "Comprimé vers l'origine."


def norm(v):
    return math.sqrt(sum(float(x) ** 2 for x in v))
