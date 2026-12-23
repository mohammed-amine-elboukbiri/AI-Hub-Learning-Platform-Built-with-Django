from fractions import Fraction as F

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from core.models import AnalysisHistory
from . import calculs as alg
from .views import DEFAULTS


class CourseExamplesTests(SimpleTestCase):
    """The worked examples of chapter 3."""

    def test_gauss_same_steps_as_the_course(self):
        r = alg.solve_system(alg.parse_matrix('3 1 8\n1 -2 5'))
        self.assertEqual(r['solution'], [3, -1])
        self.assertEqual([s['text'] for s in r['steps']],
                         ['L1 ↔ L2', 'L2 ← L2 − 3·L1', 'L2 ← L2 / 7', 'L1 ← L1 + 2·L2'])

    def test_other_systems(self):
        self.assertEqual(alg.solve_system(alg.parse_matrix('1 1 1\n1 1 2'))['status'], 'none')
        r = alg.solve_system(alg.parse_matrix('1 2 3\n2 4 6'))
        self.assertEqual((r['status'], r['exprs']), ('infinite', ['a = 3 − 2·b']))

    def test_products(self):
        m, n = alg.parse_matrix('2 0\n0 3'), alg.parse_matrix('0 -1\n1 0')
        self.assertEqual(alg.mat_mul(m, n), [[0, -2], [3, 0]])
        self.assertEqual(alg.mat_vec(n, [1, 0]), [0, 1])

    def test_determinant(self):
        self.assertEqual(alg.determinant(alg.parse_matrix('3 1\n1 2')), 5)
        self.assertEqual(alg.determinant(alg.parse_matrix('2 4\n1 2')), 0)
        self.assertEqual(alg.determinant(alg.parse_matrix('0 1 2\n1 0 3\n4 -3 8')), -2)

    def test_inverse(self):
        self.assertEqual(alg.inverse(alg.parse_matrix('2 1\n1 1'))[0], [[1, -1], [-1, 2]])
        self.assertIsNone(alg.inverse(alg.parse_matrix('2 4\n1 2'))[0])
        m = alg.parse_matrix('2 1 0\n1 3 1\n0 1/2 4')
        self.assertEqual(alg.mat_mul(m, alg.inverse(m)[0]), alg.identity(3))

    def test_eigen(self):
        e = alg.eigen(alg.parse_matrix('3 1\n0 2'))
        self.assertEqual([(x['value'], x['vectors']) for x in e], [(3, [[1, 0]]), (2, [[1, -1]])])

    def test_eigen_special_cases(self):
        self.assertFalse(alg.eigen(alg.parse_matrix('0 -1\n1 0'))[0]['real'])
        shear = alg.eigen(alg.parse_matrix('1 1\n0 1'))
        self.assertEqual((shear[0]['multiplicity'], len(shear[0]['vectors'])), (2, 1))
        jordan = alg.eigen(alg.parse_matrix('2 1 0\n0 2 1\n0 0 2'))
        self.assertEqual((len(jordan), jordan[0]['value'], jordan[0]['multiplicity']), (1, 2, 3))
        self.assertEqual(len(alg.eigen(alg.identity(3))[0]['vectors']), 3)
        golden = alg.eigen(alg.parse_matrix('1 1\n1 0'))
        self.assertAlmostEqual(golden[0]['value'], 1.6180339887)
        self.assertEqual([x['value'] for x in alg.eigen(alg.parse_matrix('1 0\n0 1.0005'))], [F(2001, 2000), 1])

    def test_parsing(self):
        self.assertEqual(alg.parse_vector('1/2, -0.25'), [F(1, 2), F(-1, 4)])
        for bad in ('1/0', '1e999', 'abc', '1..2'):
            with self.assertRaises(ValueError):
                alg.parse_number(bad)


class AlgebraPageTests(TestCase):
    url = '/algebra/'

    def setUp(self):
        self.client.force_login(User.objects.create_user('test'))

    def test_every_tab(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        for tab, form in DEFAULTS.items():
            r = self.client.post(self.url, {'tab': tab, **form})
            self.assertIsNotNone(r.context['result'], tab)
        self.assertEqual(AnalysisHistory.objects.filter(analysis_type='algebra').count(), len(DEFAULTS))

    def test_other_shapes(self):
        m3, m4 = '1 2 3\n0 1 4\n5 6 0', '2 0 0 1\n0 1 0 0\n0 0 3 0\n1 0 0 2'
        for tab, form in (('system', {'matrix': '1 2 3 4\n2 4 6 8'}), ('system', {'matrix': '1 1 1\n1 1 2'}),
                          ('matvec', {'matrix': '1 2 3\n4 5 6', 'vector': '1 0 1'}),
                          ('det', {'matrix': m3}), ('det', {'matrix': m4}), ('det', {'matrix': '2 4\n1 2'}),
                          ('inverse', {'matrix': m3}), ('inverse', {'matrix': '2 4\n1 2'}),
                          ('inverse', {'matrix': '0 0\n0 0'}), ('dot', {'a': '0 0', 'b': '1 2'}), ('dot', {'a': '1 2 3', 'b': '4 5 6'}),
                          ('eigen', {'matrix': m4, 'u': ''}), ('eigen', {'matrix': '0 -1\n1 0', 'u': '1 1'}),
                          ('eigen', {'matrix': '0 0\n0 0', 'u': '1 1'}), ('eigen', {'matrix': '1 1\n1 0', 'u': '0 0'})):
            r = self.client.post(self.url, {'tab': tab, **form})
            self.assertIsNotNone(r.context['result'], (tab, form))

    def test_bad_input_shows_an_error(self):
        for tab, form in (('system', {'matrix': '5'}), ('matvec', {'matrix': '1 2\n3', 'vector': '1'}),
                          ('matvec', {'matrix': '1 2\n3 4', 'vector': '1'}), ('matmat', {'m': '1 2', 'n': '1 2'}),
                          ('det', {'matrix': '1 2 3\n4 5 6'}), ('det', {'matrix': ''}),
                          ('eigen', {'matrix': '1 2\n3 4', 'u': '1 2 3'})):
            r = self.client.post(self.url, {'tab': tab, **form})
            self.assertIsNone(r.context['result'], (tab, form))
            self.assertContains(r, 'alert-error')
