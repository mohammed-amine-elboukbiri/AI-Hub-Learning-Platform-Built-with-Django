from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from core.models import AnalysisHistory, UploadedFile


class Command(BaseCommand):
    help = "Attribue à un utilisateur les fichiers et les analyses créés avant l'ajout des comptes."

    def add_arguments(self, parser):
        parser.add_argument('username', help="Nom d'utilisateur du nouveau propriétaire")

    def handle(self, *args, **options):
        try:
            user = User.objects.get(username=options['username'])
        except User.DoesNotExist:
            raise CommandError(f"L'utilisateur « {options['username']} » n'existe pas.")
        files = UploadedFile.objects.filter(user=None).update(user=user)
        analyses = AnalysisHistory.objects.filter(user=None).update(user=user)
        self.stdout.write(self.style.SUCCESS(f'{files} fichier(s) et {analyses} analyse(s) attribués à {user.username}.'))
