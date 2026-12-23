"""Libellés français des codes internes (opérations, mesures, paramètres).

Les codes restent en anglais dans les formulaires et dans la base de données : seul l'affichage est traduit.
"""

LIBELLES = {
    # Analyses de tendances et tests
    'moving_average': 'Moyenne mobile', 'correlation': 'Corrélation', 'regression': 'Régression',
    'outliers': 'Valeurs aberrantes', 'shapiro': 'Shapiro-Wilk', 'ttest': 'Test t', 'anova': 'ANOVA',
    'pearson': 'Pearson', 'spearman': 'Spearman', 'chi2': 'χ²',
    # Opérations Pandas
    'describe': 'Résumé statistique', 'info': 'Informations', 'head': 'Premières lignes', 'tail': 'Dernières lignes',
    'select_columns': 'Choisir des colonnes', 'filter': 'Filtrer', 'sort': 'Trier', 'groupby': 'Regrouper',
    'duplicates': 'Doublons', 'missing': 'Valeurs manquantes', 'value_counts': 'Compter les valeurs',
    # Graphiques
    'histogram': 'Histogramme', 'bar': 'Barres', 'box': 'Boîte à moustaches', 'violin': 'Violon',
    'scatter': 'Nuage de points', 'line': 'Courbe', 'heatmap': 'Carte de chaleur', 'pie': 'Secteurs',
    'distribution': 'Distribution', 'countplot': 'Effectifs', 'correlation_matrix': 'Matrice de corrélation',
    # Mesures
    'count': 'Effectif', 'sum': 'Somme', 'mean': 'Moyenne', 'median': 'Médiane', 'mode': 'Mode',
    'variance': 'Variance', 'std_dev': 'Écart type', 'std': 'Écart type', 'range': 'Étendue', 'min': 'Min', 'max': 'Max',
    'cv': 'CV (%)', 'unique': 'Valeurs distinctes', 'top': 'Valeur la plus fréquente', 'freq': 'Fréquence',
    'q1': 'Q1', 'q2': 'Q2', 'q3': 'Q3', 'p10': 'P10', 'p25': 'P25', 'p75': 'P75', 'p90': 'P90',
    # Résultats
    'column': 'Colonne', 'window': 'Fenêtre', 'trend': 'Tendance', 'slope': 'Pente', 'intercept': "Ordonnée à l'origine",
    'r_value': 'r', 'r_squared': 'R²', 'p_value': 'p-valeur', 'p-value': 'p-valeur', 'std_error': 'Erreur type',
    'x_column': 'Colonne X', 'y_column': 'Colonne Y', 'x_col': 'Colonne X', 'y_col': 'Colonne Y',
    'total': 'Total', 'outlier_count': 'Nombre de valeurs aberrantes', 'outlier_values': 'Valeurs aberrantes',
    'iqr': 'IQR (écart interquartile)', 'lower_bound': 'Borne inférieure', 'upper_bound': 'Borne supérieure',
    'test': 'Test', 'col1': 'Colonne 1', 'col2': 'Colonne 2', 'mean1': 'Moyenne 1', 'mean2': 'Moyenne 2',
    'groups': 'Groupes', 'statistic': 'Statistique', 'alpha': 'Seuil α', 'reject_h0': 'H₀ rejetée', 'reject H0': 'H₀ rejetée',
    'H0 rejetée': 'H₀ rejetée', 'interpretation': 'Interprétation', 'h0': 'H₀', 'h1': 'H₁', 'H0': 'H₀', 'H1': 'H₁',
    'rho': 'ρ', 'dof': 'Degrés de liberté', 'df': 'Degrés de liberté', 'min_expected': 'Plus petit effectif attendu',
    'expected_ok': 'Test valide', 'all expected >= 5': 'Effectifs attendus ≥ 5', 'effectifs attendus >= 5': 'Effectifs attendus ≥ 5',
    'critical value': 'Valeur critique', 'valeur critique': 'Valeur critique', 'law': 'Loi',
    'confidence': 'Confiance', 'margin': "Marge d'erreur", 'lower': 'Borne inférieure', 'upper': 'Borne supérieure',
    'factorial_n': 'n!', 'factorial_k': 'k!', 'factorial_nk': '(n − k)!', 'arrangements': 'Arrangements',
    'combinations': 'Combinaisons', 'arrangements_rep': 'Arrangements avec répétition',
    'combinations_rep': 'Combinaisons avec répétition', 'factorial_steps': 'Étapes de n!',
    'arrangement_steps': "Étapes de l'arrangement", 'result': 'Résultat', 'solution': 'Solution',
    'invertible': 'Inversible', 'inverse': 'Inverse', 'operation': 'Opération', 'file': 'Fichier',
    'chart_type': 'Type de graphique', 'title': 'Titre',
    # Paramètres des formulaires
    'analysis_type': "Type d'analyse", 'test_type': 'Type de test', 'columns': 'Colonnes', 'input': 'Données saisies',
    'source': 'Source', 'raw': 'Données saisies', 'method': 'Méthode', 'table': 'Tableau', 'observed': 'Effectifs observés',
    'expected': 'Valeurs théoriques', 'stat': 'Statistique', 'matrix': 'Matrice', 'vector': 'Vecteur',
    'x': 'Valeur A', 'mu': 'Moyenne A', 'sigma': 'σ', 'x2': 'Valeur B', 'mu2': 'Moyenne B', 'sigma2': 'σ (B)',
    'xbar': 'Moyenne x̄', 's': 'Écart type S', 'mu0': 'Valeur de référence μ₀',
}

VALEURS = {
    True: 'Oui', False: 'Non', None: '—', 'True': 'Oui', 'False': 'Non', 'none': 'aucun', 'N/A': 'Sans objet',
    'two-sided': 'bilatéral', 'right': 'unilatéral à droite', 'left': 'unilatéral à gauche',
    'summary': 'résumé', 'raw': 'liste de valeurs', 'column': "colonne d'un fichier", 'auto': 'automatique',
    'independence': 'indépendance', 'goodness': 'ajustement',
}
# « tail » est une opération Pandas, mais aussi le nom d'un paramètre des tests
CLES = {'tail': 'Sens du test'}
# Paramètres dont la valeur est elle-même un code
CODES = {'analysis_type', 'test_type', 'operation', 'chart_type'}


def libelle(code):
    """Nom français d'un code ; les codes inconnus sont affichés tels quels."""
    code = str(code)
    if '__' in code:  # « colonne__mesure » dans les statistiques d'un fichier
        colonne, mesure = code.rsplit('__', 1)
        return f'{colonne} — {libelle(mesure)}'
    if code.startswith('lambda '):
        return code.replace('lambda', 'λ')
    return LIBELLES.get(code, code)


def valeur(cle, val):
    """Valeur affichable d'un résultat ou d'un paramètre."""
    if cle in CODES:
        return libelle(val)
    if val is None or isinstance(val, (bool, str)):
        return VALEURS.get(val, val)
    if isinstance(val, list):
        return ', '.join(map(str, val)) or '—'
    return val


def lignes(donnees):
    """Couples (libellé, valeur) d'un dictionnaire de résultats ou de paramètres."""
    return [(CLES.get(k) or libelle(k), valeur(k, v)) for k, v in (donnees or {}).items()]
