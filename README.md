# AI Hub - Plateforme d'apprentissage et d'analyse de données

AI Hub est une application web développée avec Django pour apprendre, pratiquer et présenter des analyses statistiques sur des données CSV ou Excel.

La plateforme combine la gestion de fichiers, les statistiques descriptives et inférentielles, les analyses de tendances, les opérations Pandas, les tests SciPy, les visualisations et l'algèbre linéaire dans une interface en français.

## Fonctionnalités

### Comptes et accès

- Inscription avec nom d'utilisateur et adresse e-mail.
- Connexion et déconnexion.
- Réinitialisation du mot de passe.
- Accès aux fichiers, analyses et données personnelles réservé à l'utilisateur connecté.
- Interface d'administration Django pour les utilisateurs, les jeux de données et l'historique.

### Gestion des fichiers

- Import de fichiers CSV, XLS et XLSX jusqu'à 50 Mo.
- Détection automatique du nombre de lignes et de colonnes.
- Détection des types de données et des valeurs manquantes.
- Aperçu des premières lignes, des doublons et des statistiques descriptives.
- Recherche des fichiers récents depuis le tableau de bord.
- Suppression des fichiers appartenant à l'utilisateur.

### Analyses statistiques

- Statistiques descriptives saisies manuellement ou calculées depuis un fichier.
- Moyenne, médiane, mode, variance, écart type, étendue, quartiles, percentiles et valeurs manquantes.
- Histogrammes et boîtes à moustaches.
- Statistiques inférentielles :
  - score z ;
  - tests de moyenne z ou t ;
  - intervalle de confiance ;
  - test du khi-deux ;
  - p-valeurs ;
  - simulation d'intervalles de confiance.

### Analyse de données

- Moyennes mobiles.
- Matrice de corrélation.
- Régression linéaire.
- Détection des valeurs aberrantes.
- Combinatoire : factorielle, arrangements, combinaisons et répétitions.

### Labo Pandas

- Aperçu, résumé, types de colonnes et comptage des valeurs.
- Sélection, filtrage, tri et regroupement.
- Détection des doublons et des valeurs manquantes.
- Export des données en CSV ou Excel.

### Labo SciPy

- Test de normalité de Shapiro-Wilk.
- Test t de Student.
- ANOVA à un facteur.
- Corrélations de Pearson et Spearman.
- Test d'indépendance du khi-deux.

### Visualisation

Création de graphiques interactifs à partir d'un jeu de données :

- histogrammes ;
- diagrammes en barres ;
- boîtes à moustaches ;
- violons ;
- nuages de points ;
- courbes ;
- cartes de chaleur ;
- secteurs ;
- graphiques de distribution ;
- graphiques d'effectifs ;
- matrices de corrélation.

Les graphiques sont également enregistrés en PNG et peuvent être téléchargés depuis l'interface.

### Algèbre linéaire

- Résolution de systèmes avec l'élimination de Gauss.
- Multiplication matrice-vecteur.
- Multiplication matrice-matrice.
- Produit scalaire, norme et angle entre deux vecteurs.
- Déterminant.
- Inversion de matrices.
- Valeurs propres, vecteurs propres et visualisation géométrique.

### Historique et export

- Conservation des paramètres et résultats de chaque analyse.
- Filtrage de l'historique par type d'analyse.
- Consultation et suppression des analyses.
- Export des résultats en CSV, Excel ou PDF.

## Aperçu de l'application

### Page de connexion

![Page de connexion](<captures/Capture d'écran 2026-12-23 225018.png>)

### Tableau de bord

Le tableau de bord présente les compteurs et les actions rapides vers les principaux modules.

![Tableau de bord](<captures/Capture d'écran 2026-12-23 225218.png>)

### Importation d'un jeu de données

![Gestion et import des fichiers](<captures/Capture d'écran 2026-12-23 225238.png>)

### Détail d'un fichier

Le détail d'un fichier affiche sa taille, son nombre de lignes et de colonnes, les types détectés et les valeurs manquantes.

![Détail d'un fichier](<captures/Capture d'écran 2026-12-23 225708.png>)

### Statistiques descriptives

![Statistiques descriptives](<captures/Capture d'écran 2026-12-23 225455.png>)

### Labo SciPy

![Labo SciPy](<captures/Capture d'écran 2026-12-23 225820.png>)

### Visualisation des données

![Visualisation des données](<captures/Capture d'écran 2026-12-23 230017.png>)

### Administration

![Administration Django](<captures/Capture d'écran 2026-12-23 225926.png>)

## Structure du projet

```text
AI-Hub-Learning-Platform-Built-with-Django/
├── config/                 # Configuration principale Django
│   ├── settings.py         # Paramètres, base SQLite, fichiers statiques et médias
│   ├── urls.py             # Routage principal du site
│   └── formats/            # Formats locaux français
├── core/                   # Tableau de bord, fichiers et historique
│   ├── models.py           # UploadedFile, DatasetColumn, AnalysisHistory
│   ├── views.py            # Import, détail, suppression, historique et exports
│   ├── forms.py            # Validation des fichiers
│   └── templates/core/     # Templates du cœur de l'application
├── comptes/                # Inscription, connexion et mots de passe
├── statistiques/           # Statistiques descriptives et inférentielles
├── analysis/               # Tendances, combinatoire, Pandas et SciPy
├── visualization/          # Graphiques Plotly et export PNG
├── algebre/                # Calcul matriciel et algèbre linéaire
├── templates/              # Templates partagés et pages d'authentification
├── static/                 # CSS et JavaScript
├── media/                  # Fichiers importés et graphiques générés
├── captures/               # Captures utilisées dans cette documentation
├── db.sqlite3              # Base de données SQLite locale
├── manage.py
└── requirements.txt
```

## Technologies utilisées

- Python
- Django 6.1.2
- SQLite
- Pandas
- NumPy
- SciPy
- Matplotlib
- Seaborn
- Plotly intégré aux pages de résultats
- OpenPyXL
- XlsxWriter
- ReportLab

## Prérequis

- Python 3 avec le support requis par Django 6.1.2
- pip
- Un environnement virtuel Python est recommandé

## Installation

Depuis la racine du projet :

```bash
python -m venv .venv
```

Activer l'environnement virtuel :

Sous Windows PowerShell :

```powershell
.venv\Scripts\Activate.ps1
```

Sous Windows Invite de commandes :

```bat
.venv\Scripts\activate.bat
```

Installer les dépendances :

```bash
python -m pip install -r requirements.txt
```

Appliquer les migrations :

```bash
python manage.py migrate
```

Créer éventuellement un compte administrateur :

```bash
python manage.py createsuperuser
```

Lancer le serveur de développement :

```bash
python manage.py runserver
```

Puis ouvrir :

- Application : http://127.0.0.1:8000/
- Administration : http://127.0.0.1:8000/admin/

## Utilisation

1. Créer un compte ou se connecter.
2. Importer un fichier CSV, XLS ou XLSX depuis « Gestion des fichiers ».
3. Consulter le détail du fichier pour vérifier les colonnes, les types et les valeurs manquantes.
4. Choisir un module dans le menu.
5. Sélectionner les colonnes et les paramètres de l'analyse.
6. Consulter les résultats, les graphiques et leur interprétation.
7. Retrouver les analyses dans « Historique » ou les exporter en CSV, Excel ou PDF.

## Routes principales

| Route | Fonction |
|---|---|
| `/` | Tableau de bord |
| `/comptes/connexion/` | Connexion |
| `/comptes/inscription/` | Inscription |
| `/files/upload/` | Import d'un fichier |
| `/stats/` | Statistiques descriptives |
| `/stats/inferential/` | Statistiques inférentielles |
| `/analysis/trends/` | Analyse de tendances |
| `/analysis/combinatorics/` | Combinatoire |
| `/analysis/pandas/` | Labo Pandas |
| `/analysis/scipy/` | Labo SciPy |
| `/viz/` | Visualisation |
| `/algebra/` | Algèbre linéaire |
| `/history/` | Historique des analyses |
| `/admin/` | Administration |

## Tests

Exécuter l'ensemble des tests Django :

```bash
python manage.py test
```

Exécuter les tests d'une application :

```bash
python manage.py test statistiques
python manage.py test analysis
python manage.py test visualization
python manage.py test algebre
python manage.py test comptes
```
