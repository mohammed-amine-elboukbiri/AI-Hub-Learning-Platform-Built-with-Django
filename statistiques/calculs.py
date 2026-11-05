def moyenne(data):
    return sum(data) / len(data)


def mediane(data):
    data = sorted(data)
    n = len(data)
    milieu = n // 2
    if n % 2 == 0:
        return (data[milieu - 1] + data[milieu]) / 2
    return data[milieu]


def mode(data):
    frequences = {}
    for x in data:
        frequences[x] = frequences.get(x, 0) + 1
    max_freq = max(frequences.values())
    if max_freq == 1:
        return []  # aucun mode
    return [valeur for valeur, f in frequences.items() if f == max_freq]


def variance(data):
    m = moyenne(data)
    return sum((x - m) ** 2 for x in data) / len(data)


def ecart_type(data):
    return variance(data) ** 0.5


def etendue(data):
    return max(data) - min(data)

def factorielle(n):
    resultat = 1
    for i in range(2, n + 1):
        resultat *= i
    return resultat


def arrangements(n, k):
    # A(n,k) = n! / (n-k)! : l'ordre compte
    return factorielle(n) // factorielle(n - k)


def combinaisons(n, k):
    # C(n,k) = n! / (k! (n-k)!) : l'ordre ne compte pas
    return factorielle(n) // (factorielle(k) * factorielle(n - k))


def arrangements_repetition(n, k):
    # n^k : l'ordre compte, répétition autorisée
    return n ** k