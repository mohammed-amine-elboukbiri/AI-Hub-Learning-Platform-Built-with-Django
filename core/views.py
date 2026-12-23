import json
import pandas as pd
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.views.decorators.http import require_POST
from core.libelles import lignes
from core.models import UploadedFile, AnalysisHistory
from core.forms import FileUploadForm


@login_required
def dashboard(request):
    total_files = UploadedFile.objects.filter(user=request.user).count()
    total_analyses = AnalysisHistory.objects.filter(user=request.user).count()
    recent_files = UploadedFile.objects.filter(user=request.user)[:5]
    recent_analyses = AnalysisHistory.objects.filter(user=request.user).select_related('file')[:5]
    return render(request, 'core/dashboard.html', {
        'active_page': 'dashboard',
        'total_files': total_files,
        'total_analyses': total_analyses,
        'recent_files': recent_files,
        'recent_analyses': recent_analyses,
    })


@login_required
def file_upload(request):
    if request.method == 'POST':
        form = FileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            f = form.cleaned_data['file']
            uploaded = None
            try:
                # Save file first
                uploaded = UploadedFile(user=request.user, name=f.name, file=f, file_size=f.size)
                uploaded.save()
                # Read with pandas to get metadata
                uploaded.save_metadata(uploaded.read())
                messages.success(request, f'Fichier « {f.name} » importé avec succès ({uploaded.rows} lignes × {uploaded.columns} colonnes).')
                return redirect('file_detail', file_id=uploaded.pk)
            except Exception:
                if uploaded and uploaded.pk:
                    uploaded.delete()
                messages.error(request, "Impossible de lire ce fichier. Vérifiez qu'il s'agit d'un fichier Excel ou CSV valide.")
    else:
        form = FileUploadForm()
    return render(request, 'core/file_upload.html', {
        'active_page': 'files',
        'form': form,
    })


@login_required
def file_list(request):
    files = UploadedFile.objects.filter(user=request.user)
    return render(request, 'core/file_list.html', {
        'active_page': 'files',
        'files': files,
    })


@login_required
def file_detail(request, file_id):
    uploaded = get_object_or_404(UploadedFile, pk=file_id, user=request.user)
    try:
        ext = uploaded.name.rsplit('.', 1)[-1].lower()
        if ext == 'csv':
            df = pd.read_csv(uploaded.file.path)
        else:
            df = pd.read_excel(uploaded.file.path)

        preview_html = df.head(50).to_html(classes='data-table table', index=False, na_rep='NaN')
        numeric_cols = df.select_dtypes(include='number')
        col_stats = {}
        if not numeric_cols.empty:
            desc = numeric_cols.describe().round(4)
            col_stats = desc.to_dict()

        missing = df.isnull().sum().to_dict()
        duplicates = int(df.duplicated().sum())
    except Exception as e:
        preview_html = None
        col_stats = {}
        missing = {}
        duplicates = 0
        messages.error(request, f'Erreur de lecture du fichier : {e}')

    return render(request, 'core/file_detail.html', {
        'active_page': 'files',
        'uploaded': uploaded,
        'preview_html': preview_html,
        'col_stats': col_stats,
        'missing': missing,
        'duplicates': duplicates,
    })


@login_required
@require_POST
def file_delete(request, file_id):
    uploaded = get_object_or_404(UploadedFile, pk=file_id, user=request.user)
    name = uploaded.name
    try:
        uploaded.file.delete(save=False)
    except Exception:
        pass
    uploaded.delete()
    messages.success(request, f'Fichier « {name} » supprimé.')
    return redirect('file_list')


@login_required
def history(request):
    type_filter = request.GET.get('type', '')
    qs = AnalysisHistory.objects.filter(user=request.user).select_related('file')
    if type_filter:
        qs = qs.filter(analysis_type=type_filter)
    return render(request, 'core/history.html', {
        'active_page': 'history',
        'analyses': qs,
        'type_filter': type_filter,
        'analysis_types': AnalysisHistory.ANALYSIS_TYPES,
    })


@login_required
def history_detail(request, pk):
    analysis = get_object_or_404(AnalysisHistory.objects.select_related('file'), pk=pk, user=request.user)
    return render(request, 'core/history_detail.html', {
        'active_page': 'history',
        'analysis': analysis,
    })


@login_required
@require_POST
def history_delete(request, pk):
    analysis = get_object_or_404(AnalysisHistory, pk=pk, user=request.user)
    title = analysis.title
    analysis.delete()
    messages.success(request, f'Analyse « {title} » supprimée.')
    return redirect('history')


@login_required
def export_results(request, export_type, pk):
    from django.http import HttpResponse
    import xlsxwriter
    import io

    analysis = get_object_or_404(AnalysisHistory, pk=pk, user=request.user)
    results = lignes(analysis.results)

    if export_type == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="analysis_{pk}.csv"'
        import csv
        writer = csv.writer(response)
        writer.writerow(['Mesure', 'Valeur'])
        for key, val in results:
            writer.writerow([key, val])
        return response

    elif export_type == 'excel':
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = workbook.add_worksheet('Résultats')
        bold = workbook.add_format({'bold': True})
        ws.write(0, 0, 'Analyse', bold)
        ws.write(0, 1, analysis.title, bold)
        ws.write(1, 0, 'Type', bold)
        ws.write(1, 1, analysis.get_analysis_type_display())
        ws.write(2, 0, 'Date', bold)
        ws.write(2, 1, str(analysis.created_at))
        ws.write(4, 0, 'Mesure', bold)
        ws.write(4, 1, 'Valeur', bold)
        row = 5
        for key, val in results:
            ws.write(row, 0, str(key))
            ws.write(row, 1, str(val))
            row += 1
        workbook.close()
        output.seek(0)
        response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = f'attachment; filename="analysis_{pk}.xlsx"'
        return response

    elif export_type == 'pdf':
        import os
        from xml.sax.saxutils import escape
        import matplotlib
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4)
        # Helvetica has no Greek letters or subscripts (α, χ², H₀): use the DejaVu fonts shipped with matplotlib
        fonts = os.path.join(matplotlib.get_data_path(), 'fonts', 'ttf')
        for font in ('DejaVuSans', 'DejaVuSans-Bold'):
            pdfmetrics.registerFont(TTFont(font, os.path.join(fonts, f'{font}.ttf')))
        pdfmetrics.registerFontFamily('DejaVuSans', normal='DejaVuSans', bold='DejaVuSans-Bold')
        styles = getSampleStyleSheet()
        styles['Title'].fontName = 'DejaVuSans-Bold'
        styles['Normal'].fontName = 'DejaVuSans'
        elements = []
        elements.append(Paragraph("AI Hub — Rapport d'analyse", styles['Title']))
        elements.append(Spacer(1, 12))
        elements.append(Paragraph(f"<b>Titre :</b> {escape(analysis.title)}", styles['Normal']))
        elements.append(Paragraph(f"<b>Type :</b> {analysis.get_analysis_type_display()}", styles['Normal']))
        elements.append(Paragraph(f"<b>Date :</b> {analysis.created_at:%d/%m/%Y %H:%M}", styles['Normal']))
        if analysis.file:
            elements.append(Paragraph(f"<b>Fichier :</b> {escape(analysis.file.name)}", styles['Normal']))
        elements.append(Spacer(1, 20))

        data = [['Mesure', 'Valeur']]
        for key, val in results:
            data.append([Paragraph(escape(str(key)), styles['Normal']), Paragraph(escape(str(val)), styles['Normal'])])
        if len(data) > 1:
            t = Table(data, colWidths=[200, 250])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4f46e5')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'DejaVuSans-Bold'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4f8')]),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ]))
            elements.append(t)

        doc.build(elements)
        buf.seek(0)
        response = HttpResponse(buf.read(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="analysis_{pk}.pdf"'
        return response

    messages.error(request, "Type d'export non valide.")
    return redirect('history_detail', pk=pk)


@login_required
def media(request, path):
    """Serve an uploaded file or a chart to its owner (and to the staff allowed to see it in the admin)."""
    for model, field in ((UploadedFile, 'file'), (AnalysisHistory, 'chart_image')):
        found = model.objects.filter(**{field: path})
        if not request.user.has_perm(f'core.view_{model._meta.model_name}'):
            found = found.filter(user=request.user)
        obj = found.first()
        if obj:
            try:
                return FileResponse(getattr(obj, field).open(), as_attachment=model is UploadedFile)
            except FileNotFoundError:
                break
    raise Http404
