from django import forms
from .models import UploadedFile


class FileUploadForm(forms.Form):
    """Form for uploading data files."""
    file = forms.FileField(
        label='Choisir un fichier',
        help_text='Formats acceptés : .xlsx, .xls, .csv (50 Mo maximum)',
        widget=forms.FileInput(attrs={
            'accept': '.xlsx,.xls,.csv',
            'class': 'form-control',
            'id': 'fileInput',
        })
    )

    def clean_file(self):
        f = self.cleaned_data['file']
        ext = f.name.rsplit('.', 1)[-1].lower() if '.' in f.name else ''
        allowed = ['xlsx', 'xls', 'csv']
        if ext not in allowed:
            raise forms.ValidationError(
                f'Type de fichier « .{ext} » non pris en charge. Formats acceptés : {", ".join(allowed)}'
            )
        if f.size > 52428800:  # 50 MB
            raise forms.ValidationError('Le fichier dépasse la limite de 50 Mo.')
        return f

