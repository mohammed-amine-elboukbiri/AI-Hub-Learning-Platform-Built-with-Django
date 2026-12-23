from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from core.models import AnalysisHistory
from . import inference as inf
from .inferential_views import DEFAULTS


class CourseExamplesTests(SimpleTestCase):
    """The worked examples of chapter 2."""

    def test_z_scores(self):
        self.assertEqual(inf.z_score(16, 12, 2), 2)
        self.assertEqual(inf.z_score(70, 60, 10), 1)

    def test_critical_values(self):
        for alpha, two, one in ((0.10, 1.645, 1.282), (0.05, 1.96, 1.645), (0.01, 2.576, 2.326)):
            self.assertAlmostEqual(inf.critical_value('z', alpha), two, 3)
            self.assertAlmostEqual(inf.critical_value('z', alpha, inf.RIGHT), one, 3)
        self.assertAlmostEqual(inf.critical_value('t', 0.05, df=9), 2.262, 3)
        self.assertAlmostEqual(inf.critical_value('chi2', 0.05, df=1), 3.841, 3)

    def test_bottles(self):
        r = inf.mean_test(495, 500, 12, 36, 0.05)
        self.assertAlmostEqual(r['stat'], -2.5)
        self.assertAlmostEqual(r['p'], 0.0124, 4)
        self.assertTrue(r['reject'])
        self.assertFalse(inf.mean_test(495, 500, 12, 36, 0.01)['reject'])

    def test_battery_left_tailed(self):
        r = inf.mean_test(19.2, 20, 2.8, 49, 0.05, inf.LEFT)
        self.assertAlmostEqual(r['stat'], -2)
        self.assertTrue(r['reject'])
        self.assertFalse(inf.mean_test(19.2, 20, 2.8, 49, 0.05, inf.RIGHT)['reject'])

    def test_parts_student(self):
        self.assertEqual(inf.choose_test(10, False), 't')
        r = inf.mean_test(53, 50, 4, 10, 0.05, kind='t')
        self.assertAlmostEqual(r['stat'], 2.37, 2)
        self.assertAlmostEqual(r['p'], 0.042, 3)

    def test_chi2(self):
        r = inf.chi2_independence([[45, 55], [65, 35]], 0.05)
        self.assertAlmostEqual(r['stat'], 8.08, 2)
        self.assertAlmostEqual(r['p'], 0.0045, 4)
        self.assertEqual(r['expected'][0], [55, 45])
        self.assertFalse(inf.chi2_goodness([10, 10, 10], [1, 1, 1], 0.05)['reject'])

    def test_confidence_intervals(self):
        for alpha, low, high in ((0.05, 491.08, 498.92), (0.01, 489.85, 500.15)):
            ci = inf.confidence_interval(495, 12, 36, alpha)
            self.assertAlmostEqual(ci['low'], low, 2)
            self.assertAlmostEqual(ci['high'], high, 2)


class InferentialPageTests(TestCase):
    url = '/stats/inferential/'

    def setUp(self):
        self.client.force_login(User.objects.create_user('test'))

    def test_every_tab(self):
        self.assertEqual(self.client.get(reverse('inferential_stats')).status_code, 200)
        for tab, form in DEFAULTS.items():
            r = self.client.post(self.url, {'tab': tab, **form})
            self.assertIsNotNone(r.context['result'], tab)
        # Everything is saved to the history except the simulation.
        self.assertEqual(AnalysisHistory.objects.filter(analysis_type='inferential').count(), 5)

    def test_bad_input_shows_an_error(self):
        for tab, change in (('mean', {'n': '1'}), ('mean', {'xbar': 'abc'}), ('mean', {'s': '0'}),
                            ('mean', {'source': 'column', 'column': ''}), ('mean', {'source': 'raw', 'raw': '5 5 5'}),
                            ('chi2', {'table': '1 2\n3'}), ('chi2', {'table': '0 0\n1 2'}), ('chi2', {'table': ''}),
                            ('zscore', {'sigma': '0'}), ('pvalue', {'stat': 'nan'}), ('ci', {'alpha': '7'}),
                            ('simulation', {'count': '100000'})):
            r = self.client.post(self.url, {'tab': tab, **DEFAULTS[tab], **change})
            self.assertEqual(r.status_code, 200)
            self.assertIsNone(r.context['result'], (tab, change))
            self.assertContains(r, 'alert-error')
