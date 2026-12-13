from django import forms
from django.forms import inlineformset_factory
from django.utils.text import slugify

from apps.core.models import SiteSettings
from apps.invitations.models import Invitation
from apps.questionnaire.models import Chapter, Question, QuestionOption


class ChapterForm(forms.ModelForm):
    class Meta:
        model = Chapter
        fields = ["numeral", "title", "description", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ["chapter", "title", "introduction", "question_type", "category", "placeholder",
                  "is_required", "is_active", "allow_other", "key"]
        widgets = {"introduction": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["key"].required = False
        self.fields["key"].help_text = "Laissez vide pour le générer automatiquement."

    def clean_key(self):
        key = self.cleaned_data.get("key") or slugify(self.cleaned_data.get("title", ""))[:50] or "question"
        base, n = key, 2
        qs = Question.objects.exclude(pk=self.instance.pk)
        while qs.filter(key=key).exists():
            key = f"{base[:45]}-{n}"
            n += 1
        return key


class OptionForm(forms.ModelForm):
    class Meta:
        model = QuestionOption
        fields = ["label", "value", "icon", "order"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["value"].required = False
        self.fields["order"].required = False

    def has_changed(self):
        # Une ligne vide (sans libellé) d'un nouveau formulaire est ignorée.
        if not self.instance.pk and not (self.data.get(self.add_prefix("label")) or "").strip():
            return False
        return super().has_changed()

    def clean(self):
        data = super().clean()
        if data.get("order") is None:
            data["order"] = 0
        if data.get("label") and not data.get("value"):
            data["value"] = slugify(data["label"])[:80] or "option"
        return data


OptionFormSet = inlineformset_factory(Question, QuestionOption, form=OptionForm, extra=3, can_delete=True)


class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        exclude = ["updated_at"]
        widgets = {f: forms.Textarea(attrs={"rows": 7}) for f in
                   ["introduction_letter", "final_invitation_text", "acceptance_message", "refusal_message", "cupid_messages"]}


class InvitationForm(forms.ModelForm):
    class Meta:
        model = Invitation
        fields = ["recipient_name", "sender_name", "expires_at", "is_active"]
        widgets = {"expires_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")}


class ConfirmForm(forms.Form):
    confirm = forms.BooleanField(required=True, label="Je confirme cette action irréversible.")
