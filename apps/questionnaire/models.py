from django.core.exceptions import ValidationError
from django.db import models


class Chapter(models.Model):
    title = models.CharField("titre", max_length=150)
    numeral = models.CharField("numéro (ex. IV)", max_length=10, blank=True)
    description = models.TextField("introduction", blank=True)
    order = models.PositiveIntegerField("ordre", default=0)
    is_active = models.BooleanField("actif", default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "chapitre"

    def __str__(self):
        return f"{self.numeral}. {self.title}" if self.numeral else self.title


class Question(models.Model):
    SINGLE, MULTI, CARDS, SHORT, LONG, SCALE = "single", "multi", "cards", "short", "long", "scale"
    TYPES = [
        (SINGLE, "Choix unique"),
        (MULTI, "Choix multiples"),
        (CARDS, "Cartes illustrées (choix multiples)"),
        (SHORT, "Réponse libre courte"),
        (LONG, "Réponse libre longue"),
        (SCALE, "Curseur de 0 à 10"),
    ]
    CHOICE_TYPES = {SINGLE, MULTI, CARDS}
    TEXT_TYPES = {SHORT, LONG}

    CATEGORIES = [
        ("colors", "Couleurs"), ("style", "Style"), ("perfume", "Parfums"), ("food", "Gastronomie"),
        ("sweets", "Gourmandises"), ("drinks", "Boissons"), ("restaurant", "Commande idéale"),
        ("music", "Musique"), ("leisure", "Loisirs"), ("films", "Films et séries"), ("perfect_day", "Journée parfaite"),
        ("outings", "Sorties"), ("timing", "Moment de la journée"), ("ambiance", "Ambiance"),
        ("organisation", "Organisation"), ("places", "Lieu à découvrir"), ("attentions", "Petites attentions"),
        ("qualities", "Qualités appréciées"), ("romance", "Préférences romantiques"), ("smile", "Ce qui illumine sa journée"),
        ("kane_impression", "Première impression"), ("kane_traits", "Personnalité de Kane"),
        ("kane_score", "Note de séduction"), ("kane_question", "Question pour Kane"), ("about_her", "À savoir sur elle"),
        ("other", "Autre"),
    ]

    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name="questions", verbose_name="chapitre")
    key = models.SlugField("identifiant", max_length=60, unique=True, help_text="Identifiant technique stable.")
    title = models.CharField("titre", max_length=255)
    introduction = models.TextField("introduction", blank=True)
    question_type = models.CharField("type", max_length=10, choices=TYPES, default=MULTI)
    category = models.CharField("catégorie", max_length=30, choices=CATEGORIES, default="other")
    placeholder = models.CharField("texte d’aide", max_length=200, blank=True)
    order = models.PositiveIntegerField("ordre", default=0)
    is_required = models.BooleanField("obligatoire", default=False,
                                      help_text="Indicatif : toute question peut être passée.")
    is_active = models.BooleanField("active", default=True)
    allow_other = models.BooleanField("autoriser « Autre »", default=False)

    class Meta:
        ordering = ["chapter__order", "order", "id"]
        verbose_name = "question"

    def __str__(self):
        return self.title

    @property
    def is_choice(self):
        return self.question_type in self.CHOICE_TYPES

    @property
    def is_text(self):
        return self.question_type in self.TEXT_TYPES

    @property
    def max_length(self):
        return 1500 if self.question_type == self.LONG else 300

    def clean(self):
        if self.allow_other and not self.is_choice:
            raise ValidationError({"allow_other": "« Autre » n’est possible que pour les questions à choix."})


class QuestionOption(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="options")
    label = models.CharField("libellé", max_length=150)
    value = models.SlugField("valeur", max_length=80)
    icon = models.CharField("icône ou couleur", max_length=40, blank=True,
                            help_text="Nom d’icône (dinner, cinema, sunset…) ou couleur hexadécimale (#781F38).")
    order = models.PositiveIntegerField("ordre", default=0)

    class Meta:
        ordering = ["order", "id"]
        constraints = [models.UniqueConstraint(fields=["question", "value"], name="unique_option_value_per_question")]
        verbose_name = "option"

    def __str__(self):
        return self.label
