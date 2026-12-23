from django.core.mail.backends.console import EmailBackend


class ConsoleLisible(EmailBackend):
    """Affiche les e-mails en clair dans le terminal, pour le développement.

    Le backend console de Django affiche le message encodé, ce qui coupe les longs liens en deux :
    le lien de réinitialisation copié depuis le terminal n'était alors plus valide.
    """

    def write_message(self, message):
        self.stream.write(f'{"-" * 79}\nÀ : {", ".join(message.to)}\nObjet : {message.subject}\n\n{message.body}\n{"-" * 79}\n')
