import json
import numpy as np
import pandas as pd
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from scipy import stats as sp_stats
from scipy import interpolate
from core.libelles import libelle
from core.models import UploadedFile, AnalysisHistory
from statistiques import calculs


class NpEncoder(json.JSONEncoder):
    """JSON encoder that handles numpy types."""
    def default(self, obj):
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, (np.bool_,)):
            return bool(obj)
        return super().default(obj)


def _load_file(uploaded):
    ext = uploaded.name.rsplit('.', 1)[-1].lower()
    if ext == 'csv':
        return pd.read_csv(uploaded.file.path)
    return pd.read_excel(uploaded.file.path)


def _paired_values(df, col1, col2):
    """Values of two columns, keeping only the rows where both are present."""
    pairs = df[[col1, col2]].dropna()
    return pairs.iloc[:, 0].values.astype(float), pairs.iloc[:, 1].values.astype(float)


# ─── File selectors ────────────────────────────────────────

@login_required
def trend_select(request):
    return render(request, 'analysis/select_file.html', {
        'files': UploadedFile.objects.filter(user=request.user),
        'active_page': 'trends',
        'target_url_name': 'trend_analysis',
        'section_title': 'Analyse de tendances',
        'section_subtitle': 'Analysez les tendances, les corrélations et les structures de vos données',
        'section_icon': 'fas fa-chart-line',
    })


@login_required
def pandas_select(request):
    return render(request, 'analysis/select_file.html', {
        'files': UploadedFile.objects.filter(user=request.user),
        'active_page': 'pandas',
        'target_url_name': 'pandas_lab',
        'section_title': 'Labo Pandas',
        'section_subtitle': 'Explorez et transformez vos données avec Pandas',
        'section_icon': 'fas fa-table',
    })


@login_required
def scipy_select(request):
    return render(request, 'analysis/select_file.html', {
        'files': UploadedFile.objects.filter(user=request.user),
        'active_page': 'scipy',
        'target_url_name': 'scipy_lab',
        'section_title': 'Labo SciPy',
        'section_subtitle': 'Tests statistiques et analyse scientifique',
        'section_icon': 'fas fa-flask',
    })


# ─── Trend Analysis ───────────────────────────────────────

@login_required
def trend_analysis(request, file_id):
    uploaded = get_object_or_404(UploadedFile, pk=file_id, user=request.user)
    try:
        df = _load_file(uploaded)
    except Exception as e:
        messages.error(request, f'Erreur de lecture du fichier : {e}')
        return redirect('trend_select')

    numeric_cols = list(df.select_dtypes(include='number').columns)
    all_cols = list(df.columns)
    results = {}
    charts = []
    analysis_type = ''

    if request.method == 'POST':
        analysis_type = request.POST.get('analysis_type', '')
        selected = request.POST.getlist('columns') or []

        try:
            if analysis_type == 'moving_average':
                window = int(request.POST.get('window', 5))
                col = request.POST.get('ma_column', '')
                if col and col in df.columns:
                    data = df[col].dropna().tolist()
                    ma = pd.Series(data).rolling(window=window, min_periods=1).mean().tolist()
                    charts.append({
                        'id': 'ma_chart',
                        'data': json.dumps([
                            {'y': data, 'type': 'scatter', 'mode': 'lines', 'name': "Données d'origine", 'opacity': 0.6},
                            {'y': ma, 'type': 'scatter', 'mode': 'lines', 'name': f'Moyenne mobile (fenêtre = {window})', 'line': {'width': 3}},
                        ], cls=NpEncoder),
                        'layout': json.dumps({'title': f'Moyenne mobile — {col}', 'xaxis': {'title': 'Indice'}, 'yaxis': {'title': col}}),
                    })
                    results['column'] = col
                    results['window'] = window
                    results['trend'] = 'En hausse' if ma[-1] > ma[0] else 'En baisse' if ma[-1] < ma[0] else 'Stable'

            elif analysis_type == 'correlation':
                if len(numeric_cols) >= 2:
                    corr = df[numeric_cols].corr().round(4)
                    charts.append({
                        'id': 'corr_chart',
                        'data': json.dumps([{
                            'z': corr.values.tolist(),
                            'x': numeric_cols, 'y': numeric_cols,
                            'type': 'heatmap', 'colorscale': 'RdBu', 'zmin': -1, 'zmax': 1,
                            'text': corr.values.round(2).tolist(), 'texttemplate': '%{text}',
                        }], cls=NpEncoder),
                        'layout': json.dumps({'title': 'Matrice de corrélation', 'height': 500}),
                    })
                    results['correlation_matrix'] = corr.to_dict()
                else:
                    messages.warning(request, 'Il faut au moins 2 colonnes numériques pour la corrélation.')

            elif analysis_type == 'regression':
                x_col = request.POST.get('x_column', '')
                y_col = request.POST.get('y_column', '')
                if x_col in df.columns and y_col in df.columns:
                    x_data, y_data = _paired_values(df, x_col, y_col)
                    slope, intercept, r, p, se = sp_stats.linregress(x_data, y_data)
                    line_y = [float(slope * x + intercept) for x in x_data]
                    charts.append({
                        'id': 'reg_chart',
                        'data': json.dumps([
                            {'x': x_data.tolist(), 'y': y_data.tolist(), 'type': 'scatter', 'mode': 'markers', 'name': 'Données'},
                            {'x': x_data.tolist(), 'y': line_y, 'type': 'scatter', 'mode': 'lines', 'name': f'y = {slope:.4f}x + {intercept:.4f}', 'line': {'color': 'red', 'width': 2}},
                        ], cls=NpEncoder),
                        'layout': json.dumps({'title': f'Régression linéaire : {y_col} en fonction de {x_col}', 'xaxis': {'title': x_col}, 'yaxis': {'title': y_col}}),
                    })
                    results = {
                        'slope': round(float(slope), 6), 'intercept': round(float(intercept), 6),
                        'r_value': round(float(r), 6), 'r_squared': round(float(r ** 2), 6),
                        'p_value': float(p), 'std_error': round(float(se), 6),
                        'x_column': x_col, 'y_column': y_col,
                    }

            elif analysis_type == 'outliers':
                col = request.POST.get('outlier_column', '')
                if col and col in df.columns:
                    data = df[col].dropna().values.astype(float)
                    q1, q3 = float(np.percentile(data, 25)), float(np.percentile(data, 75))
                    iqr = q3 - q1
                    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                    outliers = data[(data < lower) | (data > upper)]
                    charts.append({
                        'id': 'outlier_chart',
                        'data': json.dumps([{
                            'y': data.tolist(), 'type': 'box', 'name': col,
                            'boxpoints': 'all', 'jitter': 0.3, 'pointpos': -1.8,
                            'marker': {'color': 'rgba(79, 70, 229, 0.7)'},
                        }], cls=NpEncoder),
                        'layout': json.dumps({'title': f'Valeurs aberrantes — {col}', 'yaxis': {'title': col}}),
                    })
                    results = {
                        'column': col, 'total': len(data), 'outlier_count': len(outliers),
                        'q1': round(q1, 4), 'q3': round(q3, 4), 'iqr': round(iqr, 4),
                        'lower_bound': round(lower, 4), 'upper_bound': round(upper, 4),
                        'outlier_values': [round(float(v), 4) for v in outliers[:20]],
                    }

            if results:
                save_results = {k: v for k, v in results.items() if not isinstance(v, dict)}
                AnalysisHistory.objects.create(
                    user=request.user,
                    file=uploaded, analysis_type='trends',
                    title=f'Tendances ({libelle(analysis_type)}) — {uploaded.name}',
                    parameters={'analysis_type': analysis_type},
                    results=save_results,
                )
                messages.success(request, 'Analyse terminée avec succès.')
        except Exception as e:
            messages.error(request, f"Erreur pendant l'analyse : {e}")

    return render(request, 'analysis/trends.html', {
        'active_page': 'trends',
        'uploaded': uploaded,
        'numeric_cols': numeric_cols,
        'all_cols': all_cols,
        'results': results,
        'charts': charts,
        'analysis_type': analysis_type,
    })


# ─── Combinatorics ────────────────────────────────────────

@login_required
def combinatorics(request):
    results = None
    n_val = ''
    k_val = ''

    if request.method == 'POST':
        try:
            n_val = request.POST.get('n', '')
            k_val = request.POST.get('k', '')
            n = int(n_val)
            k = int(k_val)
            if n < 0 or k < 0:
                raise ValueError("n et k doivent être positifs ou nuls.")

            results = {
                'n': n, 'k': k,
                'factorial_n': calculs.factorielle(n),
                'factorial_k': calculs.factorielle(k) if k <= 170 else 'Trop grand',
                'factorial_nk': calculs.factorielle(n - k) if k <= n else 'N/A',
            }
            if k <= n:
                results['arrangements'] = calculs.arrangements(n, k)
                results['combinations'] = calculs.combinaisons(n, k)
            else:
                results['arrangements'] = 'k doit être ≤ n'
                results['combinations'] = 'k doit être ≤ n'

            results['arrangements_rep'] = calculs.arrangements_repetition(n, k)
            results['combinations_rep'] = calculs.combinaisons_repetition(n, k)

            # Steps
            if n <= 20:
                results['factorial_steps'] = ' × '.join(str(i) for i in range(n, 0, -1)) or '1'
            if k <= n and n <= 20:
                results['arrangement_steps'] = ' × '.join(str(i) for i in range(n, n - k, -1)) or '1'

            AnalysisHistory.objects.create(
                user=request.user,
                analysis_type='combinatorics',
                title=f'Combinatoire : n={n}, k={k}',
                parameters={'n': n, 'k': k},
                results={k2: str(v2) for k2, v2 in results.items()},
            )
        except ValueError as e:
            messages.error(request, f'Saisie non valide : {e}')

    return render(request, 'analysis/combinatorics.html', {
        'active_page': 'combinatorics',
        'results': results,
        'n_val': n_val,
        'k_val': k_val,
    })


# ─── Pandas Lab ───────────────────────────────────────────

@login_required
def pandas_lab(request, file_id):
    uploaded = get_object_or_404(UploadedFile, pk=file_id, user=request.user)
    try:
        df = _load_file(uploaded)
    except Exception as e:
        messages.error(request, f'Erreur de lecture du fichier : {e}')
        return redirect('pandas_select')

    all_cols = list(df.columns)
    numeric_cols = list(df.select_dtypes(include='number').columns)
    result_html = None
    operation = ''
    charts = []

    if request.method == 'POST':
        operation = request.POST.get('operation', '')
        try:
            if operation == 'describe':
                desc = df.describe(include='all').round(4)
                result_html = desc.rename(index=libelle).to_html(classes='data-table table')

            elif operation == 'info':
                info_data = []
                for col in df.columns:
                    info_data.append({
                        'Colonne': col,
                        'Type': str(df[col].dtype),
                        'Non vides': int(df[col].notna().sum()),
                        'Vides': int(df[col].isna().sum()),
                        'Valeurs distinctes': int(df[col].nunique()),
                    })
                result_html = pd.DataFrame(info_data).to_html(classes='data-table table', index=False)

            elif operation == 'head':
                n = int(request.POST.get('n_rows', 10))
                result_html = df.head(n).to_html(classes='data-table table', index=False, na_rep='NaN')

            elif operation == 'tail':
                n = int(request.POST.get('n_rows', 10))
                result_html = df.tail(n).to_html(classes='data-table table', index=False, na_rep='NaN')

            elif operation == 'select_columns':
                cols = request.POST.getlist('sel_columns')
                if cols:
                    result_html = df[cols].head(100).to_html(classes='data-table table', index=False, na_rep='NaN')

            elif operation == 'filter':
                col = request.POST.get('filter_column', '')
                op = request.POST.get('filter_op', '==')
                val = request.POST.get('filter_value', '')
                if col in df.columns:
                    try:
                        val_cast = float(val) if df[col].dtype in ['int64', 'float64'] else val
                    except ValueError:
                        val_cast = val
                    ops = {'==': 'eq', '!=': 'ne', '>': 'gt', '<': 'lt', '>=': 'ge', '<=': 'le'}
                    filtered = df[getattr(df[col], ops.get(op, 'eq'))(val_cast)]
                    result_html = filtered.head(100).to_html(classes='data-table table', index=False, na_rep='NaN')
                    messages.info(request, f'{len(filtered)} ligne(s) correspondent au filtre.')

            elif operation == 'sort':
                col = request.POST.get('sort_column', '')
                order = request.POST.get('sort_order', 'asc')
                if col in df.columns:
                    sorted_df = df.sort_values(col, ascending=(order == 'asc'))
                    result_html = sorted_df.head(100).to_html(classes='data-table table', index=False, na_rep='NaN')

            elif operation == 'groupby':
                group_col = request.POST.get('group_column', '')
                agg_col = request.POST.get('agg_column', '')
                agg_func = request.POST.get('agg_func', 'mean')
                if group_col in df.columns and agg_col in df.columns:
                    grouped = df.groupby(group_col)[agg_col].agg(agg_func).reset_index()
                    grouped.columns = [group_col, f'{libelle(agg_func)} ({agg_col})']
                    result_html = grouped.to_html(classes='data-table table', index=False)

            elif operation == 'duplicates':
                dups = df[df.duplicated(keep=False)]
                result_html = dups.head(100).to_html(classes='data-table table', index=False, na_rep='NaN')
                messages.info(request, f'{len(dups)} lignes en double trouvées ({df.duplicated().sum()} doublons exacts).')

            elif operation == 'missing':
                missing = df.isnull().sum()
                pct = (missing / len(df) * 100).round(2)
                miss_df = pd.DataFrame({'Colonne': missing.index, 'Manquantes': missing.values, 'Pourcentage': pct.values})
                result_html = miss_df.to_html(classes='data-table table', index=False)
                # Chart
                cols_with_missing = miss_df[miss_df['Manquantes'] > 0]
                if not cols_with_missing.empty:
                    charts.append({
                        'id': 'missing_chart',
                        'data': json.dumps([{
                            'x': cols_with_missing['Colonne'].tolist(),
                            'y': cols_with_missing['Manquantes'].tolist(),
                            'type': 'bar',
                            'marker': {'color': 'rgba(239, 68, 68, 0.7)'},
                        }], cls=NpEncoder),
                        'layout': json.dumps({'title': 'Valeurs manquantes par colonne', 'yaxis': {'title': 'Effectif'}}),
                    })

            elif operation == 'value_counts':
                col = request.POST.get('vc_column', '')
                if col in df.columns:
                    vc = df[col].value_counts().head(30)
                    result_html = vc.rename_axis(col).reset_index(name='Effectif').to_html(classes='data-table table', index=False)

            elif operation == 'export_csv':
                from django.http import HttpResponse
                response = HttpResponse(content_type='text/csv')
                response['Content-Disposition'] = f'attachment; filename="{uploaded.name.rsplit(".", 1)[0]}_export.csv"'
                df.to_csv(response, index=False)
                return response

            elif operation == 'export_excel':
                from django.http import HttpResponse
                import io
                output = io.BytesIO()
                df.to_excel(output, index=False, engine='openpyxl')
                output.seek(0)
                response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                response['Content-Disposition'] = f'attachment; filename="{uploaded.name.rsplit(".", 1)[0]}_export.xlsx"'
                return response

            if operation not in ('export_csv', 'export_excel'):
                AnalysisHistory.objects.create(
                    user=request.user,
                    file=uploaded, analysis_type='pandas',
                    title=f'Pandas : {libelle(operation)} — {uploaded.name}',
                    parameters={'operation': operation},
                    results={'operation': operation, 'file': uploaded.name},
                )

        except Exception as e:
            messages.error(request, f"Erreur pendant l'opération : {e}")

    preview_html = df.head(10).to_html(classes='data-table table', index=False, na_rep='NaN')

    operations_list = [
        ('describe', 'Résumé statistique', 'chart-bar'),
        ('info', 'Informations', 'info-circle'),
        ('head', 'Premières lignes', 'arrow-up'),
        ('tail', 'Dernières lignes', 'arrow-down'),
        ('select_columns', 'Choisir des colonnes', 'columns'),
        ('filter', 'Filtrer', 'filter'),
        ('sort', 'Trier', 'sort'),
        ('groupby', 'Regrouper', 'object-group'),
        ('duplicates', 'Doublons', 'clone'),
        ('missing', 'Valeurs manquantes', 'search'),
        ('value_counts', 'Compter les valeurs', 'list-ol'),
    ]

    return render(request, 'analysis/pandas_lab.html', {
        'active_page': 'pandas',
        'uploaded': uploaded,
        'all_cols': all_cols,
        'numeric_cols': numeric_cols,
        'result_html': result_html,
        'preview_html': preview_html,
        'operation': operation,
        'charts': charts,
        'total_rows': len(df),
        'total_cols': len(df.columns),
        'operations_list': operations_list,
    })


# ─── SciPy Lab ───────────────────────────────────────────

@login_required
def scipy_lab(request, file_id):
    uploaded = get_object_or_404(UploadedFile, pk=file_id, user=request.user)
    try:
        df = _load_file(uploaded)
    except Exception as e:
        messages.error(request, f'Erreur de lecture du fichier : {e}')
        return redirect('scipy_select')

    numeric_cols = list(df.select_dtypes(include='number').columns)
    all_cols = list(df.columns)
    results = {}
    charts = []
    expected_html = None
    test_type = ''

    if request.method == 'POST':
        test_type = request.POST.get('test_type', '')
        try:
            if test_type == 'shapiro':
                col = request.POST.get('shapiro_col', '')
                if col in df.columns:
                    data = df[col].dropna().values.astype(float)
                    if len(data) > 5000:
                        data = data[:5000]
                    stat, p = sp_stats.shapiro(data)
                    results = {
                        'test': 'Test de normalité de Shapiro-Wilk',
                        'column': col, 'n': len(data),
                        'statistic': round(float(stat), 6), 'p_value': float(p),
                        'alpha': 0.05,
                        'reject_h0': p < 0.05,
                        'interpretation': 'Les données ne suivent PAS une loi normale (H₀ rejetée).' if p < 0.05 else "Les données sont compatibles avec une loi normale (H₀ non rejetée).",
                        'h0': 'Les données suivent une loi normale.',
                        'h1': 'Les données ne suivent PAS une loi normale.',
                    }
                    # QQ-like histogram with normal overlay
                    charts.append({
                        'id': 'shapiro_chart',
                        'data': json.dumps([
                            {'x': data.tolist(), 'type': 'histogram', 'histnorm': 'probability density', 'name': 'Données', 'opacity': 0.7},
                        ], cls=NpEncoder),
                        'layout': json.dumps({'title': f'Distribution de {col}', 'xaxis': {'title': col}, 'yaxis': {'title': 'Densité'}}),
                    })

            elif test_type == 'ttest':
                col1 = request.POST.get('ttest_col1', '')
                col2 = request.POST.get('ttest_col2', '')
                if col1 in df.columns and col2 in df.columns:
                    d1 = df[col1].dropna().values.astype(float)
                    d2 = df[col2].dropna().values.astype(float)
                    stat, p = sp_stats.ttest_ind(d1, d2)
                    results = {
                        'test': 'Test t de Student (échantillons indépendants)',
                        'col1': col1, 'col2': col2,
                        'mean1': round(float(d1.mean()), 6), 'mean2': round(float(d2.mean()), 6),
                        'statistic': round(float(stat), 6), 'p_value': float(p),
                        'alpha': 0.05,
                        'reject_h0': p < 0.05,
                        'interpretation': 'Différence significative entre les moyennes (H₀ rejetée).' if p < 0.05 else 'Pas de différence significative entre les moyennes (H₀ non rejetée).',
                        'h0': 'Les moyennes des deux populations sont égales (μ1 = μ2).',
                        'h1': 'Les moyennes des deux populations sont différentes (μ1 ≠ μ2).',
                    }
                    charts.append({
                        'id': 'ttest_chart',
                        'data': json.dumps([
                            {'y': d1.tolist(), 'type': 'box', 'name': col1},
                            {'y': d2.tolist(), 'type': 'box', 'name': col2},
                        ], cls=NpEncoder),
                        'layout': json.dumps({'title': f'Test t : {col1} et {col2}', 'yaxis': {'title': 'Valeur'}}),
                    })

            elif test_type == 'anova':
                anova_cols = request.POST.getlist('anova_cols')
                if len(anova_cols) >= 2:
                    groups = [df[c].dropna().values.astype(float) for c in anova_cols if c in df.columns]
                    if len(groups) >= 2:
                        stat, p = sp_stats.f_oneway(*groups)
                        results = {
                            'test': 'ANOVA à un facteur',
                            'groups': anova_cols,
                            'statistic': round(float(stat), 6), 'p_value': float(p),
                            'alpha': 0.05,
                            'reject_h0': p < 0.05,
                            'interpretation': 'Différence significative entre les moyennes des groupes (H₀ rejetée).' if p < 0.05 else 'Pas de différence significative entre les moyennes des groupes (H₀ non rejetée).',
                            'h0': 'Les moyennes de tous les groupes sont égales.',
                            'h1': 'Au moins une moyenne de groupe est différente.',
                        }
                        box_traces = [{'y': g.tolist(), 'type': 'box', 'name': c} for g, c in zip(groups, anova_cols)]
                        charts.append({
                            'id': 'anova_chart',
                            'data': json.dumps(box_traces, cls=NpEncoder),
                            'layout': json.dumps({'title': 'ANOVA — Comparaison des groupes'}),
                        })

            elif test_type == 'pearson':
                col1 = request.POST.get('pearson_col1', '')
                col2 = request.POST.get('pearson_col2', '')
                if col1 in df.columns and col2 in df.columns:
                    d1, d2 = _paired_values(df, col1, col2)
                    r, p = sp_stats.pearsonr(d1, d2)
                    strength = 'forte' if abs(r) > 0.7 else 'modérée' if abs(r) > 0.4 else 'faible'
                    direction = 'positive' if r > 0 else 'négative'
                    results = {
                        'test': 'Corrélation de Pearson',
                        'col1': col1, 'col2': col2,
                        'r_value': round(float(r), 6), 'p_value': float(p),
                        'alpha': 0.05,
                        'reject_h0': p < 0.05,
                        'interpretation': f'Corrélation {direction} {strength} (r = {r:.4f}). {"Statistiquement significative." if p < 0.05 else "Non significative statistiquement."}',
                        'h0': 'Aucune corrélation linéaire entre les variables (ρ = 0).',
                        'h1': 'Il existe une corrélation linéaire entre les variables (ρ ≠ 0).',
                    }
                    charts.append({
                        'id': 'pearson_chart',
                        'data': json.dumps([{'x': d1.tolist(), 'y': d2.tolist(), 'type': 'scatter', 'mode': 'markers', 'name': 'Données'}], cls=NpEncoder),
                        'layout': json.dumps({'title': f'Pearson : {col1} et {col2}', 'xaxis': {'title': col1}, 'yaxis': {'title': col2}}),
                    })

            elif test_type == 'spearman':
                col1 = request.POST.get('spearman_col1', '')
                col2 = request.POST.get('spearman_col2', '')
                if col1 in df.columns and col2 in df.columns:
                    d1, d2 = _paired_values(df, col1, col2)
                    rho, p = sp_stats.spearmanr(d1, d2)
                    results = {
                        'test': 'Corrélation des rangs de Spearman',
                        'col1': col1, 'col2': col2,
                        'rho': round(float(rho), 6), 'p_value': float(p),
                        'alpha': 0.05,
                        'reject_h0': p < 0.05,
                        'interpretation': f'ρ de Spearman = {rho:.4f}. {"Relation monotone statistiquement significative." if p < 0.05 else "Pas de relation monotone significative."}',
                        'h0': 'Aucune relation monotone entre les variables.',
                        'h1': 'Il existe une relation monotone entre les variables.',
                    }

            elif test_type == 'chi2':
                col1 = request.POST.get('chi2_col1', '')
                col2 = request.POST.get('chi2_col2', '')
                if col1 in df.columns and col2 in df.columns:
                    ct = pd.crosstab(df[col1], df[col2])
                    # correction=False: same formula as the course, also for 2×2 tables
                    chi2, p, dof, expected = sp_stats.chi2_contingency(ct, correction=False)
                    expected_html = pd.DataFrame(expected, index=ct.index, columns=ct.columns).round(2).to_html(classes='data-table table')
                    results = {
                        'test': "Test d'indépendance du khi-deux",
                        'col1': col1, 'col2': col2,
                        'chi2': round(float(chi2), 6), 'p_value': float(p),
                        'dof': int(dof), 'alpha': 0.05,
                        'reject_h0': p < 0.05,
                        'interpretation': 'Les variables sont liées (H₀ rejetée).' if p < 0.05 else "Rien ne prouve l'existence d'un lien entre les variables (H₀ non rejetée).",
                        'h0': f'{col1} et {col2} sont indépendantes.',
                        'h1': f'{col1} et {col2} sont dépendantes.',
                        'min_expected': round(float(expected.min()), 2),
                        'expected_ok': bool(expected.min() >= 5),
                    }

            if results:
                save_res = {}
                for k, v in results.items():
                    try:
                        json.dumps(v)
                        save_res[k] = v
                    except (TypeError, ValueError):
                        save_res[k] = str(v)
                AnalysisHistory.objects.create(
                    user=request.user,
                    file=uploaded, analysis_type='scipy',
                    title=f'SciPy : {libelle(test_type)} — {uploaded.name}',
                    parameters={'test_type': test_type},
                    results=save_res,
                )
                messages.success(request, 'Test terminé avec succès.')

        except Exception as e:
            messages.error(request, f'Erreur pendant le test : {e}')

    return render(request, 'analysis/scipy_lab.html', {
        'active_page': 'scipy',
        'uploaded': uploaded,
        'numeric_cols': numeric_cols,
        'all_cols': all_cols,
        'results': results,
        'charts': charts,
        'test_type': test_type,
        'expected_html': expected_html,
    })

