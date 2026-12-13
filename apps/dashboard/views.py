import csv
import json

from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Max
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core.models import SiteSettings
from apps.invitations.models import Invitation
from apps.questionnaire.models import Chapter, Question
from apps.questionnaire.services import active_questions
from apps.responses.models import Answer, ResponseSession

from .forms import ChapterForm, ConfirmForm, InvitationForm, OptionFormSet, QuestionForm, SiteSettingsForm
from .recommendations import build_plan, build_profile


class LoginView(auth_views.LoginView):
    template_name = "dashboard/login.html"
    redirect_authenticated_user = True


def current_session(request):
    """Dossier affiché : ?dossier=<id>, sinon le plus récent qui a été ouvert, sinon le plus récent."""
    qs = ResponseSession.objects.select_related("invitation")
    sid = request.GET.get("dossier")
    if sid and sid.isdigit():
        found = qs.filter(pk=int(sid)).first()
        if found:
            return found
    return qs.exclude(status=ResponseSession.NOT_OPENED).order_by("-id").first() or qs.order_by("-id").first()


def _ctx(request, **extra):
    session = current_session(request)
    return {"session": session, "all_sessions": ResponseSession.objects.select_related("invitation")[:20], **extra}


# ---------------------------------------------------------------- Tableau de bord
@login_required
def home(request):
    session = current_session(request)
    total = active_questions().count()
    answers = session.answers.select_related("question") if session else Answer.objects.none()
    answered = answers.filter(is_skipped=False).count()
    skipped = answers.filter(is_skipped=True).count()
    if session and session.consent_to_share and total:
        skipped = max(skipped, total - answered)
    score = answers.filter(question__question_type=Question.SCALE, numeric_answer__isnull=False).first()
    decision = getattr(session, "decision", None) if session else None
    status_step = {"not_opened": 0, "opened": 1, "started": 2, "completed": 3}.get(session.status, 0) if session else 0
    return render(request, "dashboard/home.html", _ctx(
        request, nav="home", total=total, answered=answered, skipped=skipped,
        percent=round(answered / total * 100) if total else 0, score=score, decision=decision, status_step=status_step,
        invitations=Invitation.objects.all()[:5],
    ))


@login_required
def profile(request):
    session = current_session(request)
    return render(request, "dashboard/profile.html", _ctx(request, nav="profile", groups=build_profile(session)))


@login_required
def assistant(request):
    session = current_session(request)
    return render(request, "dashboard/assistant.html", _ctx(request, nav="assistant", plan=build_plan(session)))


# ---------------------------------------------------------------- Réponses
@login_required
def responses(request):
    session = current_session(request)
    chapters = Chapter.objects.all()
    chapter_id = request.GET.get("chapitre")
    answers = Answer.objects.none()
    if session:
        answers = (session.answers.select_related("question", "question__chapter")
                   .prefetch_related("selected_options"))
        if chapter_id and chapter_id.isdigit():
            answers = answers.filter(question__chapter_id=int(chapter_id))
    return render(request, "dashboard/responses.html", _ctx(
        request, nav="responses", answers=answers, chapters=chapters,
        chapter_id=int(chapter_id) if chapter_id and chapter_id.isdigit() else None,
        confirm_form=ConfirmForm(),
    ))


def _export_rows(session):
    rows = []
    if not session:
        return rows
    for a in (session.answers.select_related("question", "question__chapter").prefetch_related("selected_options")):
        rows.append({
            "chapitre": str(a.question.chapter),
            "clause": a.question.title,
            "type": a.question.get_question_type_display(),
            "categorie": a.question.get_category_display(),
            "options": [o.label for o in a.selected_options.all()],
            "autre": a.other_answer,
            "texte": a.text_answer,
            "note": a.numeric_answer,
            "passee": a.is_skipped,
            "mise_a_jour": timezone.localtime(a.updated_at).isoformat(timespec="minutes"),
        })
    return rows


@login_required
def export_csv(request):
    session = current_session(request)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="dossier-cupidon.csv"'
    response.write("﻿")  # BOM : Excel ouvre correctement les accents
    writer = csv.writer(response, delimiter=";")
    writer.writerow(["Chapitre", "Clause", "Type", "Catégorie", "Options", "Autre", "Texte", "Note", "Passée", "Mise à jour"])
    for r in _export_rows(session):
        writer.writerow([r["chapitre"], r["clause"], r["type"], r["categorie"], " | ".join(r["options"]),
                         r["autre"], r["texte"], "" if r["note"] is None else r["note"], "oui" if r["passee"] else "non",
                         r["mise_a_jour"]])
    return response


@login_required
def export_json(request):
    session = current_session(request)
    decision = getattr(session, "decision", None) if session else None
    data = {
        "dossier": session.pk if session else None,
        "statut": session.get_status_display() if session else None,
        "consentement": session.consent_to_share if session else None,
        "decision": decision.get_decision_display() if decision else None,
        "certificat": decision.certificate_number if decision else None,
        "reponses": _export_rows(session),
    }
    response = JsonResponse(data, json_dumps_params={"ensure_ascii": False, "indent": 2})
    response["Content-Disposition"] = 'attachment; filename="dossier-cupidon.json"'
    return response


@login_required
def print_summary(request):
    session = current_session(request)
    return render(request, "dashboard/print.html", _ctx(
        request, groups=build_profile(session), plan=build_plan(session),
        decision=getattr(session, "decision", None) if session else None, now=timezone.now(),
    ))


@login_required
@require_POST
def delete_answers(request, pk):
    session = get_object_or_404(ResponseSession, pk=pk)
    if ConfirmForm(request.POST).is_valid():
        n = session.answers.count()
        session.answers.all().delete()
        messages.success(request, f"{n} réponse(s) supprimée(s).")
    else:
        messages.error(request, "Cochez la case de confirmation pour supprimer les réponses.")
    return redirect(f"/bureau-cupidon/reponses/?dossier={session.pk}")


@login_required
@require_POST
def reset_session(request, pk):
    session = get_object_or_404(ResponseSession, pk=pk)
    if ConfirmForm(request.POST).is_valid():
        invitation = session.invitation
        session.delete()
        ResponseSession.objects.create(invitation=invitation)
        messages.success(request, "Le dossier a été réinitialisé : réponses et décision effacées.")
        return redirect("dashboard:home")
    messages.error(request, "Cochez la case de confirmation pour réinitialiser le dossier.")
    return redirect("dashboard:responses")


# ---------------------------------------------------------------- Questionnaire
def _normalize(qs):
    for i, obj in enumerate(qs, start=1):
        if obj.order != i * 10:
            obj.order = i * 10
            obj.save(update_fields=["order"])


@login_required
def questions(request):
    chapters = Chapter.objects.prefetch_related("questions__options")
    return render(request, "dashboard/questions.html", {"nav": "questions", "chapters": chapters})


@login_required
def question_edit(request, pk=None):
    question = get_object_or_404(Question, pk=pk) if pk else None
    if request.method == "POST":
        form = QuestionForm(request.POST, instance=question)
        formset = OptionFormSet(request.POST, instance=question or Question())
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                q = form.save(commit=False)
                if not q.pk:
                    q.order = (Question.objects.filter(chapter=q.chapter).aggregate(m=Max("order"))["m"] or 0) + 10
                q.save()
                formset.instance = q
                formset.save()
            messages.success(request, "Question enregistrée.")
            return redirect("dashboard:questions")
    else:
        initial = {"chapter": request.GET.get("chapitre")} if not question else None
        form = QuestionForm(instance=question, initial=initial)
        formset = OptionFormSet(instance=question or Question())
    return render(request, "dashboard/question_form.html",
                  {"nav": "questions", "form": form, "formset": formset, "question": question})


@login_required
@require_POST
def question_delete(request, pk):
    q = get_object_or_404(Question, pk=pk)
    q.delete()
    messages.success(request, "Question supprimée.")
    return redirect("dashboard:questions")


@login_required
@require_POST
def question_toggle(request, pk):
    q = get_object_or_404(Question, pk=pk)
    q.is_active = not q.is_active
    q.save(update_fields=["is_active"])
    return redirect("dashboard:questions")


@login_required
@require_POST
def question_move(request, pk, direction):
    q = get_object_or_404(Question, pk=pk)
    siblings = list(Question.objects.filter(chapter=q.chapter).order_by("order", "id"))
    i = siblings.index(q)
    j = i - 1 if direction == "haut" else i + 1
    if 0 <= j < len(siblings):
        siblings[i], siblings[j] = siblings[j], siblings[i]
        _normalize(siblings)
    return redirect(f"/bureau-cupidon/questionnaire/#q{q.pk}")


@login_required
def chapter_edit(request, pk=None):
    chapter = get_object_or_404(Chapter, pk=pk) if pk else None
    form = ChapterForm(request.POST or None, instance=chapter)
    if request.method == "POST" and form.is_valid():
        c = form.save(commit=False)
        if not c.pk:
            c.order = (Chapter.objects.aggregate(m=Max("order"))["m"] or 0) + 10
        c.save()
        messages.success(request, "Chapitre enregistré.")
        return redirect("dashboard:questions")
    return render(request, "dashboard/chapter_form.html", {"nav": "questions", "form": form, "chapter": chapter})


@login_required
@require_POST
def chapter_move(request, pk, direction):
    c = get_object_or_404(Chapter, pk=pk)
    siblings = list(Chapter.objects.order_by("order", "id"))
    i = siblings.index(c)
    j = i - 1 if direction == "haut" else i + 1
    if 0 <= j < len(siblings):
        siblings[i], siblings[j] = siblings[j], siblings[i]
        _normalize(siblings)
    return redirect("dashboard:questions")


@login_required
@require_POST
def chapter_delete(request, pk):
    c = get_object_or_404(Chapter, pk=pk)
    if c.questions.exists():
        messages.error(request, "Ce chapitre contient encore des questions : déplacez-les ou supprimez-les d’abord.")
    else:
        c.delete()
        messages.success(request, "Chapitre supprimé.")
    return redirect("dashboard:questions")


# ---------------------------------------------------------------- Réglages
@login_required
def site_settings(request):
    obj = SiteSettings.load()
    form = SiteSettingsForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Réglages enregistrés.")
        return redirect("dashboard:settings")
    return render(request, "dashboard/settings.html", {"nav": "settings", "form": form})


# ---------------------------------------------------------------- Invitations
@login_required
def invitations(request):
    form = InvitationForm(request.POST or None, initial={"recipient_name": "Awa Keita", "sender_name": "Kane"})
    if request.method == "POST" and form.is_valid():
        inv = form.save()
        ResponseSession.objects.get_or_create(invitation=inv)
        messages.success(request, "Nouveau lien privé créé.")
        return redirect("dashboard:invitations")
    items = Invitation.objects.prefetch_related("sessions")
    return render(request, "dashboard/invitations.html", {
        "nav": "invitations", "form": form, "items": items,
        "base_url": request.build_absolute_uri("/").rstrip("/"),
    })


@login_required
@require_POST
def invitation_action(request, pk, action):
    inv = get_object_or_404(Invitation, pk=pk)
    if action == "basculer":
        inv.is_active = not inv.is_active
        inv.save(update_fields=["is_active"])
        messages.success(request, "Lien activé." if inv.is_active else "Lien désactivé.")
    elif action == "regenerer":
        inv.regenerate_token()
        messages.success(request, "Nouveau lien généré : l’ancien ne fonctionne plus.")
    elif action == "supprimer":
        inv.delete()
        messages.success(request, "Invitation supprimée, avec ses dossiers.")
    return redirect("dashboard:invitations")
