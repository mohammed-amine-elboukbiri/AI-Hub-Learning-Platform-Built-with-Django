from django.contrib.auth import views as auth
from django.urls import path

from . import views

FORMULAIRE = 'comptes/formulaire.html'
MESSAGE = 'comptes/message.html'

# The names password_reset_* are the ones django.contrib.auth redirects to.
urlpatterns = [
    path('inscription/', views.inscription, name='inscription'),
    path('connexion/', auth.LoginView.as_view(
        template_name=FORMULAIRE, redirect_authenticated_user=True,
        extra_context={'titre': 'Connexion', 'bouton': 'Se connecter', 'page': 'connexion'}), name='login'),
    path('deconnexion/', auth.LogoutView.as_view(), name='logout'),
    path('mot-de-passe/', auth.PasswordResetView.as_view(
        template_name=FORMULAIRE, email_template_name='comptes/email_mot_de_passe.txt',
        subject_template_name='comptes/email_sujet.txt',
        extra_context={'titre': 'Mot de passe oublié', 'bouton': 'Envoyer le lien', 'page': 'mot_de_passe',
                       'aide': "Entrez l'adresse e-mail de votre compte pour recevoir un lien de réinitialisation."}),
        name='password_reset'),
    path('mot-de-passe/envoye/', auth.PasswordResetDoneView.as_view(
        template_name=MESSAGE, extra_context={
            'titre': 'E-mail envoyé',
            'texte': 'Si un compte correspond à cette adresse, un lien de réinitialisation vient de lui être envoyé.'}),
        name='password_reset_done'),
    path('mot-de-passe/<uidb64>/<token>/', auth.PasswordResetConfirmView.as_view(
        template_name=FORMULAIRE,
        extra_context={'titre': 'Nouveau mot de passe', 'bouton': 'Enregistrer', 'page': 'nouveau'}),
        name='password_reset_confirm'),
    path('mot-de-passe/termine/', auth.PasswordResetCompleteView.as_view(
        template_name=MESSAGE, extra_context={
            'titre': 'Mot de passe modifié', 'texte': 'Vous pouvez maintenant vous connecter avec votre nouveau mot de passe.'}),
        name='password_reset_complete'),
]
