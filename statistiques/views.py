import json
import pandas as pd
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from . import calculs
from core.models import UploadedFile, AnalysisHistory


@login_required
def descriptive_stats(request):
    """Manual data entry for descriptive statistics (preserves original index logic)."""
    resultats = None
    chart_data = None
    chart_layout = None
    box_data = None
    box_layout = None
    saisie = ""

    files = UploadedFile.objects.filter(user=request.user)

    if request.method == "POST":
        saisie = request.POST.get("donnees", "")
        try:
            data = [float(x) for x in saisie.replace(",", " ").split()]
            if not data:
                raise ValueError
            resultats = calculs.all_descriptive(data)

            # Plotly histogram
            chart_data = json.dumps([{
                'x': data, 'type': 'histogram',
                'marker': {'color': 'rgba(79, 70, 229, 0.7)', 'line': {'color': 'rgba(79, 70, 229, 1)', 'width': 1}},
                'name': 'Distribution'
            }])
            chart_layout = json.dumps({
                'title': 'Distribution des données',
                'xaxis': {'title': 'Valeur'},
                'yaxis': {'title': 'Effectif'},
            })

            # Plotly box plot
            box_data = json.dumps([{
                'y': data, 'type': 'box', 'name': 'Données',
                'marker': {'color': 'rgba(79, 70, 229, 0.7)'},
                'boxpoints': 'outliers',
            }])
            box_layout = json.dumps({
                'title': 'Boîte à moustaches',
                'yaxis': {'title': 'Valeur'},
            })

            # Save to history
            AnalysisHistory.objects.create(
                user=request.user,
                analysis_type='descriptive',
                title=f'Statistiques descriptives, saisie manuelle ({len(data)} valeurs)',
                parameters={'input': saisie},
                results=resultats,
            )
        except ValueError:
            messages.error(request, "Entrez des nombres séparés par des espaces ou des virgules.")

    return render(request, "statistiques/index.html", {
        'active_page': 'descriptive',
        'resultats': resultats,
        'saisie': saisie,
        'files': files,
        'chart_data': chart_data,
        'chart_layout': chart_layout,
        'box_data': box_data,
        'box_layout': box_layout,
    })


@login_required
def descriptive_file(request, file_id):
    """Descriptive statistics from an uploaded file."""
    uploaded = get_object_or_404(UploadedFile, pk=file_id, user=request.user)
    try:
        ext = uploaded.name.rsplit('.', 1)[-1].lower()
        df = pd.read_csv(uploaded.file.path) if ext == 'csv' else pd.read_excel(uploaded.file.path)
    except Exception as e:
        messages.error(request, f'Erreur de lecture du fichier : {e}')
        return redirect('descriptive_stats')

    numeric_cols = list(df.select_dtypes(include='number').columns)
    all_cols = list(df.columns)

    results_by_col = {}
    charts = []
    selected_cols = []

    if request.method == 'POST':
        selected_cols = request.POST.getlist('columns')
        if not selected_cols:
            messages.warning(request, 'Choisissez au moins une colonne.')
        else:
            for col in selected_cols:
                if col in df.columns:
                    data = df[col].dropna().tolist()
                    if data:
                        stats = calculs.all_descriptive(data)
                        results_by_col[col] = stats
                        # Histogram
                        charts.append({
                            'id': f'hist_{col.replace(" ", "_")}',
                            'data': json.dumps([{
                                'x': data, 'type': 'histogram',
                                'marker': {'color': 'rgba(79, 70, 229, 0.7)'},
                                'name': col,
                            }]),
                            'layout': json.dumps({
                                'title': f'Distribution de {col}',
                                'xaxis': {'title': col}, 'yaxis': {'title': 'Effectif'},
                            }),
                        })

            # Combined box plot
            if results_by_col:
                box_traces = []
                for col in selected_cols:
                    if col in df.columns:
                        data = df[col].dropna().tolist()
                        if data:
                            box_traces.append({'y': data, 'type': 'box', 'name': col, 'boxpoints': 'outliers'})
                charts.append({
                    'id': 'combined_box',
                    'data': json.dumps(box_traces),
                    'layout': json.dumps({'title': 'Comparaison des boîtes à moustaches', 'yaxis': {'title': 'Valeur'}}),
                })

                # Save to history
                flat_results = {}
                for col, stats in results_by_col.items():
                    for k, v in stats.items():
                        flat_results[f'{col}__{k}'] = v
                AnalysisHistory.objects.create(
                    user=request.user,
                    file=uploaded,
                    analysis_type='descriptive',
                    title=f'Stats descriptives — {uploaded.name}',
                    parameters={'columns': selected_cols},
                    results=flat_results,
                )
                messages.success(request, f'Analyse terminée pour {len(selected_cols)} colonne(s).')

    return render(request, 'statistiques/descriptive_file.html', {
        'active_page': 'descriptive',
        'uploaded': uploaded,
        'numeric_cols': numeric_cols,
        'all_cols': all_cols,
        'results_by_col': results_by_col,
        'charts': charts,
        'selected_cols': selected_cols,
    })


@login_required
def importer(request):
    """Legacy redirect — now handled by core file_upload."""
    return redirect('file_upload')


@login_required
def analyse(request):
    """Legacy session-based analysis (backward compatible)."""
    colonnes = request.session.get("colonnes")
    if not colonnes:
        return redirect("file_upload")

    contexte = {
        "active_page": "descriptive",
        "nom_fichier": request.session.get("nom_fichier"),
        "noms_colonnes": list(colonnes.keys()),
        "n_defaut": len(next(iter(colonnes.values()))),
    }

    if request.method == "POST":
        type_analyse = request.POST.get("type")

        if type_analyse == "tendances":
            col = request.POST.get("colonne")
            data = colonnes.get(col)
            if data:
                contexte["colonne_choisie"] = col
                contexte["tendances"] = calculs.all_descriptive(data)

        elif type_analyse == "combinatoire":
            try:
                n = int(request.POST.get("n"))
                k = int(request.POST.get("k"))
                if n < 0 or k < 0 or k > n:
                    raise ValueError
                contexte["combinatoire"] = {
                    "n": n, "k": k,
                    "factorielle": calculs.factorielle(n),
                    "arrangements": calculs.arrangements(n, k),
                    "combinaisons": calculs.combinaisons(n, k),
                    "arrangements_rep": calculs.arrangements_repetition(n, k),
                }
            except (TypeError, ValueError):
                contexte["erreur"] = "Entrez deux entiers n et k avec 0 ≤ k ≤ n."

    return render(request, "statistiques/analyse.html", contexte)
