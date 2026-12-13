import json

from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils import formats, timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from apps.core.models import SiteSettings
from apps.questionnaire.services import active_questions, questionnaire_version, serialize_questionnaire
from apps.responses.models import FinalDecision, ResponseSession
from apps.responses.services import AnswerValidationError, save_answers

from .models import Invitation

MAX_BODY = 200_000


def _get_invitation(token):
    invitation = Invitation.objects.filter(token=token).first()
    if not invitation or not invitation.is_usable:
        raise Http404("Invitation introuvable ou désactivée.")
    return invitation


def _json(request):
    if len(request.body) > MAX_BODY:
        raise ValueError("Requête trop volumineuse.")
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("JSON invalide.") from exc
    if not isinstance(data, dict):
        raise ValueError("JSON invalide.")
    return data


def _paragraphs(text):
    return [p.strip() for p in text.replace("\r\n", "\n").split("\n\n") if p.strip()]


def _decision_payload(decision):
    if not decision:
        return None
    local = timezone.localtime(decision.confirmed_at)
    return {
        "decision": decision.decision,
        "certificate_number": decision.certificate_number,
        "date": formats.date_format(local, "j F Y"),
    }


@never_cache
def experience(request, token):
    invitation = _get_invitation(token)
    session = ResponseSession.for_invitation(invitation)
    site = SiteSettings.load()
    decision = getattr(session, "decision", None)
    letter = _paragraphs(site.introduction_letter)
    config = {
        "token": invitation.token,
        "storageKey": f"cupidon-dossier-{session.pk}",
        "questionnaire": serialize_questionnaire(),
        "messages": site.cupid_messages_list,
        "animations": site.animations_enabled,
        "recipient": invitation.recipient_name or site.recipient_display,
        "sender": invitation.sender_name or site.sender_display,
        "status": session.status,
        "submitted": session.status == ResponseSession.COMPLETED,
        "consent": session.consent_to_share,
        "decision": _decision_payload(decision),
        "endpoints": {
            "progress": reverse("invitations:api_progress", args=[invitation.token]),
            "submit": reverse("invitations:api_submit", args=[invitation.token]),
            "decision": reverse("invitations:api_decision", args=[invitation.token]),
        },
    }
    return render(request, "public/experience.html", {
        "site": site,
        "invitation": invitation,
        "letter_salutation": letter[0] if letter else "",
        "letter_body": letter[1:],
        "final_paragraphs": _paragraphs(site.final_invitation_text),
        "accept_paragraphs": _paragraphs(site.acceptance_message),
        "refusal_paragraphs": _paragraphs(site.refusal_message),
        "config": config,
    })


def _error(message, status=400):
    return JsonResponse({"ok": False, "error": message}, status=status)


@require_POST
def api_progress(request, token):
    invitation = _get_invitation(token)
    try:
        data = _json(request)
    except ValueError as exc:
        return _error(str(exc))
    session = ResponseSession.for_invitation(invitation)
    if session.status == ResponseSession.COMPLETED:
        return JsonResponse({"ok": True, "status": session.status})
    event = data.get("event")
    if event not in {"opened", "started"}:
        return _error("Événement inconnu.")
    session.mark(ResponseSession.OPENED if event == "opened" else ResponseSession.STARTED)
    qid = data.get("question")
    if isinstance(qid, int):
        session.current_question = active_questions().filter(pk=qid).first() or session.current_question
    session.save()
    return JsonResponse({"ok": True, "status": session.status})


@require_POST
def api_submit(request, token):
    invitation = _get_invitation(token)
    try:
        data = _json(request)
    except ValueError as exc:
        return _error(str(exc))
    consent = data.get("consent")
    if not isinstance(consent, bool):
        return _error("Le consentement doit être explicite.")
    session = ResponseSession.for_invitation(invitation)
    with transaction.atomic():
        session.answers.all().delete()
        if consent:
            try:
                count = save_answers(session, data.get("answers"))
            except AnswerValidationError as exc:
                transaction.set_rollback(True)
                return _error(str(exc))
        else:
            count = 0  # elle a choisi de ne rien transmettre : rien n'est conservé
        session.consent_to_share = consent
        session.questionnaire_version = questionnaire_version()
        session.mark(ResponseSession.STARTED)
        session.mark(ResponseSession.COMPLETED)
        session.save()
    return JsonResponse({"ok": True, "saved": count})


@require_POST
def api_decision(request, token):
    invitation = _get_invitation(token)
    try:
        data = _json(request)
    except ValueError as exc:
        return _error(str(exc))
    choice = data.get("decision")
    if choice not in {FinalDecision.YES, FinalDecision.NO}:
        return _error("Décision invalide.")
    session = ResponseSession.for_invitation(invitation)
    decision = getattr(session, "decision", None) or FinalDecision(session=session)
    decision.decision = choice
    decision.confirmed_at = timezone.now()
    decision.save()
    if session.status != ResponseSession.COMPLETED:
        session.mark(ResponseSession.STARTED)
        session.mark(ResponseSession.COMPLETED)
        session.save()
    return JsonResponse({"ok": True, **_decision_payload(decision)})
