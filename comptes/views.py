from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import InscriptionForm


def inscription(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = InscriptionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Bienvenue {user.username} ! Votre compte est créé.')
        return redirect('dashboard')
    return render(request, 'comptes/formulaire.html', {
        'form': form, 'titre': 'Créer un compte', 'bouton': "S'inscrire", 'page': 'inscription'})
