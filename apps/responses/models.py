import secrets

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.invitations.models import Invitation
from apps.questionnaire.models import Question, QuestionOption


class ResponseSession(models.Model):
    NOT_OPENED, OPENED, STARTED, COMPLETED = "not_opened", "opened", "started", "completed"
    STATUSES = [(NOT_OPENED, "Non ouvert"), (OPENED, "Ouvert"), (STARTED, "Commencé"), (COMPLETED, "Terminé")]

    invitation = models.ForeignKey(Invitation, on_delete=models.CASCADE, related_name="sessions")
    status = models.CharField(max_length=12, choices=STATUSES, default=NOT_OPENED)
    opened_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    current_question = models.ForeignKey(Question, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    consent_to_share = models.BooleanField(null=True, help_text="Vrai uniquement si Awa a accepté la transmission.")
    questionnaire_version = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"Dossier #{self.pk} — {self.get_status_display()}"

    @classmethod
    def for_invitation(cls, invitation):
        session = invitation.sessions.order_by("-id").first()
        return session or cls.objects.create(invitation=invitation)

    def mark(self, status):
        order = [self.NOT_OPENED, self.OPENED, self.STARTED, self.COMPLETED]
        now = timezone.now()
        if order.index(status) <= order.index(self.status):
            return
        self.status = status
        if status == self.OPENED:
            self.opened_at = self.opened_at or now
        elif status == self.STARTED:
            self.opened_at = self.opened_at or now
            self.started_at = self.started_at or now
        elif status == self.COMPLETED:
            self.completed_at = now


class Answer(models.Model):
    session = models.ForeignKey(ResponseSession, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="answers")
    selected_options = models.ManyToManyField(QuestionOption, blank=True, related_name="answers")
    text_answer = models.TextField(blank=True)
    other_answer = models.CharField(max_length=300, blank=True)
    numeric_answer = models.PositiveSmallIntegerField(null=True, blank=True,
                                                      validators=[MinValueValidator(0), MaxValueValidator(10)])
    is_skipped = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["question__chapter__order", "question__order"]
        constraints = [
            models.UniqueConstraint(fields=["session", "question"], name="one_answer_per_question_per_session"),
            models.CheckConstraint(
                condition=models.Q(numeric_answer__isnull=True) | models.Q(numeric_answer__lte=10),
                name="numeric_answer_0_10",
            ),
        ]

    def __str__(self):
        return f"{self.question} → {self.display}"

    @property
    def option_labels(self):
        labels = [o.label for o in self.selected_options.all()]
        if self.other_answer:
            labels.append(f"Autre : {self.other_answer}")
        return labels

    @property
    def display(self):
        if self.is_skipped:
            return "(question passée)"
        if self.question.is_choice:
            return ", ".join(self.option_labels)
        if self.question.question_type == Question.SCALE:
            return "" if self.numeric_answer is None else f"{self.numeric_answer}/10"
        return self.text_answer


def generate_certificate_number():
    year = timezone.now().year
    return f"CUP-{year}-AK-{secrets.token_hex(3).upper()}"


class FinalDecision(models.Model):
    YES, NO = "yes", "no"
    DECISIONS = [(YES, "Oui, avec plaisir"), (NO, "Non, Monsieur Kane")]

    session = models.OneToOneField(ResponseSession, on_delete=models.CASCADE, related_name="decision")
    decision = models.CharField(max_length=3, choices=DECISIONS)
    confirmed_at = models.DateTimeField(default=timezone.now)
    certificate_number = models.CharField(max_length=40, unique=True, null=True, blank=True)

    def __str__(self):
        return self.get_decision_display()

    def save(self, *args, **kwargs):
        if self.decision == self.YES and not self.certificate_number:
            self.certificate_number = generate_certificate_number()
        if self.decision == self.NO:
            self.certificate_number = None
        super().save(*args, **kwargs)
