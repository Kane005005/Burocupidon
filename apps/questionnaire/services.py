import hashlib

from .models import Question


def active_questions():
    return (Question.objects.filter(is_active=True, chapter__is_active=True)
            .select_related("chapter").prefetch_related("options")
            .order_by("chapter__order", "chapter__id", "order", "id"))


def serialize_questionnaire():
    chapters, questions, seen = [], [], {}
    for q in active_questions():
        ch = q.chapter
        if ch.pk not in seen:
            seen[ch.pk] = len(chapters)
            chapters.append({"id": ch.pk, "numeral": ch.numeral, "title": ch.title, "description": ch.description})
        questions.append({
            "id": q.pk,
            "key": q.key,
            "chapter": seen[ch.pk],
            "type": q.question_type,
            "title": q.title,
            "intro": q.introduction,
            "placeholder": q.placeholder,
            "required": q.is_required,
            "allowOther": q.allow_other,
            "maxLength": q.max_length,
            "options": [{"id": o.pk, "label": o.label, "icon": o.icon} for o in q.options.all()],
        })
    return {"chapters": chapters, "questions": questions}


def questionnaire_version():
    """Empreinte courte de la structure active, pour savoir à quelle version Awa a répondu."""
    parts = [f"{q.pk}:{q.question_type}:{q.updated_marker}" for q in _with_marker()]
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:12]


def _with_marker():
    for q in active_questions():
        q.updated_marker = ",".join(str(o.pk) for o in q.options.all())
        yield q
