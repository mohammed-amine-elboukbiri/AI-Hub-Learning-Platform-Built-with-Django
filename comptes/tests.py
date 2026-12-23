import csv
import io
import re
import tempfile

from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import get_resolver, reverse

from comptes.mail import ConsoleLisible
from core.models import AnalysisHistory, UploadedFile

MOT_DE_PASSE = 'phrase-de-test-42'
CSV = b'nom,note\nAda,18\n<b>Bob</b>,12\nEve,\n'


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class BaseTests(TestCase):
    def setUp(self):
        self.ada = User.objects.create_user('ada', 'ada@example.com', MOT_DE_PASSE)
        self.bob = User.objects.create_user('bob', 'bob@example.com', MOT_DE_PASSE)

    def importer(self, user, name='notes.csv'):
        self.client.force_login(user)
        self.client.post(reverse('file_upload'), {'file': SimpleUploadedFile(name, CSV)})
        return UploadedFile.objects.filter(user=user).first()


class ComptesTests(BaseTests):
    def test_inscription(self):
        data = {'username': 'eve', 'email': 'eve@example.com', 'password1': MOT_DE_PASSE, 'password2': MOT_DE_PASSE}
        self.assertRedirects(self.client.post(reverse('inscription'), data), reverse('dashboard'))
        self.assertEqual(self.client.session['_auth_user_id'], str(User.objects.get(username='eve').pk))

    def test_inscription_refuse_un_email_deja_pris(self):
        data = {'username': 'eve', 'email': 'ADA@example.com', 'password1': MOT_DE_PASSE, 'password2': MOT_DE_PASSE}
        self.assertContains(self.client.post(reverse('inscription'), data), 'utilise déjà cette adresse')
        self.assertFalse(User.objects.filter(username='eve').exists())

    def test_connexion_et_deconnexion(self):
        url = reverse('login')
        r = self.client.post(url, {'username': 'ada', 'password': 'faux'})
        self.assertContains(r, 'errorlist')
        r = self.client.post(url, {'username': 'ada', 'password': MOT_DE_PASSE, 'next': '/history/'})
        self.assertRedirects(r, '/history/')
        self.assertRedirects(self.client.post(reverse('logout')), url)
        self.assertRedirects(self.client.get('/history/'), f'{url}?next=/history/')

    def test_reinitialisation_du_mot_de_passe(self):
        r = self.client.post(reverse('password_reset'), {'email': 'ada@example.com'})
        self.assertRedirects(r, reverse('password_reset_done'))
        self.assertIn('AI Hub', mail.outbox[0].subject)
        lien = re.search(r'http://testserver(\S+)', mail.outbox[0].body)[1]
        r = self.client.get(lien, follow=True)
        nouveau = 'autre-phrase-de-test-43'
        r = self.client.post(r.redirect_chain[-1][0], {'new_password1': nouveau, 'new_password2': nouveau})
        self.assertRedirects(r, reverse('password_reset_complete'))
        self.assertTrue(self.client.login(username='ada', password=nouveau))
        self.client.logout()
        self.assertContains(self.client.get(lien, follow=True), "n'est plus valide")

    def test_le_lien_affiche_dans_le_terminal_est_complet(self):
        sortie = io.StringIO()
        message = mail.EmailMessage('Objet accentué', f'é\nhttp://127.0.0.1:8001/{"a" * 100}/\n', to=['ada@example.com'])
        ConsoleLisible(stream=sortie).send_messages([message])
        self.assertIn(f'\nhttp://127.0.0.1:8001/{"a" * 100}/\n', sortie.getvalue())

    def test_email_inconnu_ne_revele_rien(self):
        r = self.client.post(reverse('password_reset'), {'email': 'personne@example.com'})
        self.assertRedirects(r, reverse('password_reset_done'))
        self.assertEqual(mail.outbox, [])


class ProprieteTests(BaseTests):
    def test_toutes_les_pages_demandent_une_connexion(self):
        args = {'file_id': 1, 'pk': 1, 'export_type': 'csv', 'path': 'uploads/x.csv'}
        urls = [p for r in get_resolver().url_patterns if getattr(r, 'urlconf_name', None)
                and getattr(r.urlconf_name, '__name__', '') in
                ('core.urls', 'statistiques.urls', 'analysis.urls', 'visualization.urls', 'algebre.urls')
                for p in r.url_patterns]
        self.assertGreater(len(urls), 20)
        for p in urls:
            url = reverse(p.name, kwargs={k: args[k] for k in p.pattern.converters})
            for method in (self.client.get, self.client.post):
                self.assertRedirects(method(url), f'{reverse("login")}?next={url}', fetch_redirect_response=False)

    def test_un_utilisateur_ne_voit_pas_les_donnees_des_autres(self):
        f = self.importer(self.ada)
        self.client.post(reverse('descriptive_file', args=[f.pk]), {'columns': ['note']})
        self.client.post(reverse('visualization_lab', args=[f.pk]), {'chart_type': 'histogram', 'x_column': 'note'})
        chart = AnalysisHistory.objects.get(analysis_type='visualization')
        self.assertEqual(AnalysisHistory.objects.filter(user=self.ada).count(), 2)
        prives = [reverse(n, args=[f.pk]) for n in
                  ('file_detail', 'descriptive_file', 'trend_analysis', 'pandas_lab', 'visualization_lab', 'scipy_lab')]
        prives += [reverse('history_detail', args=[chart.pk]), reverse('export_results', args=['csv', chart.pk]),
                   f.file.url, chart.chart_image.url]
        for url in prives:
            self.assertEqual(self.client.get(url).status_code, 200, url)

        self.client.force_login(self.bob)
        for url in prives:
            self.assertEqual(self.client.get(url).status_code, 404, url)
        for name in ('dashboard', 'file_list', 'history', 'descriptive_stats', 'inferential_stats', 'trend_select',
                     'pandas_select', 'viz_select', 'scipy_select'):
            self.assertNotContains(self.client.get(reverse(name)), 'notes.csv')
        r = self.client.post(reverse('inferential_stats'), {
            'tab': 'ci', 'source': 'column', 'column': f'{f.pk}|note', 'alpha': '0.05', 'method': 'auto', 'sigma': ''})
        self.assertIsNone(r.context['result'])
        self.assertEqual(self.client.post(reverse('file_delete', args=[f.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('history_delete', args=[chart.pk])).status_code, 404)
        self.assertTrue(UploadedFile.objects.filter(pk=f.pk).exists())

    def test_attribuer_les_anciennes_donnees(self):
        UploadedFile.objects.create(name='ancien.csv')
        AnalysisHistory.objects.create(analysis_type='pandas')
        self.importer(self.bob)
        call_command('attribuer_donnees', 'ada', stdout=io.StringIO())
        self.assertEqual([f.name for f in self.ada.uploaded_files.all()], ['ancien.csv'])
        self.assertEqual(self.ada.analyses.count(), 1)
        self.assertEqual(self.bob.uploaded_files.count(), 1)


class AdminTests(BaseTests):
    def setUp(self):
        super().setUp()
        self.f = self.importer(self.ada)
        AnalysisHistory.objects.create(user=self.ada, analysis_type='pandas', title='=1+1', results={'mean': 3})
        self.client.force_login(User.objects.create_superuser('chef', 'chef@example.com', MOT_DE_PASSE))

    def test_apercu_et_colonnes(self):
        r = self.client.get(reverse('admin:core_uploadedfile_change', args=[self.f.pk]))
        self.assertContains(r, '&lt;b&gt;Bob&lt;/b&gt;')
        self.assertNotContains(r, '<b>Bob</b>')
        self.assertEqual(list(self.f.dataset_columns.values_list('name', 'missing')), [('nom', 0), ('note', 1)])
        self.assertContains(r, 'dataset_columns-0')

    def test_apercu_sans_fichier(self):
        self.f.file.delete()
        self.assertContains(self.client.get(reverse('admin:core_uploadedfile_change', args=[self.f.pk])), 'introuvable')

    def test_recherche_et_filtres(self):
        for q, n in (('notes', 1), ('ada', 1), ('note', 1), ('rien', 0)):
            r = self.client.get(reverse('admin:core_uploadedfile_changelist'), {'q': q})
            self.assertEqual(r.context['cl'].result_count, n, q)
        r = self.client.get(reverse('admin:core_analysishistory_changelist'), {'analysis_type__exact': 'scipy'})
        self.assertEqual(r.context['cl'].result_count, 0)
        a = AnalysisHistory.objects.get()
        self.assertContains(self.client.get(reverse('admin:core_analysishistory_change', args=[a.pk])), 'Moyenne')

    def test_export_csv(self):
        for model, pk, attendu in (('uploadedfile', self.f.pk, 'notes.csv'),
                                   ('analysishistory', AnalysisHistory.objects.get().pk, "'=1+1")):
            r = self.client.post(reverse(f'admin:core_{model}_changelist'),
                                 {'action': 'exporter_csv', '_selected_action': [pk]})
            rows = list(csv.reader(io.StringIO(r.content.decode('utf-8-sig')), delimiter=';'))
            self.assertEqual((len(rows), rows[1][0]), (2, attendu))
