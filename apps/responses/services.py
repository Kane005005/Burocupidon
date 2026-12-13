from apps.questionnaire.models import Question
from apps.questionnaire.services import active_questions

from .models import Answer


class AnswerValidationError(ValueError):
    pass


def save_answers(session, payload):
    """Valide côté serveur et enregistre les réponses transmises (une par question)."""
    if payload is None:
        payload = []
    if not isinstance(payload, list):
        raise AnswerValidationError("Format de réponses invalide.")
    questions = {q.pk: q for q in active_questions()}
    seen, count = set(), 0
    for item in payload:
        if not isinstance(item, dict):
            raise AnswerValidationError("Réponse invalide.")
        qid = item.get("question")
        q = questions.get(qid) if isinstance(qid, int) else None
        if q is None:
            raise AnswerValidationError("Question inconnue.")
        if qid in seen:
            raise AnswerValidationError("Réponse en double.")
        seen.add(qid)
        answer = Answer(session=session, question=q)
        option_ids = []
        if item.get("skipped") is True:
            answer.is_skipped = True
        elif q.is_choice:
            raw = item.get("options") or []
            if not isinstance(raw, list) or not all(isinstance(i, int) for i in raw):
                raise AnswerValidationError("Options invalides.")
            valid = {o.pk for o in q.options.all()}
            if not set(raw) <= valid:
                raise AnswerValidationError("Option inconnue pour cette question.")
            other = item.get("other") or ""
            if not isinstance(other, str) or len(other) > 300:
                raise AnswerValidationError("Précision « Autre » invalide.")
            other = other.strip() if q.allow_other else ""
            option_ids = list(dict.fromkeys(raw))
            if q.question_type == Question.SINGLE and len(option_ids) + (1 if other else 0) > 1:
                raise AnswerValidationError("Une seule réponse est possible pour cette question.")
            if not option_ids and not other:
                answer.is_skipped = True
            answer.other_answer = other
        elif q.question_type == Question.SCALE:
            num = item.get("number")
            if num is None:
                answer.is_skipped = True
            elif not isinstance(num, int) or isinstance(num, bool) or not 0 <= num <= 10:
                raise AnswerValidationError("La note doit être comprise entre 0 et 10.")
            else:
                answer.numeric_answer = num
        else:
            text = item.get("text") or ""
            if not isinstance(text, str) or len(text) > q.max_length:
                raise AnswerValidationError("Réponse trop longue.")
            answer.text_answer = text.strip()
            answer.is_skipped = not answer.text_answer
        answer.save()
        if option_ids and not answer.is_skipped:
            answer.selected_options.set(option_ids)
        count += 1
    return count
