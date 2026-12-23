"""Inferential Statistics page (Chapter 2): one form per tab, one shared result format."""
import math
import re

import numpy as np
import pandas as pd
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from core.models import AnalysisHistory, UploadedFile
from . import calculs, inference as inf

PRIMARY, RED, GREEN = '#4f46e5', '#ef4444', '#10b981'
RED_FILL, PRIMARY_FILL = 'rgba(239, 68, 68, 0.45)', 'rgba(79, 70, 229, 0.25)'
ALPHAS = ['0.10', '0.05', '0.01']
TAIL_SIGN = {inf.TWO_SIDED: '≠', inf.RIGHT: '>', inf.LEFT: '<'}

# The forms open on the examples of the course.
DEFAULTS = {
    'zscore': {'x': '16', 'mu': '12', 'sigma': '2', 'x2': '70', 'mu2': '60', 'sigma2': '10'},
    'mean': {'source': 'summary', 'xbar': '495', 's': '12', 'n': '36', 'raw': '', 'column': '',
             'sigma': '', 'mu0': '500', 'tail': inf.TWO_SIDED, 'alpha': '0.05', 'method': 'auto'},
    'chi2': {'mode': 'independence', 'table': '45 55\n65 35', 'observed': '8 12 9 11 6 14',
             'expected': '', 'alpha': '0.05'},
    'pvalue': {'law': 'z', 'stat': '-2.5', 'df': '9', 'tail': inf.TWO_SIDED},
    'ci': {'source': 'summary', 'xbar': '495', 's': '12', 'n': '36', 'raw': '', 'column': '',
           'sigma': '', 'alpha': '0.05', 'method': 'auto'},
    'simulation': {'mu': '500', 'sigma': '12', 'n': '36', 'count': '20', 'alpha': '0.05'},
}


# ── Input helpers ───────────────────────────────────────────

def _float(form, key, label):
    text = form[key].strip().replace(',', '.').replace('−', '-')
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f'{label} : entrez un nombre.')
    if not math.isfinite(value) or abs(value) > 1e12:
        raise ValueError(f'{label} : la valeur est hors limites.')
    return value


def _int(form, key, label, low, high):
    value = _float(form, key, label)
    if value != int(value) or not low <= value <= high:
        raise ValueError(f'{label} : entrez un nombre entier entre {low} et {high}.')
    return int(value)


def _numbers(text, label):
    try:
        values = [float(t) for t in re.split(r'[\s,;]+', text.strip()) if t]
    except ValueError:
        raise ValueError(f'{label} : entrez des nombres séparés par des espaces ou des virgules.')
    if not all(math.isfinite(v) for v in values):
        raise ValueError(f'{label} : entrez uniquement des nombres finis.')
    return values


def _counts(text, label):
    values = _numbers(text, label)
    if any(v < 0 or v != int(v) for v in values):
        raise ValueError(f'{label} : entrez des nombres entiers ≥ 0 (des effectifs, pas des pourcentages).')
    return [int(v) for v in values]


def _choice(form, key, allowed):
    if form[key] not in allowed:
        raise ValueError(f'Choix inconnu pour « {key} ».')
    return form[key]


def _alpha(form):
    return float(_choice(form, 'alpha', ALPHAS))


def fmt(x):
    if x == 0:
        return '0'
    if abs(x) < 1e-4 or abs(x) >= 1e9:
        return f'{x:.3g}'.replace('-', '−')
    return f'{x:.4f}'.rstrip('0').rstrip('.').replace('-', '−')


def pct(alpha):
    return f'{alpha * 100:g} %'


def _numeric_columns(files):
    """Numeric columns of the given files, for the drop-down list."""
    groups = []
    for f in files:
        cols = [c for c, t in (f.column_info or {}).items() if t.lower().startswith(('int', 'float'))]
        if cols:
            groups.append({'name': f.name, 'options': [(f'{f.pk}|{c}', c) for c in cols]})
    return groups


def _read_column(value, files):
    pk, _, col = value.partition('|')
    uploaded = files.filter(pk=pk).first() if pk.isdigit() else None
    if uploaded is None:
        raise ValueError("Choisissez une colonne d'un fichier importé.")
    try:
        reader = pd.read_csv if uploaded.extension == 'csv' else pd.read_excel
        df = reader(uploaded.file.path)
    except Exception as e:
        raise ValueError(f'Erreur de lecture du fichier : {e}')
    match = next((c for c in df.columns if str(c) == col), None)
    if match is None:
        raise ValueError(f'La colonne « {col} » est introuvable dans {uploaded.name}.')
    data = pd.to_numeric(df[match], errors='coerce').dropna().astype(float).tolist()
    return uploaded, data


def _sample(form, files):
    """Common part of the mean test and the confidence interval."""
    source = _choice(form, 'source', ['summary', 'raw', 'column'])
    sigma = _float(form, 'sigma', 'σ connu') if form['sigma'].strip() else None
    uploaded, s = None, None
    if source == 'summary':
        xbar = _float(form, 'xbar', "Moyenne de l'échantillon x̄")
        n = _int(form, 'n', "Taille de l'échantillon n", 2, 10 ** 9)
        if sigma is None:
            s = _float(form, 's', 'Écart type S')
    else:
        if source == 'raw':
            data = _numbers(form['raw'], 'Données')
        else:
            uploaded, data = _read_column(form['column'], files)
        if len(data) < 2:
            raise ValueError('Il faut au moins 2 valeurs.')
        xbar, n = calculs.moyenne(data), len(data)
        s = inf.ecart_type_echantillon(data)

    auto = inf.choose_test(n, sigma is not None)
    kind = _choice(form, 'method', ['auto', 'z', 't'])
    if kind == 'auto':
        kind = auto
    if kind == 't':
        if s is None:
            raise ValueError('Le t de Student utilise S : entrez S et laissez vide le σ connu.')
        sd, symbol = s, 's'
        why = f'σ est inconnu et n = {n} est petit (n < 30)' if n < 30 else "c'est le choix fait dans le formulaire"
    else:
        sd, symbol = (sigma, 'σ') if sigma is not None else (s, 'S')
        why = ('σ est connu' if sigma is not None
               else f'n = {n} est grand (n ≥ 30), donc S remplace σ' if n >= 30 else "c'est le choix fait dans le formulaire")
    warning = None
    if kind == 'z' and auto == 't':
        warning = (f'σ est inconnu et n = {n} < 30 : le cours recommande ici le t de Student. '
                        "Le test z sous-estime l'incertitude.")
    return {'xbar': xbar, 'n': n, 'sd': sd, 'symbol': symbol, 'kind': kind, 'why': why,
            'warning': warning, 'file': uploaded}


# ── Charts ──────────────────────────────────────────────────

def _chart(cid, title, traces, **layout):
    return {'id': cid, 'data': traces, 'layout': {'title': {'text': title, 'x': 0.02, 'xanchor': 'left'}, 'margin': {'l': 60, 'r': 30, 't': 80, 'b': 60}, **layout}}


def _vline(x, color, dash='solid'):
    return {'type': 'line', 'x0': x, 'x1': x, 'y0': 0, 'y1': 1, 'yref': 'paper',
            'line': {'color': color, 'width': 2, 'dash': dash}}


def _density_chart(cid, title, kind, df, regions, lines, fill=RED_FILL, fill_name='Zone de rejet (α)'):
    """Density curve with shaded regions [(from, to)] and vertical lines [(x, color, dash, label)]."""
    law = inf.distribution(kind, df)
    marks = [abs(v) for v, *_ in lines]
    if kind == 'chi2':
        lo, hi = 0.0, max([float(law.ppf(0.999))] + marks) * 1.1
        # With 1 or 2 degrees of freedom the density explodes near 0: the curve is cut there.
        x = np.linspace(hi / 200 if df <= 2 else 0, hi, 500)
    else:
        hi = max([4.0] + [v * 1.15 for v in marks])
        lo = -hi
        x = np.linspace(lo, hi, 600)
    traces = [{'x': x.tolist(), 'y': law.pdf(x).tolist(), 'type': 'scatter', 'mode': 'lines',
               'name': {'z': 'N(0, 1)', 't': f'Student, ddl = {df}', 'chi2': f'χ², df = {df}'}[kind],
               'line': {'color': PRIMARY, 'width': 3}}]
    for i, (a, b) in enumerate(regions):
        xs = np.linspace(max(a, float(x[0])), min(b, hi), 200)
        traces.append({'x': xs.tolist(), 'y': law.pdf(xs).tolist(), 'type': 'scatter', 'mode': 'lines',
                       'fill': 'tozeroy', 'fillcolor': fill, 'line': {'width': 0},
                       'name': fill_name, 'showlegend': i == 0, 'hoverinfo': 'skip'})
    return _chart(cid, title, traces,
                  shapes=[_vline(v, c, d) for v, c, d, _ in lines],
                  annotations=[{'x': v, 'y': 1.0 - 0.08 * i, 'yref': 'paper', 'text': label,
                                'showarrow': False, 'xanchor': 'left', 'xshift': 5, 'font': {'color': c}}
                               for i, (v, c, _, label) in enumerate(lines)],
                  xaxis={'title': 'Statistique', 'range': [lo, hi]}, yaxis={'title': 'Densité', 'rangemode': 'tozero'},
                  legend={'orientation': 'h', 'y': -0.25})


def _tail_regions(tail, c):
    big = math.inf
    return {inf.RIGHT: [(c, big)], inf.LEFT: [(-big, -c)]}.get(tail, [(-big, -c), (c, big)])


# ── One function per tab ────────────────────────────────────

def _run_zscore(form, files):
    rows, points = [], []
    pairs = [('A', '')]
    if any(form[k].strip() for k in ('x2', 'mu2', 'sigma2')):
        pairs.append(('B', '2'))
    steps = []
    for name, suffix in pairs:
        x, mu = _float(form, 'x' + suffix, f'Valeur {name}'), _float(form, 'mu' + suffix, f'Moyenne {name}')
        sigma = _float(form, 'sigma' + suffix, f'Écart type {name}')
        z = inf.z_score(x, mu, sigma)
        below = float(inf.distribution('z').cdf(z))
        steps.append({'text': f'z({name}) = (x − μ) / σ = ({fmt(x)} − {fmt(mu)}) / {fmt(sigma)} = {fmt(z)}'})
        rows.append([name, fmt(z), f'{below * 100:.1f} %', inf.interpret_z(z)])
        points.append((name, z))
    if len(points) == 2:
        (_, a), (_, b) = points
        text = ('A et B sont au même niveau par rapport à leurs groupes.' if math.isclose(a, b, abs_tol=1e-9) else
                f'{"A" if a > b else "B"} est mieux placé par rapport à son propre groupe (score z plus grand), '
                        "même si les échelles d'origine sont différentes.")
    else:
        text = f'La valeur est à {fmt(abs(points[0][1]))} écart(s) type(s) {"au-dessus" if points[0][1] >= 0 else "au-dessous"} de la moyenne.'
    colors = [RED, GREEN]
    return {
        'title': 'Score z', 'steps': steps,
        'tables': [{'headers': ['Valeur', 'Score z', 'Part du groupe en dessous', 'Lecture'], 'rows': rows}],
        'conclusion': {'title': 'Conclusion', 'text': text, 'alert': False},
        'charts': [_density_chart('zscore_chart', 'Position sur N(0, 1)', 'z', None, [],
                                  [(z, colors[i], 'solid', f'{n}: z = {fmt(z)}') for i, (n, z) in enumerate(points)])],
        'save': {f'z ({n})': fmt(z) for n, z in points},
    }


def _run_mean(form, files):
    mu0, alpha = _float(form, 'mu0', 'Valeur de référence μ₀'), _alpha(form)
    tail = _choice(form, 'tail', list(TAIL_SIGN))
    smp = _sample(form, files)
    r = inf.mean_test(smp['xbar'], mu0, smp['sd'], smp['n'], alpha, tail, smp['kind'])
    k, crit, stat = smp['kind'], r['critical'], r['stat']
    crit_text = {inf.TWO_SIDED: f'±{fmt(crit)}', inf.RIGHT: fmt(crit), inf.LEFT: fmt(-crit)}[tail]
    compare = {inf.TWO_SIDED: (f'|{k}ₑ| = {fmt(abs(stat))}', '>', '≤', fmt(crit)),
               inf.RIGHT: (f'{k}ₑ = {fmt(stat)}', '>', '≤', fmt(crit)),
               inf.LEFT: (f'{k}ₑ = {fmt(stat)}', '<', '≥', fmt(-crit))}[tail]
    where = 'dans' if r['reject'] else 'hors de'
    df_text = f' avec ddl = n − 1 = {r["df"]}' if k == 't' else ''
    name = 'test z' if k == 'z' else 'test t de Student'
    charts = [_density_chart('mean_chart', f'{name[0].upper()}{name[1:]} : zone de rejet au seuil α = {pct(alpha)}', k, r['df'],
                             _tail_regions(tail, crit),
                             [(stat, GREEN, 'solid', f'{k}ₑ = {fmt(stat)}')]
                             + [(c, RED, 'dash', fmt(c)) for c in
                                {inf.TWO_SIDED: [-crit, crit], inf.RIGHT: [crit], inf.LEFT: [-crit]}[tail]])]
    notes = []
    if smp['warning']:
        notes.append({'title': 'Conditions', 'text': smp['warning'], 'warning': True})
    if k == 't':
        notes.append({'title': 'Condition', 'text': 'Le test t suppose que la population est à peu près normale.',
                      'warning': False})
    if tail == inf.TWO_SIDED:
        ci = inf.confidence_interval(smp['xbar'], smp['sd'], smp['n'], alpha, k)
        notes.append({'title': f"Lien avec l'intervalle de confiance à {pct(1 - alpha)}",
                      'text': f'[{fmt(ci["low"])} ; {fmt(ci["high"])}] {"ne contient pas" if r["reject"] else "contient"} '
                        f'μ₀ = {fmt(mu0)}, ce qui concorde avec la décision du test.', 'warning': False})
    return {
        'title': f'{name[0].upper()}{name[1:]} — H₁ : μ {TAIL_SIGN[tail]} {fmt(mu0)}',
        'hypotheses': [f'μ = {fmt(mu0)}', f'μ {TAIL_SIGN[tail]} {fmt(mu0)}'],
        'metrics': [("Moyenne de l'échantillon x̄", fmt(smp['xbar'])), (f'Écart type {smp["symbol"]}', fmt(smp['sd'])),
                    ("Taille de l'échantillon n", smp['n']), ('Statistique', fmt(stat)), ('Valeur critique', crit_text),
                    ('p-valeur', fmt(r['p'])), ('Preuve', inf.evidence(r['p']))],
        'steps': [
            {'text': f'Choix du test : {name}, car {smp["why"]}.'},
            {'text': f'Valeur critique au seuil α = {pct(alpha)}{df_text} : {crit_text}'},
            {'text': f'{k}ₑ = (x̄ − μ₀) / ({smp["symbol"]}/√n) = ({fmt(smp["xbar"])} − {fmt(mu0)}) / '
                     f'({fmt(smp["sd"])}/√{smp["n"]}) = {fmt(smp["xbar"] - mu0)} / {fmt(r["se"])} = {fmt(stat)}'},
            {'text': f'Comparaison : {compare[0]} {compare[1] if r["reject"] else compare[2]} {compare[3]} — '
                        f'la statistique est {where} la zone de rejet.'},
        ],
        'tables': [_decisions_table(r['p'])],
        'conclusion': _decision(r['reject'], alpha,
                                f'les données soutiennent H₁ : μ {TAIL_SIGN[tail]} {fmt(mu0)}.',
                                f"il n'y a pas assez de preuves que μ {TAIL_SIGN[tail]} {fmt(mu0)}."),
        'notes': notes, 'charts': charts, 'file': smp['file'],
        'save': {'test': name, 'H0': f'μ = {fmt(mu0)}', 'H1': f'μ {TAIL_SIGN[tail]} {fmt(mu0)}', 'alpha': alpha,
                 'mean': fmt(smp['xbar']), 'std': fmt(smp['sd']), 'n': smp['n'], 'statistic': fmt(stat),
                 'valeur critique': crit_text, 'p-valeur': fmt(r['p']), 'H0 rejetée': r['reject']},
    }


def _decision(reject, alpha, yes, no):
    if reject:
        return {'title': f'Rejeter H₀ au seuil α = {pct(alpha)}', 'text': f'À ce seuil, {yes}', 'alert': True}
    return {'title': f'Ne pas rejeter H₀ au seuil α = {pct(alpha)}',
            'text': f'À ce seuil, {no} Cela ne prouve pas que H₀ est vraie.', 'alert': False}


def _decisions_table(p):
    return {'title': 'Une p-valeur, tous les seuils de signification', 'headers': ['Seuil α', 'Comparaison', 'Décision'],
            'rows': [[pct(a), f'{fmt(p)} {"≤" if p <= a else ">"} {a:g}',
                      'Rejeter H₀' if p <= a else 'Ne pas rejeter H₀'] for a in (0.10, 0.05, 0.01)]}


def _run_chi2(form, files):
    alpha = _alpha(form)
    if _choice(form, 'mode', ['independence', 'goodness']) == 'independence':
        table = [_counts(ln, 'Effectifs observés') for ln in form['table'].strip().splitlines() if ln.strip()]
        if not table or len({len(r) for r in table}) != 1:
            raise ValueError("Toutes les lignes du tableau doivent avoir le même nombre d'effectifs.")
        r = inf.chi2_independence(table, alpha)
        cells = [(o, e) for ro, re_ in zip(table, r['expected']) for o, e in zip(ro, re_)]
        title, hyp = "Test d'indépendance du χ²", ['Les deux variables sont indépendantes.', 'Les deux variables sont liées.']
        yes, no = 'les deux variables sont liées.', "rien ne prouve l'existence d'un lien entre les deux variables."
        df_text = f'(lignes − 1)(colonnes − 1) = {len(table) - 1} × {len(table[0]) - 1} = {r["df"]}'
        e_text = 'E = total de la ligne × total de la colonne / N. Première case : ' \
                        f'{r["rows"][0]} × {r["cols"][0]} / {r["total"]} = {fmt(r["expected"][0][0])}'
        heads = [''] + [f'Colonne {j + 1}' for j in range(len(table[0]))] + ['Total']
        tables = [
            {'title': 'Effectifs observés O', 'headers': heads,
             'rows': [[f'Ligne {i + 1}', *row, r['rows'][i]] for i, row in enumerate(table)]
             + [['Total', *r['cols'], r['total']]]},
            {'title': 'Effectifs attendus E (si H₀ est vraie)', 'headers': heads[:-1],
             'rows': [[f'Ligne {i + 1}', *map(fmt, row)] for i, row in enumerate(r['expected'])]},
        ]
    else:
        observed = _counts(form['observed'], 'Effectifs observés')
        weights = _numbers(form['expected'], 'Valeurs théoriques') or [1] * len(observed)
        r = inf.chi2_goodness(observed, weights, alpha)
        cells = list(zip(observed, r['expected']))
        title = "Test d'ajustement du χ²"
        hyp = ['La distribution observée suit la distribution théorique.', 'Elle ne suit pas la distribution théorique.']
        yes, no = ('la distribution observée ne suit pas la distribution théorique.',
                   'rien ne prouve une différence avec la distribution théorique.')
        df_text = f'k − 1 = {len(observed)} − 1 = {r["df"]}'
        e_text = f'Effectifs théoriques, pour un total de N = {r["total"]} : {" ; ".join(map(fmt, r["expected"]))}'
        tables = [{'title': 'Effectifs observés et théoriques', 'headers': ['Catégorie', 'Observé O', 'Théorique E', '(O − E)² / E'],
                   'rows': [[i + 1, o, fmt(e), fmt((o - e) ** 2 / e)] for i, (o, e) in enumerate(cells)]}]
    terms = [f'({o} − {fmt(e)})²/{fmt(e)}' for o, e in cells]
    formula = ' + '.join(terms[:4]) + (' + …' if len(terms) > 4 else '')
    crit = r['critical']
    notes = [{'title': 'Validité', 'warning': not r['valid'],
              'text': "Tous les effectifs attendus sont d'au moins 5 : le test est valide." if r['valid'] else
              f"Un effectif attendu est inférieur à 5 (minimum : {fmt(r['min_expected'])}) : le résultat n'est pas fiable. "
                        'Regroupez des catégories ou recueillez plus de données.'}]
    return {
        'title': title, 'hypotheses': hyp,
        'metrics': [('Statistique χ²', fmt(r['stat'])), ('Degrés de liberté', r['df']), ('Valeur critique', fmt(crit)),
                    ('p-valeur', fmt(r['p'])), ('Preuve', inf.evidence(r['p']))],
        'steps': [
            {'text': f'ddl = {df_text}, donc la valeur critique au seuil α = {pct(alpha)} est {fmt(crit)}'},
            {'text': e_text},
            {'text': f'χ²ₑ = Σ (O − E)²/E = {formula} = {fmt(r["stat"])}'},
            {'text': f'Comparaison : {fmt(r["stat"])} {">" if r["reject"] else "≤"} {fmt(crit)}'},
        ],
        'tables': tables + [_decisions_table(r['p'])],
        'conclusion': _decision(r['reject'], alpha, yes, no), 'notes': notes,
        'charts': [_density_chart('chi2_chart', f'Loi du χ² : zone de rejet au seuil α = {pct(alpha)}', 'chi2', r['df'],
                                  [(crit, math.inf)],
                                  [(r['stat'], GREEN, 'solid', f'χ²ₑ = {fmt(r["stat"])}'), (crit, RED, 'dash', fmt(crit))])],
        'save': {'test': title, 'chi2': fmt(r['stat']), 'df': r['df'], 'alpha': alpha, 'valeur critique': fmt(crit),
                 'p-valeur': fmt(r['p']), 'H0 rejetée': r['reject'], 'effectifs attendus >= 5': r['valid']},
    }


def _run_pvalue(form, files):
    kind = _choice(form, 'law', ['z', 't', 'chi2'])
    stat = _float(form, 'stat', 'Statistique')
    df = None if kind == 'z' else _int(form, 'df', 'Degrés de liberté', 1, 10 ** 6)
    tail = inf.RIGHT if kind == 'chi2' else _choice(form, 'tail', list(TAIL_SIGN))
    if kind == 'chi2' and stat < 0:
        raise ValueError('Une statistique χ² ne peut pas être négative.')
    p = inf.p_value(kind, stat, tail, df)
    s = {'z': 'Z', 't': 'T', 'chi2': 'χ²'}[kind]
    formula = {inf.TWO_SIDED: f'2 × P({s} > |{fmt(stat)}|)', inf.RIGHT: f'P({s} > {fmt(stat)})',
               inf.LEFT: f'P({s} < {fmt(stat)})'}[tail]
    big = math.inf
    regions = {inf.TWO_SIDED: [(-big, -abs(stat)), (abs(stat), big)], inf.RIGHT: [(stat, big)],
               inf.LEFT: [(-big, stat)]}[tail]
    return {
        'title': 'p-valeur', 'metrics': [('p-valeur', fmt(p)), ('En pourcentage', f'{p * 100:.3g} %'), ('Preuve', inf.evidence(p))],
        'steps': [{'text': f'p = {formula} = {fmt(p)}'}], 'tables': [_decisions_table(p)],
        'notes': [{'title': 'Erreur fréquente', 'warning': True,
                   'text': "La p-valeur n'est pas la probabilité que H₀ soit vraie. Elle indique à quel point les données seraient surprenantes "
                        "si H₀ était vraie, et elle ne mesure pas l'importance pratique d'une différence."}],
        'charts': [_density_chart('pvalue_chart', "La p-valeur est l'aire colorée", kind, df, regions,
                                  [(stat, GREEN, 'solid', fmt(stat))], PRIMARY_FILL, f'p = {fmt(p)}')],
        'save': {'law': kind, 'statistic': fmt(stat), 'df': df, 'tail': tail, 'p-valeur': fmt(p)},
    }


def _run_ci(form, files):
    alpha = _alpha(form)
    smp = _sample(form, files)
    k, letter = smp['kind'], smp['kind']
    ci = inf.confidence_interval(smp['xbar'], smp['sd'], smp['n'], alpha, k)
    levels = [(a, inf.confidence_interval(smp['xbar'], smp['sd'], smp['n'], a, k)) for a in (0.10, 0.05, 0.01)]
    df_text = f' (ddl = {smp["n"] - 1})' if k == 't' else ''
    return {
        'title': f'Intervalle de confiance à {pct(1 - alpha)} pour μ',
        'metrics': [('Borne inférieure', fmt(ci['low'])), ('Borne supérieure', fmt(ci['high'])), ("Marge d'erreur", fmt(ci['margin'])),
                    ("Moyenne de l'échantillon x̄", fmt(smp['xbar'])), ("Taille de l'échantillon n", smp['n'])],
        'steps': [
            {'text': f'Loi utilisée : {"normale (z)" if k == "z" else "Student (t)"}, car {smp["why"]}. '
                        f'{letter}(α/2) = {fmt(ci["critical"])}{df_text}'},
            {'text': f'Erreur type : {smp["symbol"]}/√n = {fmt(smp["sd"])}/√{smp["n"]} = {fmt(ci["se"])}'},
            {'text': f"Marge d'erreur : {fmt(ci['critical'])} × {fmt(ci['se'])} = {fmt(ci['margin'])}"},
            {'text': f'IC = {fmt(smp["xbar"])} ± {fmt(ci["margin"])} = [{fmt(ci["low"])} ; {fmt(ci["high"])}]'},
        ],
        'tables': [{'title': 'Plus de confiance donne un intervalle plus large', 'headers': ['Confiance', 'Valeur critique', 'Intervalle', 'Largeur'],
                    'rows': [[pct(1 - a), fmt(c['critical']), f'[{fmt(c["low"])} ; {fmt(c["high"])}]',
                              fmt(c['high'] - c['low'])] for a, c in levels]}],
        'notes': ([{'title': 'Conditions', 'text': smp['warning'], 'warning': True}] if smp['warning'] else [])
        + [{'title': 'Comment le lire', 'warning': False,
            'text': f"Si on répétait l'échantillonnage de nombreuses fois, environ {pct(1 - alpha)} des intervalles ainsi construits "
                        'contiendraient μ. Le pourcentage décrit la méthode, pas cet intervalle en particulier.'}],
        'charts': [_chart('ci_chart', 'Intervalles à 90 %, 95 % et 99 %', [
            {'x': [smp['xbar']] * 3, 'y': [pct(1 - a) for a, _ in levels], 'type': 'scatter', 'mode': 'markers',
             'marker': {'size': 10, 'color': PRIMARY}, 'name': 'x̄ et intervalle',
             'error_x': {'type': 'data', 'array': [c['margin'] for _, c in levels], 'thickness': 3, 'width': 10, 'color': PRIMARY}}],
            xaxis={'title': 'Valeurs plausibles de μ'}, yaxis={'title': 'Confiance', 'type': 'category'}, height=320)],
        'file': smp['file'],
        'save': {'confidence': pct(1 - alpha), 'law': k, 'mean': fmt(smp['xbar']), 'std': fmt(smp['sd']), 'n': smp['n'],
                 'margin': fmt(ci['margin']), 'lower': fmt(ci['low']), 'upper': fmt(ci['high'])},
    }


def _run_simulation(form, files):
    mu, sigma = _float(form, 'mu', 'Vraie moyenne μ'), _float(form, 'sigma', 'σ')
    if sigma <= 0:
        raise ValueError('σ doit être supérieur à 0.')
    n, count, alpha = _int(form, 'n', "Taille de l'échantillon n", 2, 5000), _int(form, 'count', "Nombre d'échantillons", 5, 200), _alpha(form)
    sims = inf.simulate_intervals(mu, sigma, n, alpha, count)
    hits = sum(s['hit'] for s in sims)
    traces = []
    for hit, color, name in ((True, PRIMARY, 'Contient μ'), (False, RED, 'Ne contient pas μ')):
        pts = [(i + 1, s) for i, s in enumerate(sims) if s['hit'] is hit]
        if pts:
            traces.append({'x': [s['mean'] for _, s in pts], 'y': [i for i, _ in pts], 'type': 'scatter', 'mode': 'markers',
                           'name': name, 'marker': {'color': color, 'size': 6},
                           'error_x': {'type': 'data', 'array': [s['high'] - s['mean'] for _, s in pts], 'color': color}})
    return {
        'title': f'Simulation de {count} intervalles à {pct(1 - alpha)}',
        'metrics': [('Contiennent μ', f'{hits} / {count}'), ('Taux observé', f'{hits / count * 100:.1f} %'),
                    ('Nombre attendu', f'environ {count * (1 - alpha):.1f}')],
        'charts': [_chart('sim_chart', f'Chaque ligne est un échantillon (vraie moyenne μ = {fmt(mu)})', traces,
                          shapes=[_vline(mu, GREEN)], xaxis={'title': 'Valeur'}, yaxis={'title': 'Échantillon'},
                          height=max(420, 16 * count + 160))],
        'notes': [{'title': 'Comment le lire', 'warning': False,
                   'text': 'Relancez la simulation : les intervalles changent à chaque tirage, mais la part de ceux qui contiennent μ '
                        'reste proche du niveau de confiance.'}],
    }


TABS = {'zscore': _run_zscore, 'mean': _run_mean, 'chi2': _run_chi2,
        'pvalue': _run_pvalue, 'ci': _run_ci, 'simulation': _run_simulation}
TITLES = {'zscore': 'Score z', 'mean': "Test d'une moyenne", 'chi2': 'Test du χ²', 'pvalue': 'p-valeur',
          'ci': 'Intervalle de confiance'}


@login_required
def inferential_stats(request):
    forms = {tab: dict(values) for tab, values in DEFAULTS.items()}
    tab, result = 'concepts', None
    files = UploadedFile.objects.filter(user=request.user)

    if request.method == 'POST' and request.POST.get('tab') in TABS:
        tab = request.POST['tab']
        form = forms[tab]
        for key in form:
            form[key] = request.POST.get(key, '')
        try:
            result = TABS[tab](form, files)
            if 'save' in result:
                AnalysisHistory.objects.create(
                    user=request.user,
                    file=result.get('file'), analysis_type='inferential',
                    title=f'Inférence : {TITLES[tab]}',
                    parameters={k: v for k, v in form.items() if v.strip()},
                    results=result['save'],
                )
        except ValueError as e:
            messages.error(request, str(e))

    return render(request, 'statistiques/inferential.html', {
        'active_page': 'inferential', 'tab': tab, 'forms': forms, 'result': result,
        'columns': _numeric_columns(files),
        'alphas': [(a, pct(float(a)), pct(1 - float(a))) for a in ALPHAS],
        'tails': [(inf.TWO_SIDED, 'Bilatéral (μ ≠ μ₀)'), (inf.RIGHT, 'Unilatéral à droite (μ > μ₀)'),
                  (inf.LEFT, 'Unilatéral à gauche (μ < μ₀)')],
    })
