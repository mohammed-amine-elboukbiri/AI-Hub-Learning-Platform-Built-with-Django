import json
import time
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.conf import settings
from core.libelles import libelle
from core.models import UploadedFile, AnalysisHistory


class NpEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


def _load_file(uploaded):
    ext = uploaded.name.rsplit('.', 1)[-1].lower()
    if ext == 'csv':
        return pd.read_csv(uploaded.file.path)
    return pd.read_excel(uploaded.file.path)


@login_required
def viz_select(request):
    return render(request, 'visualization/select_file.html', {
        'files': UploadedFile.objects.filter(user=request.user),
        'active_page': 'visualization',
    })


@login_required
def visualization_lab(request, file_id):
    uploaded = get_object_or_404(UploadedFile, pk=file_id, user=request.user)
    try:
        df = _load_file(uploaded)
    except Exception as e:
        messages.error(request, f'Erreur de lecture du fichier : {e}')
        return redirect('viz_select')

    numeric_cols = list(df.select_dtypes(include='number').columns)
    all_cols = list(df.columns)
    chart_data = None
    chart_layout = None
    chart_image_url = None
    chart_type = ''

    if request.method == 'POST':
        chart_type = request.POST.get('chart_type', 'histogram')
        x_col = request.POST.get('x_column', '')
        y_col = request.POST.get('y_column', '')
        title = request.POST.get('chart_title', '') or libelle(chart_type)
        x_label = request.POST.get('x_label', '') or x_col
        y_label = request.POST.get('y_label', '') or y_col

        try:
            traces = []
            layout = {'title': title}

            if chart_type == 'histogram' and x_col in df.columns:
                data = df[x_col].dropna().tolist()
                traces = [{'x': data, 'type': 'histogram', 'name': x_col,
                           'marker': {'color': 'rgba(79,70,229,0.7)', 'line': {'color': 'rgba(79,70,229,1)', 'width': 1}}}]
                layout.update({'xaxis': {'title': x_label}, 'yaxis': {'title': 'Effectif'}})

            elif chart_type == 'bar' and x_col in df.columns:
                vc = df[x_col].value_counts().head(30)
                traces = [{'x': vc.index.astype(str).tolist(), 'y': vc.values.tolist(), 'type': 'bar',
                           'marker': {'color': 'rgba(79,70,229,0.7)'}}]
                layout.update({'xaxis': {'title': x_label}, 'yaxis': {'title': 'Effectif'}})

            elif chart_type == 'box':
                cols = request.POST.getlist('box_columns') or ([x_col] if x_col else numeric_cols[:5])
                for c in cols:
                    if c in df.columns:
                        traces.append({'y': df[c].dropna().tolist(), 'type': 'box', 'name': c, 'boxpoints': 'outliers'})

            elif chart_type == 'violin':
                cols = request.POST.getlist('box_columns') or ([x_col] if x_col else numeric_cols[:5])
                for c in cols:
                    if c in df.columns:
                        traces.append({'y': df[c].dropna().tolist(), 'type': 'violin', 'name': c, 'box': {'visible': True}, 'meanline': {'visible': True}})

            elif chart_type == 'scatter' and x_col in df.columns and y_col in df.columns:
                # Keep only the rows where both values are present, so the points stay aligned
                pairs = df[[x_col, y_col]].dropna()
                traces = [{'x': pairs.iloc[:, 0].tolist(), 'y': pairs.iloc[:, 1].tolist(),
                           'type': 'scatter', 'mode': 'markers', 'name': f'{y_col} en fonction de {x_col}',
                           'marker': {'size': 8, 'opacity': 0.7}}]
                layout.update({'xaxis': {'title': x_label}, 'yaxis': {'title': y_label}})

            elif chart_type == 'line' and x_col in df.columns:
                y_data = df[x_col].dropna().tolist()
                traces = [{'y': y_data, 'type': 'scatter', 'mode': 'lines+markers', 'name': x_col}]
                layout.update({'xaxis': {'title': 'Indice'}, 'yaxis': {'title': x_label}})

            elif chart_type == 'heatmap':
                corr = df[numeric_cols].corr().round(3) if numeric_cols else pd.DataFrame()
                if not corr.empty:
                    traces = [{'z': corr.values.tolist(), 'x': corr.columns.tolist(), 'y': corr.index.tolist(),
                               'type': 'heatmap', 'colorscale': 'RdBu', 'zmin': -1, 'zmax': 1,
                               'text': corr.values.round(2).tolist(), 'texttemplate': '%{text}'}]
                    layout.update({'height': 550})

            elif chart_type == 'pie' and x_col in df.columns:
                vc = df[x_col].value_counts().head(15)
                traces = [{'labels': vc.index.astype(str).tolist(), 'values': vc.values.tolist(), 'type': 'pie',
                           'hole': 0.3}]

            elif chart_type == 'distribution' and x_col in df.columns:
                data = df[x_col].dropna().tolist()
                traces = [{'x': data, 'type': 'histogram', 'histnorm': 'probability density',
                           'name': x_col, 'opacity': 0.7}]
                layout.update({'xaxis': {'title': x_label}, 'yaxis': {'title': 'Densité'}})

            elif chart_type == 'countplot' and x_col in df.columns:
                vc = df[x_col].value_counts().head(20)
                traces = [{'x': vc.index.astype(str).tolist(), 'y': vc.values.tolist(), 'type': 'bar',
                           'marker': {'color': 'rgba(16,185,129,0.7)'}}]
                layout.update({'xaxis': {'title': x_label, 'tickangle': -45}, 'yaxis': {'title': 'Effectif'}})

            elif chart_type == 'correlation_matrix':
                corr = df[numeric_cols].corr().round(3) if numeric_cols else pd.DataFrame()
                if not corr.empty:
                    traces = [{'z': corr.values.tolist(), 'x': corr.columns.tolist(), 'y': corr.index.tolist(),
                               'type': 'heatmap', 'colorscale': 'Viridis',
                               'text': corr.values.round(2).tolist(), 'texttemplate': '%{text}'}]
                    layout.update({'height': 550})

            if traces:
                chart_data = json.dumps(traces, cls=NpEncoder)
                chart_layout = json.dumps(layout, cls=NpEncoder)

                # Generate seaborn chart for download
                try:
                    fig, ax = plt.subplots(figsize=(10, 6))
                    sns.set_theme(style='whitegrid')
                    if chart_type == 'histogram' and x_col in df.columns:
                        sns.histplot(data=df, x=x_col, kde=True, ax=ax, color='#4f46e5')
                    elif chart_type == 'box':
                        cols = request.POST.getlist('box_columns') or ([x_col] if x_col else numeric_cols[:5])
                        valid_cols = [c for c in cols if c in df.columns]
                        if valid_cols:
                            sns.boxplot(data=df[valid_cols], ax=ax)
                    elif chart_type == 'violin':
                        cols = request.POST.getlist('box_columns') or ([x_col] if x_col else numeric_cols[:5])
                        valid_cols = [c for c in cols if c in df.columns]
                        if valid_cols:
                            sns.violinplot(data=df[valid_cols], ax=ax)
                    elif chart_type == 'scatter' and x_col in df.columns and y_col in df.columns:
                        sns.scatterplot(data=df, x=x_col, y=y_col, ax=ax, color='#4f46e5', alpha=0.7)
                    elif chart_type == 'heatmap' or chart_type == 'correlation_matrix':
                        sns.heatmap(df[numeric_cols].corr(), annot=True, cmap='RdBu_r', center=0, ax=ax, fmt='.2f')
                    elif chart_type == 'line' and x_col in df.columns:
                        ax.plot(df[x_col].dropna().values, color='#4f46e5', linewidth=2)
                        ax.set_ylabel(x_col)
                    elif chart_type == 'bar' and x_col in df.columns:
                        vc = df[x_col].value_counts().head(20)
                        vc.plot.bar(ax=ax, color='#4f46e5')
                    elif chart_type == 'pie' and x_col in df.columns:
                        plt.close(fig)
                        fig, ax = plt.subplots(figsize=(8, 8))
                        vc = df[x_col].value_counts().head(15)
                        ax.pie(vc.values, labels=vc.index.astype(str), autopct='%1.1f%%')
                    elif chart_type == 'countplot' and x_col in df.columns:
                        sns.countplot(data=df, x=x_col, ax=ax, order=df[x_col].value_counts().head(20).index)
                        plt.xticks(rotation=45, ha='right')
                    else:
                        sns.histplot(data=df, x=x_col if x_col in df.columns else numeric_cols[0], kde=True, ax=ax)

                    ax.set_title(title)
                    # Seaborn names these axes in English
                    if ax.get_ylabel() in ('Count', 'count', 'Density'):
                        ax.set_ylabel('Densité' if ax.get_ylabel() == 'Density' else 'Effectif')
                    chart_dir = os.path.join(settings.MEDIA_ROOT, 'exports', 'charts')
                    os.makedirs(chart_dir, exist_ok=True)
                    fname = f'chart_{file_id}_{int(time.time())}.png'
                    full_path = os.path.join(chart_dir, fname)
                    fig.savefig(full_path, dpi=150, bbox_inches='tight', facecolor='white')
                    plt.close(fig)
                    chart_image_url = f'{settings.MEDIA_URL}exports/charts/{fname}'

                    # Save to history
                    history = AnalysisHistory.objects.create(
                        user=request.user,
                        file=uploaded, analysis_type='visualization',
                        title=f'{libelle(chart_type)} — {uploaded.name}',
                        parameters={'chart_type': chart_type, 'x_col': x_col, 'y_col': y_col},
                        results={'chart_type': chart_type, 'title': title},
                    )
                    history.chart_image.name = f'exports/charts/{fname}'
                    history.save()
                except Exception as chart_err:
                    plt.close('all')
                    # Non-critical: Plotly still works

                messages.success(request, 'Graphique généré avec succès.')
            else:
                messages.warning(request, 'Impossible de générer le graphique. Vérifiez les colonnes choisies.')

        except Exception as e:
            messages.error(request, f'Erreur lors de la génération du graphique : {e}')

    return render(request, 'visualization/charts.html', {
        'active_page': 'visualization',
        'uploaded': uploaded,
        'numeric_cols': numeric_cols,
        'all_cols': all_cols,
        'chart_data': chart_data,
        'chart_layout': chart_layout,
        'chart_image_url': chart_image_url,
        'chart_type': chart_type,
    })

