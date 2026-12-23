# ============================================================
# AI Hub — Statistical Calculations Module
# ============================================================
# Original functions preserved, new functions added below.

import math


# ── Existing functions (preserved) ──────────────────────────

def moyenne(data):
    return sum(data) / len(data)


def mediane(data):
    data = sorted(data)
    n = len(data)
    milieu = n // 2
    if n % 2 == 0:
        return (data[milieu - 1] + data[milieu]) / 2
    return data[milieu]


def mode(data):
    frequences = {}
    for x in data:
        frequences[x] = frequences.get(x, 0) + 1
    max_freq = max(frequences.values())
    if max_freq == 1:
        return []  # aucun mode
    return [valeur for valeur, f in frequences.items() if f == max_freq]


def variance(data):
    m = moyenne(data)
    return sum((x - m) ** 2 for x in data) / len(data)


def ecart_type(data):
    return variance(data) ** 0.5


def etendue(data):
    return max(data) - min(data)


def factorielle(n):
    resultat = 1
    for i in range(2, n + 1):
        resultat *= i
    return resultat


def arrangements(n, k):
    # A(n,k) = n! / (n-k)! : l'ordre compte
    return factorielle(n) // factorielle(n - k)


def combinaisons(n, k):
    # C(n,k) = n! / (k! (n-k)!) : l'ordre ne compte pas
    return factorielle(n) // (factorielle(k) * factorielle(n - k))


def arrangements_repetition(n, k):
    # n^k : l'ordre compte, répétition autorisée
    return n ** k


# ── New functions ───────────────────────────────────────────

def minimum(data):
    return min(data)


def maximum(data):
    return max(data)


def somme(data):
    return sum(data)


def nombre_valeurs(data):
    return len(data)


def quartiles(data):
    """Return Q1, Q2 (median), Q3."""
    s = sorted(data)
    n = len(s)
    q2 = mediane(s)

    if n % 2 == 0:
        lower = s[:n // 2]
        upper = s[n // 2:]
    else:
        lower = s[:n // 2]
        upper = s[n // 2 + 1:]

    q1 = mediane(lower) if lower else q2
    q3 = mediane(upper) if upper else q2
    return {'Q1': q1, 'Q2': q2, 'Q3': q3}


def percentile(data, p):
    """Return the p-th percentile (0–100)."""
    s = sorted(data)
    n = len(s)
    k = (p / 100) * (n - 1)
    f = int(k)
    c = k - f
    if f + 1 < n:
        return s[f] + c * (s[f + 1] - s[f])
    return s[f]


def valeurs_manquantes(data):
    """Count None / NaN values."""
    count = 0
    for x in data:
        if x is None:
            count += 1
        elif isinstance(x, float) and math.isnan(x):
            count += 1
    return count


def coefficient_variation(data):
    """CV = (écart-type / moyenne) × 100."""
    m = moyenne(data)
    if m == 0:
        return None
    return (ecart_type(data) / abs(m)) * 100


def combinaisons_repetition(n, k):
    """C'(n,k) = C(n+k-1, k)."""
    return combinaisons(n + k - 1, k)


def permutations_repetition(values):
    """n! / (n1! × n2! × …) where ni are the frequencies of each distinct value."""
    n = len(values)
    freq = {}
    for v in values:
        freq[v] = freq.get(v, 0) + 1
    denom = 1
    for f in freq.values():
        denom *= factorielle(f)
    return factorielle(n) // denom


def all_descriptive(data):
    """Compute all descriptive stats at once and return a dict."""
    clean = [x for x in data if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not clean:
        return {}
    q = quartiles(clean)
    return {
        'count': nombre_valeurs(clean),
        'sum': round(somme(clean), 6),
        'mean': round(moyenne(clean), 6),
        'median': round(mediane(clean), 6),
        'mode': mode(clean),
        'variance': round(variance(clean), 6),
        'std_dev': round(ecart_type(clean), 6),
        'range': round(etendue(clean), 6),
        'min': round(minimum(clean), 6),
        'max': round(maximum(clean), 6),
        'q1': round(q['Q1'], 6),
        'q2': round(q['Q2'], 6),
        'q3': round(q['Q3'], 6),
        'p10': round(percentile(clean, 10), 6),
        'p25': round(percentile(clean, 25), 6),
        'p75': round(percentile(clean, 75), 6),
        'p90': round(percentile(clean, 90), 6),
        'cv': round(coefficient_variation(clean), 4) if coefficient_variation(clean) is not None else None,
        'missing': valeurs_manquantes(data),
    }



# ── New functions ───────────────────────────────────────────

def minimum(data):
    return min(data)


def maximum(data):
    return max(data)


def somme(data):
    return sum(data)


def nombre_valeurs(data):
    return len(data)


def quartiles(data):
    """Return Q1, Q2 (median), Q3."""
    s = sorted(data)
    n = len(s)
    q2 = mediane(s)

    if n % 2 == 0:
        lower = s[:n // 2]
        upper = s[n // 2:]
    else:
        lower = s[:n // 2]
        upper = s[n // 2 + 1:]

    q1 = mediane(lower) if lower else q2
    q3 = mediane(upper) if upper else q2
    return {'Q1': q1, 'Q2': q2, 'Q3': q3}


def percentile(data, p):
    """Return the p-th percentile (0–100)."""
    s = sorted(data)
    n = len(s)
    k = (p / 100) * (n - 1)
    f = int(k)
    c = k - f
    if f + 1 < n:
        return s[f] + c * (s[f + 1] - s[f])
    return s[f]


def valeurs_manquantes(data):
    """Count None / NaN values."""
    count = 0
    for x in data:
        if x is None:
            count += 1
        elif isinstance(x, float) and math.isnan(x):
            count += 1
    return count


def coefficient_variation(data):
    """CV = (écart-type / moyenne) × 100."""
    m = moyenne(data)
    if m == 0:
        return None
    return (ecart_type(data) / abs(m)) * 100


def combinaisons_repetition(n, k):
    """C'(n,k) = C(n+k-1, k)."""
    return combinaisons(n + k - 1, k)


def permutations_repetition(values):
    """n! / (n1! × n2! × …) where ni are the frequencies of each distinct value."""
    n = len(values)
    freq = {}
    for v in values:
        freq[v] = freq.get(v, 0) + 1
    denom = 1
    for f in freq.values():
        denom *= factorielle(f)
    return factorielle(n) // denom


def all_descriptive(data):
    """Compute all descriptive stats at once and return a dict."""
    clean = [x for x in data if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not clean:
        return {}
    q = quartiles(clean)
    return {
        'count': nombre_valeurs(clean),
        'sum': round(somme(clean), 6),
        'mean': round(moyenne(clean), 6),
        'median': round(mediane(clean), 6),
        'mode': mode(clean),
        'variance': round(variance(clean), 6),
        'std_dev': round(ecart_type(clean), 6),
        'range': round(etendue(clean), 6),
        'min': round(minimum(clean), 6),
        'max': round(maximum(clean), 6),
        'q1': round(q['Q1'], 6),
        'q2': round(q['Q2'], 6),
        'q3': round(q['Q3'], 6),
        'p10': round(percentile(clean, 10), 6),
        'p25': round(percentile(clean, 25), 6),
        'p75': round(percentile(clean, 75), 6),
        'p90': round(percentile(clean, 90), 6),
        'cv': round(coefficient_variation(clean), 4) if coefficient_variation(clean) is not None else None,
        'missing': valeurs_manquantes(data),
    }