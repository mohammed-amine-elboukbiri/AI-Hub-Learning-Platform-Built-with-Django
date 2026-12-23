"""Linear Algebra page (Chapter 3): one form per tab, one shared result format."""
import math

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from core.models import AnalysisHistory
from . import calculs as alg
from .calculs import fmt, fmt_matrix, fmt_vector, par

PURPLE, TEAL, RED, GREY = '#7c3aed', '#0891b2', '#ef4444', '#94a3b8'

# The forms open on the examples of the course.
DEFAULTS = {
    'system': {'matrix': '3 1 8\n1 -2 5'},
    'matvec': {'matrix': '0 -1\n1 0', 'vector': '1 0'},
    'matmat': {'m': '2 0\n0 3', 'n': '0 -1\n1 0'},
    'dot': {'a': '3 2', 'b': '4 0'},
    'det': {'matrix': '3 1\n1 2'},
    'inverse': {'matrix': '2 1\n1 1'},
    'eigen': {'matrix': '3 1\n0 2', 'u': '1 1'},
}


# ── Display helpers ─────────────────────────────────────────

def T(text):
    return {'t': text}


def M(matrix, bar=None):
    """Matrix block; `bar` draws the vertical line of an augmented matrix."""
    return {'m': fmt_matrix(matrix), 'bar': bar}


def V(vector):
    return M([[x] for x in vector])


def _gauss_steps(start, steps, bar):
    return [{'parts': [M(start, bar), T('matrice de départ')]}] + [
        {'parts': [M(s['matrix'], bar), T(s['text'])]} for s in steps]


# ── Charts (plane, 2 dimensions) ────────────────────────────

def _arrow(v, name, color, dash='solid', start=(0, 0)):
    return {'x': [float(start[0]), float(v[0])], 'y': [float(start[1]), float(v[1])],
            'type': 'scatter', 'mode': 'lines+markers', 'name': name,
            'line': {'color': color, 'width': 3, 'dash': dash},
            'marker': {'symbol': ['circle', 'arrow'], 'size': [1, 14], 'angleref': 'previous', 'color': color}}


def _square(m, name, color, dash='solid', fill=None):
    """Image of the unit square by m."""
    pts = [alg.mat_vec(m, p) for p in ((0, 0), (1, 0), (1, 1), (0, 1), (0, 0))]
    trace = {'x': [float(p[0]) for p in pts], 'y': [float(p[1]) for p in pts], 'type': 'scatter',
             'mode': 'lines', 'name': name, 'line': {'color': color, 'width': 2, 'dash': dash}}
    return {**trace, 'fill': 'toself', 'fillcolor': fill} if fill else trace


def _plane(cid, title, traces):
    return {'id': cid, 'data': traces, 'layout': {
        'title': {'text': title, 'x': 0.02, 'xanchor': 'left'}, 'height': 520,
        'margin': {'l': 60, 'r': 30, 't': 80, 'b': 60}, 'legend': {'orientation': 'h', 'y': -0.2},
        'xaxis': {'title': 'x', 'zeroline': True, 'zerolinewidth': 2},
        'yaxis': {'title': 'y', 'zeroline': True, 'zerolinewidth': 2, 'scaleanchor': 'x', 'scaleratio': 1}}}


def _transform_chart(cid, title, m, extra=()):
    unit = alg.identity(2)
    i, j = [r[0] for r in m], [r[1] for r in m]
    return _plane(cid, title, [
        _square(unit, 'Carré unité', GREY, 'dash'),
        _square(m, 'Image du carré', PURPLE, fill='rgba(124, 58, 237, 0.18)'),
        _arrow(i, 'i′ = image de i (colonne 1)', TEAL), _arrow(j, 'j′ = image de j (colonne 2)', PURPLE), *extra])


def _is_2x2(m):
    return len(m) == 2 and len(m[0]) == 2


# ── One function per tab ────────────────────────────────────

def _run_system(form):
    aug = alg.parse_matrix(form['matrix'], 'la matrice augmentée', alg.MAX_SIZE + 1)
    r = alg.solve_system(aug)
    names, bar = r['names'], r['n']
    if r['status'] == 'unique':
        text = ', '.join(f'{v} = {fmt(x)}' for v, x in zip(names, r['solution']))
        concl = {'title': 'Solution unique', 'text': text, 'alert': False}
        check = [{'text': 'Vérification, ligne %d : %s = %s ✓' % (
            k + 1, ' + '.join(f'{par(c)}·{par(x)}' for c, x in zip(row, r['solution'])), fmt(row[bar]))}
            for k, row in enumerate(aug)]
    elif r['status'] == 'none':
        text = 'Une ligne se lit 0 = nombre non nul : les équations se contredisent.'
        concl, check = {'title': 'Aucune solution', 'text': text, 'alert': True}, []
    else:
        text = ', '.join(r['exprs'] + [f'{f} est libre' for f in r['free']])
        concl = {'title': 'Infinité de solutions', 'text': text, 'alert': False}
        check = []
    return {
        'title': 'Élimination de Gauss', 'steps': _gauss_steps(aug, r['steps'], bar) + check, 'conclusion': concl,
        'metrics': [('Équations', len(aug)), ('Inconnues', r['n']), ('Rang', r['rank'])],
        'save': {'result': concl['title'], 'solution': text},
    }


def _run_matvec(form):
    m, v = alg.parse_matrix(form['matrix']), alg.parse_vector(form['vector'])
    w = alg.mat_vec(m, v)
    steps = [{'text': f'Ligne {i + 1} : ' + ' + '.join(f'{par(a)}·{par(b)}' for a, b in zip(row, v)) + f' = {fmt(x)}'}
             for i, (row, x) in enumerate(zip(m, w))]
    charts = []
    if _is_2x2(m):
        charts.append(_transform_chart('matvec_chart', 'Effet de M sur le plan', m,
                                       [_arrow(v, 'v', GREY), _arrow(w, 'Mv', RED)]))
    return {
        'title': 'Matrice × vecteur', 'steps': [{'parts': [M(m), T('×'), V(v), T('='), V(w)]}] + steps,
        'conclusion': {'title': 'Résultat', 'text': f'Mv = {fmt_vector(w)}', 'alert': False},
        'charts': charts, 'save': {'Mv': fmt_vector(w)},
    }


def _run_matmat(form):
    m, n = alg.parse_matrix(form['m'], 'la matrice M'), alg.parse_matrix(form['n'], 'la matrice N')
    p = alg.mat_mul(m, n)
    steps = [{'parts': [M(m), T('×'), M(n), T('='), M(p)]}]
    for i, row in enumerate(m):
        for j, col in enumerate(zip(*n)):
            steps.append({'text': f'Ligne {i + 1} de M · colonne {j + 1} de N : '
                                  + ' + '.join(f'{par(a)}·{par(b)}' for a, b in zip(row, col)) + f' = {fmt(p[i][j])}'})
    charts, notes = [], []
    if _is_2x2(m) and _is_2x2(n):
        i = [1, 0]
        ni = alg.mat_vec(n, i)
        steps.append({'text': f'Étape par étape sur i = (1, 0) : N·i = {fmt_vector(ni)}, puis M·(N·i) = '
                        f'{fmt_vector(alg.mat_vec(m, ni))}. Directement : (MN)·i = {fmt_vector(alg.mat_vec(p, i))} ✓'})
        charts.append(_plane('matmat_chart', "D'abord N, puis M", [
            _square(alg.identity(2), 'Carré unité', GREY, 'dash'), _square(n, 'Après N', TEAL),
            _square(p, 'Après N puis M', PURPLE, fill='rgba(124, 58, 237, 0.18)')]))
    if len(m) == len(m[0]) == len(n) == len(n[0]):
        q = alg.mat_mul(n, m)
        notes.append({'title': "L'ordre compte", 'warning': False,
                      'text': "Ici M × N = N × M, mais ce n'est pas vrai en général." if p == q else
                      'Ici N × M donne une matrice différente : ' + ' ; '.join(' '.join(r) for r in fmt_matrix(q)) + '.'})
    return {'title': 'Matrice × matrice', 'steps': steps, 'notes': notes, 'charts': charts,
            'save': {'M x N': ' ; '.join(' '.join(r) for r in fmt_matrix(p))}}


def _run_dot(form):
    a, b = alg.parse_vector(form['a'], 'le vecteur a'), alg.parse_vector(form['b'], 'le vecteur b')
    d, na, nb = alg.dot(a, b), alg.norm(a), alg.norm(b)
    steps = [{'text': 'a · b = ' + ' + '.join(f'{par(x)}·{par(y)}' for x, y in zip(a, b)) + f' = {fmt(d)}'},
             {'text': f'‖a‖ = {fmt(na)} et ‖b‖ = {fmt(nb)}'}]
    metrics = [('a · b', fmt(d)), ('‖a‖', fmt(na)), ('‖b‖', fmt(nb))]
    text = ('Les vecteurs vont à peu près dans la même direction (angle inférieur à 90°).' if d > 0 else
            'Les vecteurs vont à peu près dans des directions opposées (angle supérieur à 90°).' if d < 0 else
            'Les vecteurs sont perpendiculaires.')
    if na == 0 or nb == 0:
        text = "L'un des vecteurs est nul, donc l'angle n'est pas défini."
    else:
        cos = max(-1.0, min(1.0, float(d) / (na * nb)))
        angle = math.degrees(math.acos(cos))
        steps += [{'text': f'cos θ = (a · b) / (‖a‖ ‖b‖) = {fmt(d)} / ({fmt(na)} × {fmt(nb)}) = {fmt(cos)}, donc θ = {angle:.2f}°'},
                  {'text': f'Projection de a sur b : ‖a‖ cos θ = {fmt(na * cos)}. Multipliée par ‖b‖ = {fmt(nb)}, elle donne a · b = {fmt(d)} ✓'}]
        metrics += [('cos θ (similarité)', fmt(cos)), ('Angle θ', f'{angle:.2f}°'), ('Projection de a sur b', fmt(na * cos))]
    charts = []
    if len(a) == 2:
        traces = [_arrow(a, 'a', RED), _arrow(b, 'b', TEAL)]
        if nb:
            k = d / alg.dot(b, b)
            foot = [k * x for x in b]
            traces += [
                {'x': [float(a[0]), float(foot[0])], 'y': [float(a[1]), float(foot[1])], 'type': 'scatter', 'mode': 'lines',
                 'name': 'Perpendiculaire à b', 'line': {'color': GREY, 'dash': 'dash', 'width': 2}},
                {'x': [0, float(foot[0])], 'y': [0, float(foot[1])], 'type': 'scatter', 'mode': 'lines',
                 'name': 'Projection de a sur b', 'line': {'color': PURPLE, 'width': 6}, 'opacity': 0.5}]
        charts.append(_plane('dot_chart', 'Projection de a sur b', traces))
    return {'title': 'Produit scalaire', 'steps': steps, 'metrics': metrics, 'charts': charts,
            'conclusion': {'title': 'Interprétation', 'text': text, 'alert': False}, 'save': dict(metrics)}


def _run_det(form):
    m = alg.parse_matrix(form['matrix'])
    d = alg.determinant(m)
    if _is_2x2(m):
        (a, b), (c, e) = m
        steps = [{'parts': [T('M ='), M(m)]},
                 {'text': f'det(M) = ad − bc = {par(a)}·{par(e)} − {par(b)}·{par(c)} = {fmt(d)}'}]
    elif len(m) == 3:
        parts = []
        for j in range(3):
            minor = [[row[k] for k in range(3) if k != j] for row in m[1:]]
            parts.append(f'{"+" if j != 1 else "−"} {par(m[0][j])}·{par(alg.determinant(minor))}')
        steps = [{'parts': [T('M ='), M(m)]},
                 {'text': f'Développement selon la première ligne : det(M) = {" ".join(parts)[2:]} = {fmt(d)}'}]
    else:
        steps = [{'parts': [T('M ='), M(m)]},
                 {'text': f'Calculé par élimination de Gauss (produit des pivots, signe changé à chaque échange) : det(M) = {fmt(d)}'}]
    what = 'aires sont multipliées' if len(m) == 2 else 'volumes sont multipliés'
    if d == 0:
        text = ("La transformation écrase l'espace sur une dimension plus petite : les colonnes sont linéairement dépendantes, "
                        "de l'information est perdue et la matrice n'est pas inversible.")
    else:
        text = f'Les {what} par {fmt(abs(d))}. ' + (
            "L'orientation est inversée, comme dans un miroir. " if d < 0 else '') + 'La matrice est inversible.'
    return {
        'title': 'Déterminant', 'steps': steps, 'metrics': [('det(M)', fmt(d)), ('Inversible', 'Non' if d == 0 else 'Oui')],
        'conclusion': {'title': f'det(M) = {fmt(d)}', 'text': text, 'alert': d == 0},
        'charts': [_transform_chart('det_chart', f"Aire de l'image du carré unité = {fmt(abs(d))}", m)] if _is_2x2(m) else [],
        'save': {'det(M)': fmt(d), 'invertible': d != 0},
    }


def _run_inverse(form):
    m = alg.parse_matrix(form['matrix'])
    d = alg.determinant(m)
    inv, gauss = alg.inverse(m)
    n = len(m)
    if _is_2x2(m):
        (a, b), (c, e) = m
        steps = [{'text': f'det(M) = ad − bc = {par(a)}·{par(e)} − {par(b)}·{par(c)} = {fmt(d)}'}]
        if inv:
            steps.append({'parts': [T(f'M⁻¹ = 1/{par(d)} ×'), M([[e, -b], [-c, a]]), T('='), M(inv)]})
    else:
        aug = [row + unit for row, unit in zip(m, alg.identity(n))]
        steps = [{'text': f'det(M) = {fmt(d)}'}] + (_gauss_steps(aug, gauss, n) if inv else [])
    if inv is None:
        return {'title': 'Inverse', 'steps': steps, 'metrics': [('det(M)', '0')],
                'conclusion': {'title': "Pas d'inverse", 'alert': True,
                               'text': "det(M) = 0 : plusieurs points de départ peuvent donner la même image, donc on ne peut pas revenir en arrière de façon unique."},
                'save': {'det(M)': '0', 'inverse': 'aucun'}}
    steps.append({'parts': [T('Vérification : M × M⁻¹ ='), M(m), T('×'), M(inv), T('='), M(alg.mat_mul(m, inv)), T('= I ✓')]})
    return {
        'title': 'Inverse', 'steps': steps, 'metrics': [('det(M)', fmt(d))],
        'conclusion': {'title': 'M est inversible', 'alert': False,
                       'text': "La transformation est réversible : chaque image vient d'un seul point de départ."},
        'charts': [_transform_chart('inverse_chart', 'Effet de M⁻¹ sur le plan', inv)] if _is_2x2(m) else [],
        'save': {'det(M)': fmt(d), 'inverse': ' ; '.join(' '.join(r) for r in fmt_matrix(inv))},
    }


def _complex(z):
    return f'{fmt(z.real)} {"+" if z.imag >= 0 else "−"} {fmt(abs(z.imag))}i'


def _run_eigen(form):
    m = alg.parse_matrix(form['matrix'])
    values = alg.eigen(m)
    n = len(m)
    u = alg.parse_vector(form['u'], 'le vecteur u') if form['u'].strip() else None
    mu = alg.mat_vec(m, u) if u else None
    steps = [{'parts': [T('M ='), M(m)]}]
    if n == 2:
        tr, d = m[0][0] + m[1][1], alg.determinant(m)
        delta = tr * tr - 4 * d

        def term(k, suffix):
            coef = '' if suffix and abs(k) == 1 else fmt(abs(k))
            return f' {"+" if k > 0 else "−"} {coef}{suffix}' if k else ''
        steps.append({'text': f'det(M − λI) = 0  ⇒  λ²{term(-tr, "λ")}{term(d, "")} = 0  (λ² − trace·λ + det)'})
        steps.append({'text': f'Discriminant Δ = {par(tr)}² − 4·{par(d)} = {fmt(delta)}: ' + (
            'deux valeurs propres réelles.' if delta > 0 else 'une valeur propre double.' if delta == 0 else 'aucune valeur propre réelle.')})
    else:
        steps.append({'text': f'Les valeurs propres sont les {n} racines de det(M − λI) = 0, trouvées numériquement.'})
    rows, traces, save = [], [], {}
    for k, e in enumerate(values, 1):
        if not e['real']:
            rows.append([_complex(e['value']), '—', '—', "Complexe : la transformation contient une rotation, aucune direction réelle n'est conservée."])
            save[f'lambda {k}'] = _complex(e['value'])
            continue
        lam = e['value']
        label = fmt(lam) + (f' (×{e["multiplicity"]})' if e['multiplicity'] > 1 else '')
        save[f'lambda {k}'] = label
        for v in e['vectors']:
            w = [lam * x for x in v]
            rows.append([label, fmt_vector(v), fmt_vector(w), alg.interpret_eigenvalue(lam)])
            save[f'vecteurs {k}'] = ' ; '.join(fmt_vector(x) for x in e['vectors'])
            if n == 2:
                i = len(traces) // 2 + 1
                traces += [_arrow(w, f'Mv{i} = {fmt(lam)}·v{i}', (PURPLE, '#f59e0b')[i - 1], 'dash'),
                           _arrow(v, f'v{i}', (TEAL, '#b45309')[i - 1])]
    notes = []
    missing = [e for e in values if e['real'] and len(e['vectors']) < e['multiplicity']]
    if missing:
        notes.append({'title': 'Directions manquantes', 'warning': True,
                      'text': f'λ = {fmt(missing[0]["value"])} est comptée {missing[0]["multiplicity"]} fois mais a seulement '
                        f"{len(missing[0]['vectors'])} vecteur(s) propre(s) indépendant(s) : la matrice n'est pas diagonalisable."})
    if u:
        is_zero = all(x == 0 for x in u)
        proper = not is_zero and all(u[i] * mu[j] == u[j] * mu[i] for i in range(n) for j in range(i))
        notes.append({'title': 'Vecteur test u', 'warning': False, 'text': f'u = {fmt_vector(u)} devient Mu = {fmt_vector(mu)} : ' + (
            "le vecteur nul n'est jamais un vecteur propre." if is_zero else
            'il reste sur sa propre droite, donc u est un vecteur propre.' if proper else "sa direction change, donc u n'est pas un vecteur propre.")})
        if n == 2:
            traces += [_arrow(u, 'u', GREY), _arrow(mu, 'Mu', RED)]
    return {
        'title': 'Valeurs propres et vecteurs propres', 'steps': steps, 'notes': notes,
        'tables': [{'title': 'Mv = λv', 'headers': ['λ', 'Vecteur propre v', 'Mv = λv', 'Effet visuel'], 'rows': rows}],
        'charts': [_plane('eigen_chart', 'Les vecteurs propres restent sur leur propre droite', traces)] if traces else [], 'save': save,
    }


TABS = {'system': _run_system, 'matvec': _run_matvec, 'matmat': _run_matmat, 'dot': _run_dot,
        'det': _run_det, 'inverse': _run_inverse, 'eigen': _run_eigen}


@login_required
def linear_algebra(request):
    forms = {tab: dict(values) for tab, values in DEFAULTS.items()}
    tab, result = 'system', None

    if request.method == 'POST' and request.POST.get('tab') in TABS:
        tab = request.POST['tab']
        form = forms[tab]
        for key in form:
            form[key] = request.POST.get(key, '')
        try:
            result = TABS[tab](form)
            AnalysisHistory.objects.create(
                user=request.user,
                analysis_type='algebra', title=f'Algèbre linéaire : {result["title"]}',
                parameters=form, results=result['save'],
            )
        except ValueError as e:
            messages.error(request, str(e))

    return render(request, 'algebre/linear_algebra.html', {
        'active_page': 'algebra', 'tab': tab, 'forms': forms, 'result': result,
    })
