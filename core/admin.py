from django.contrib import admin
from .models import UploadedFile, AnalysisHistory


@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ['name', 'rows', 'columns', 'file_size_display', 'uploaded_at']
    list_filter = ['uploaded_at']
    search_fields = ['name']


@admin.register(AnalysisHistory)
class AnalysisHistoryAdmin(admin.ModelAdmin):
    list_display = ['title', 'analysis_type', 'file', 'created_at']
    list_filter = ['analysis_type', 'created_at']
    search_fields = ['title']

