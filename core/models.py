import pandas as pd
from django.conf import settings
from django.db import models


class UploadedFile(models.Model):
    """Tracks uploaded data files for analysis."""
    # Empty only for the files imported before user accounts existed.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True,
        related_name='uploaded_files', verbose_name='propriétaire'
    )
    name = models.CharField('nom', max_length=255)
    file = models.FileField('fichier', upload_to='uploads/')
    uploaded_at = models.DateTimeField('importé le', auto_now_add=True)
    rows = models.IntegerField('lignes', default=0)
    columns = models.IntegerField('colonnes', default=0)
    file_size = models.IntegerField('taille (octets)', default=0)
    column_info = models.JSONField(default=dict)  # {col_name: dtype_string}

    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'jeu de données'
        verbose_name_plural = 'jeux de données'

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

    def read(self, **options):
        """Content of the file as a DataFrame."""
        reader = pd.read_csv if self.extension == 'csv' else pd.read_excel
        return reader(self.file.path, **options)

    def save_metadata(self, df):
        """Store the size and the columns of the data."""
        self.rows, self.columns = df.shape
        self.column_info = {str(col): str(dtype) for col, dtype in df.dtypes.items()}
        self.save()
        self.dataset_columns.all().delete()
        DatasetColumn.objects.bulk_create(
            DatasetColumn(file=self, position=i, name=str(col)[:255], dtype=str(dtype), missing=int(df.iloc[:, i - 1].isna().sum()))
            for i, (col, dtype) in enumerate(df.dtypes.items(), 1))


class DatasetColumn(models.Model):
    """One column of an uploaded file."""
    file = models.ForeignKey(UploadedFile, on_delete=models.CASCADE, related_name='dataset_columns', verbose_name='jeu de données')
    position = models.PositiveIntegerField('position')
    name = models.CharField('nom', max_length=255)
    dtype = models.CharField('type', max_length=50)
    missing = models.PositiveIntegerField('valeurs manquantes', null=True, blank=True)

    class Meta:
        ordering = ['file', 'position']
        verbose_name = 'colonne'
        verbose_name_plural = 'colonnes'

    def __str__(self):
        return self.name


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
    # Empty only for the analyses made before user accounts existed.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True,
        related_name='analyses', verbose_name='propriétaire'
    )
    file = models.ForeignKey(
        UploadedFile, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='analyses', verbose_name='jeu de données'
    )
    analysis_type = models.CharField("type d'analyse", max_length=50, choices=ANALYSIS_TYPES)
    title = models.CharField('titre', max_length=255, default='Analyse')
    parameters = models.JSONField('paramètres', default=dict)
    results = models.JSONField('résultats', default=dict)
    chart_image = models.ImageField('graphique', upload_to='exports/charts/', null=True, blank=True)
    created_at = models.DateTimeField('créée le', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'analyse'
        verbose_name_plural = 'historique des analyses'

    def __str__(self):
        return f"{self.title} - {self.get_analysis_type_display()} ({self.created_at:%Y-%m-%d %H:%M})"
