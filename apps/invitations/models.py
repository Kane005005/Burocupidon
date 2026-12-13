import secrets

from django.db import models
from django.utils import timezone


def generate_token():
    return secrets.token_urlsafe(24)  # ~192 bits, non prédictible


class Invitation(models.Model):
    recipient_name = models.CharField("destinataire", max_length=120)
    sender_name = models.CharField("expéditeur", max_length=120)
    token = models.CharField(max_length=64, unique=True, default=generate_token, editable=False)
    is_active = models.BooleanField("active", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField("expire le", null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Invitation pour {self.recipient_name}"

    @property
    def is_expired(self):
        return bool(self.expires_at and self.expires_at <= timezone.now())

    @property
    def is_usable(self):
        return self.is_active and not self.is_expired

    def regenerate_token(self):
        self.token = generate_token()
        self.save(update_fields=["token"])

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse("invitations:experience", args=[self.token])
