from django.db import models

DEFAULT_LETTER = """Chère demoiselle Awa Keita,

À la suite d’une enquête particulièrement approfondie concernant votre charme, le bureau des affaires sentimentales de Cupidon a décidé d’ouvrir un dossier exceptionnel.

Un certain Monsieur Kane aurait manifesté un intérêt assez préoccupant pour votre personne.

Afin de mieux comprendre cette mystérieuse affaire, votre coopération serait grandement appréciée.

Rassurez-vous, aucune compétence juridique n’est nécessaire. Un peu de sincérité et quelques sourires suffiront."""

DEFAULT_FINAL = """Chère Awa,

Après avoir découvert quelques fragments de ton univers, il semblerait que certaines choses méritent d’être découvertes autrement qu’à travers un écran.

Je souhaiterais donc officiellement te proposer de partager un agréable moment ensemble, à une date et dans un lieu qui nous conviendraient."""

DEFAULT_QUESTION = "Serais-tu intéressée par un rendez-vous avec moi, dans un avenir proche ?"

DEFAULT_ACCEPT = """Il est officiellement établi que Mademoiselle Awa Keita a accepté le principe d’un futur rendez-vous avec Monsieur Kane.

Les modalités de cette rencontre seront déterminées d’un commun accord."""

DEFAULT_REFUSAL = """Merci, chère Awa, de m’avoir permis de découvrir une petite partie de ton univers.

Ton choix est naturellement respecté.

J’espère au moins que cette petite expérience t’aura fait sourire."""

DEFAULT_MESSAGES = """Information précieuse. Le suspect en sera informé.
Cupidon prend discrètement des notes…
Voilà qui pourrait faciliter une future mission.
Monsieur Kane commence à avoir de sérieux indices.
Cette réponse mérite un classement hautement confidentiel.
L’enquête avance remarquablement bien."""


class SiteSettings(models.Model):
    """Réglages éditables depuis le back-office (instance unique, pk=1)."""

    site_title = models.CharField("titre du site", max_length=150, default="Le Contrat de Cupidon — L’affaire Awa Keita")
    introduction_letter = models.TextField("lettre d’introduction", default=DEFAULT_LETTER)
    letter_signature = models.CharField("signature de la lettre", max_length=80, default="Le Bureau de Cupidon")
    final_invitation_text = models.TextField("texte de l’invitation finale", default=DEFAULT_FINAL)
    final_question = models.CharField("question finale", max_length=250, default=DEFAULT_QUESTION)
    final_signature = models.CharField("signature de l’invitation", max_length=80, default="Kane")
    acceptance_message = models.TextField("texte du certificat", default=DEFAULT_ACCEPT)
    refusal_message = models.TextField("message en cas de refus", default=DEFAULT_REFUSAL)
    cupid_messages = models.TextField("messages de Cupidon (un par ligne)", default=DEFAULT_MESSAGES)
    recipient_display = models.CharField("nom affiché de la destinataire", max_length=80, default="Awa Keita")
    sender_display = models.CharField("nom affiché de l’expéditeur", max_length=80, default="Kane")
    animations_enabled = models.BooleanField("animations activées", default=True)
    music_enabled = models.BooleanField("musique activée", default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "réglages du site"
        verbose_name_plural = "réglages du site"

    def __str__(self):
        return "Réglages du site"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def cupid_messages_list(self):
        return [m.strip() for m in self.cupid_messages.splitlines() if m.strip()]
