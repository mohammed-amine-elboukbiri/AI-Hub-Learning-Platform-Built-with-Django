from django.db import models


class UploadedFile(models.Model):
    """Tracks uploaded data files for analysis."""
    name = models.CharField(max_length=255)
    file = models.FileField(upload_to='uploads/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    rows = models.IntegerField(default=0)
    columns = models.IntegerField(default=0)
    file_size = models.IntegerField(default=0)  # bytes
    column_info = models.JSONField(default=dict)  # {col_name: dtype_string}

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.name} ({self.rows}×{self.columns})"

    @property
    def file_size_display(self):
        if self.file_size < 1024:
            return f"{self.file_size} o"
        elif self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.1f} Ko"
        return f"{self.file_size / (1024 * 1024):.1f} Mo"

    @property
    def extension(self):
        return self.name.rsplit('.', 1)[-1].lower() if '.' in self.name else ''


class AnalysisHistory(models.Model):
    """Records each analysis performed on the platform."""
    ANALYSIS_TYPES = [
        ('descriptive', 'Statistiques descriptives'),
        ('trends', 'Analyse de tendances'),
        ('combinatorics', 'Combinatoire'),
        ('pandas', 'Opérations Pandas'),
        ('visualization', 'Visualisation des données'),
        ('scipy', 'Analyse scientifique'),
        ('inferential', 'Statistiques inférentielles'),
        ('algebra', 'Algèbre linéaire'),
    ]
    file = models.ForeignKey(
        UploadedFile, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='analyses'
    )
    analysis_type = models.CharField(max_length=50, choices=ANALYSIS_TYPES)
    title = models.CharField(max_length=255, default='Analyse')
    parameters = models.JSONField(default=dict)
    results = models.JSONField(default=dict)
    chart_image = models.ImageField(upload_to='exports/charts/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Historique des analyses'

    def __str__(self):
        return f"{self.title} - {self.get_analysis_type_display()} ({self.created_at:%Y-%m-%d %H:%M})"

