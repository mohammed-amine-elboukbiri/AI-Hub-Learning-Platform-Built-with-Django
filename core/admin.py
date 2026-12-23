import csv
import json

from django.contrib import admin
from django.http import HttpResponse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .libelles import lignes
from .models import AnalysisHistory, DatasetColumn, UploadedFile

admin.site.site_header = 'Administration AI Hub'
admin.site.site_title = 'AI Hub'
admin.site.index_title = 'Gestion des données'

APERCU_LIGNES = 10


def _cellule(value):
    """Text for a CSV cell. A leading quote stops Excel from running user text as a formula."""
    text = '' if value is None else str(value)
    return f"'{text}" if text.startswith(('=', '+', '-', '@', '\t', '\r')) else text


def _reponse_csv(filename, headers, rows):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write('\ufeff')  # lets Excel recognise the accents
    writer = csv.writer(response, delimiter=';')  # separator of the French version of Excel
    writer.writerow(headers)
    writer.writerows([_cellule(v) for v in row] for row in rows)
    return response


class DatasetColumnInline(admin.TabularInline):
    model = DatasetColumn
    fields = readonly_fields = ['position', 'name', 'dtype', 'missing']
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'rows', 'columns', 'taille', 'uploaded_at']
    list_filter = ['uploaded_at', ('user', admin.RelatedOnlyFieldListFilter)]
    list_select_related = ['user']
    search_fields = ['name', 'user__username', 'user__email', 'dataset_columns__name']
    date_hierarchy = 'uploaded_at'
    fields = ['name', 'user', 'file', ('rows', 'columns', 'taille'), 'uploaded_at', 'apercu']
    readonly_fields = ['file', 'rows', 'columns', 'taille', 'uploaded_at', 'apercu']
    inlines = [DatasetColumnInline]
    actions = ['exporter_csv']

    def has_add_permission(self, request):
        return False  # files are imported from the application, which reads their columns

    @admin.display(description='taille', ordering='file_size')
    def taille(self, obj):
        return obj.file_size_display

    @admin.display(description=f'aperçu ({APERCU_LIGNES} premières lignes)')
    def apercu(self, obj):
        try:
            df = obj.read(nrows=APERCU_LIGNES)
        except Exception:
            return 'Fichier introuvable ou illisible.'
        # to_html escapes the content of the cells
        return format_html('<div style="overflow-x: auto; max-width: 70vw;">{}</div>',
                           mark_safe(df.to_html(index=False, na_rep='—', border=0)))

    @admin.action(description='Exporter la sélection en CSV', permissions=['view'])
    def exporter_csv(self, request, queryset):
        return _reponse_csv(
            'jeux_de_donnees.csv',
            ['Nom', 'Propriétaire', 'Lignes', 'Colonnes', 'Taille (octets)', 'Importé le', 'Noms des colonnes'],
            ([f.name, f.user, f.rows, f.columns, f.file_size, f'{f.uploaded_at:%d/%m/%Y %H:%M}',
              ', '.join(c.name for c in f.dataset_columns.all())]
             for f in queryset.select_related('user').prefetch_related('dataset_columns')))


@admin.register(AnalysisHistory)
class AnalysisHistoryAdmin(admin.ModelAdmin):
    list_display = ['title', 'analysis_type', 'user', 'file', 'created_at']
    list_filter = ['analysis_type', 'created_at', ('user', admin.RelatedOnlyFieldListFilter)]
    list_select_related = ['user', 'file']
    search_fields = ['title', 'user__username', 'user__email', 'file__name']
    date_hierarchy = 'created_at'
    fields = ['title', 'user', 'analysis_type', 'file', 'created_at', 'parametres', 'resultats', 'chart_image']
    readonly_fields = ['analysis_type', 'file', 'created_at', 'parametres', 'resultats', 'chart_image']
    actions = ['exporter_csv']

    def has_add_permission(self, request):
        return False  # analyses are created by the application

    @staticmethod
    def _tableau(donnees):
        rows = [format_html('<tr><th>{}</th><td>{}</td></tr>', k, v) for k, v in lignes(donnees)]
        return format_html('<table>{}</table>', mark_safe(''.join(rows))) if rows else '—'

    @admin.display(description='paramètres')
    def parametres(self, obj):
        return self._tableau(obj.parameters)

    @admin.display(description='résultats')
    def resultats(self, obj):
        return self._tableau(obj.results)

    @admin.action(description='Exporter la sélection en CSV', permissions=['view'])
    def exporter_csv(self, request, queryset):
        return _reponse_csv(
            'analyses.csv', ['Titre', 'Type', 'Propriétaire', 'Fichier', 'Créée le', 'Résultats'],
            ([a.title, a.get_analysis_type_display(), a.user, a.file.name if a.file else '',
              f'{a.created_at:%d/%m/%Y %H:%M}', json.dumps(dict(lignes(a.results)), ensure_ascii=False)]
             for a in queryset.select_related('user', 'file')))
