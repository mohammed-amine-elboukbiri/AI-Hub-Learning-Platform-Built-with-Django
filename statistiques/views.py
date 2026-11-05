from django.shortcuts import render, redirect
from . import calculs
import pandas as pd


def index(request):
    resultats = None
    erreur = None
    saisie = ""

    if request.method == "POST":
        saisie = request.POST.get("donnees", "")
        try:
            data = [float(x) for x in saisie.replace(",", " ").split()]
            if not data:
                raise ValueError
            resultats = {
                "moyenne": calculs.moyenne(data),
                "mediane": calculs.mediane(data),
                "mode": calculs.mode(data),
                "variance": calculs.variance(data),
                "ecart_type": calculs.ecart_type(data),
                "etendue": calculs.etendue(data),
            }
        except ValueError:
            erreur = "Entre uniquement des nombres séparés par des espaces ou des virgules."

    return render(request, "statistiques/index.html", {
        "resultats": resultats,
        "erreur": erreur,
        "saisie": saisie,
    })


def importer(request):
    erreur = None

    if request.method == "POST" and request.FILES.get("fichier"):
        fichier = request.FILES["fichier"]
        try:
            df = pd.read_excel(fichier)
            df = df.select_dtypes(include="number")  # colonnes numériques seulement
            if df.empty:
                raise ValueError
            request.session["colonnes"] = {
                str(col): df[col].dropna().tolist() for col in df.columns
            }
            request.session["nom_fichier"] = fichier.name
            return redirect("analyse")
        except Exception:
            erreur = "Fichier invalide : importe un .xlsx avec au moins une colonne de nombres."

    return render(request, "statistiques/importer.html", {"erreur": erreur})


def analyse(request):
    colonnes = request.session.get("colonnes")
    if not colonnes:
        return redirect("importer")

    contexte = {
        "nom_fichier": request.session.get("nom_fichier"),
        "noms_colonnes": list(colonnes.keys()),
        "n_defaut": len(next(iter(colonnes.values()))),
    }

    if request.method == "POST":
        type_analyse = request.POST.get("type")

        if type_analyse == "tendances":
            col = request.POST.get("colonne")
            data = colonnes.get(col)
            if data:
                contexte["colonne_choisie"] = col
                contexte["tendances"] = {
                    "moyenne": calculs.moyenne(data),
                    "mediane": calculs.mediane(data),
                    "mode": calculs.mode(data),
                    "variance": calculs.variance(data),
                    "ecart_type": calculs.ecart_type(data),
                    "etendue": calculs.etendue(data),
                }

        elif type_analyse == "combinatoire":
            try:
                n = int(request.POST.get("n"))
                k = int(request.POST.get("k"))
                if n < 0 or k < 0 or k > n:
                    raise ValueError
                contexte["combinatoire"] = {
                    "n": n,
                    "k": k,
                    "factorielle": calculs.factorielle(n),
                    "arrangements": calculs.arrangements(n, k),
                    "combinaisons": calculs.combinaisons(n, k),
                    "arrangements_rep": calculs.arrangements_repetition(n, k),
                }
            except (TypeError, ValueError):
                contexte["erreur"] = "Entre deux entiers n et k avec 0 ≤ k ≤ n."

    return render(request, "statistiques/analyse.html", contexte)