"""Assistant de préparation du rendez-vous : moteur de règles local, sans IA externe.

Il ne fait que réorganiser ce qu'Awa a réellement répondu : aucune préférence ni aucun lieu
n'est inventé. Quand une information manque, la section le dit simplement.
"""
from collections import defaultdict

ORGANISATION_ADVICE = {
    "ensemble": "Elle préfère tout planifier ensemble : proposez deux ou trois idées et décidez à deux.",
    "surprise": "Elle aime être totalement surprise : gardez le secret, en lui indiquant seulement l’heure et la tenue conseillée.",
    "lieu": "Elle souhaite connaître uniquement le lieu : annoncez l’endroit, gardez le reste en surprise.",
    "indications": "Elle vous laisse organiser avec quelques indications : partagez le cadre général, sans tout dévoiler.",
}


def collect(session):
    """Regroupe les réponses par catégorie : {catégorie: {"labels": [...], "texts": [...], "number": n}}."""
    data = defaultdict(lambda: {"labels": [], "values": [], "texts": [], "number": None})
    if session is None:
        return data
    answers = (session.answers.filter(is_skipped=False)
               .select_related("question").prefetch_related("selected_options"))
    for a in answers:
        bucket = data[a.question.category]
        for o in a.selected_options.all():
            bucket["labels"].append(o.label)
            bucket["values"].append(o.value)
        if a.other_answer:
            bucket["labels"].append(a.other_answer)
        if a.text_answer:
            bucket["texts"].append(a.text_answer)
        if a.numeric_answer is not None:
            bucket["number"] = a.numeric_answer
    return data


def _join(items):
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " et " + items[-1]


def build_plan(session):
    d = collect(session)
    L = lambda cat: d[cat]["labels"]  # noqa: E731
    T = lambda cat: d[cat]["texts"]  # noqa: E731
    sections = []

    def section(title, icon, items, empty="Pas encore d’indication sur ce point."):
        sections.append({"title": title, "icon": icon, "items": [i for i in items if i], "empty": empty})

    outing = []
    if L("outings"):
        outing.append(f"Sorties qui lui feraient plaisir : {_join(L('outings'))}.")
    for v in d["organisation"]["values"]:
        if v in ORGANISATION_ADVICE:
            outing.append(ORGANISATION_ADVICE[v])
    for label in L("organisation"):
        if not any(v in ORGANISATION_ADVICE for v in d["organisation"]["values"]):
            outing.append(f"Organisation souhaitée : {label}.")
    section("Type de sortie recommandé", "compass", outing)

    section("Ambiance idéale", "candle", [f"Ambiance recherchée : {_join(L('ambiance'))}."] if L("ambiance") else [])
    section("Moment de la journée", "sun", [f"Moment préféré : {_join(L('timing'))}."] if L("timing") else [])

    food = []
    if L("food"):
        food.append(f"Plats préférés : {_join(L('food'))}.")
    if L("drinks"):
        food.append(f"Boissons : {_join(L('drinks'))}.")
    for t in T("restaurant"):
        food.append(f"Sa commande idéale, dans ses mots : « {t} »")
    section("Plats et boissons à privilégier", "dinner", food)

    section("Gourmandises préférées", "icecream", [f"À garder en tête pour le dessert ou une surprise : {_join(L('sweets'))}."] if L("sweets") else [])

    acts = []
    if L("leisure"):
        acts.append(f"Ce qu’elle aime faire de son temps libre : {_join(L('leisure'))}.")
    if L("films"):
        acts.append(f"Pour une séance de cinéma ou une série à deux : {_join(L('films'))}.")
    if L("music"):
        acts.append(f"Musiques appréciées (ambiance, playlist en voiture…) : {_join(L('music'))}.")
    for t in T("places"):
        acts.append(f"Un endroit de Bamako qu’elle aimerait découvrir : « {t} »")
    section("Activités possibles", "duo", acts)

    att = []
    if L("attentions"):
        att.append(f"Attentions qui la touchent : {_join(L('attentions'))}.")
    for t in T("smile"):
        att.append(f"Ce qui illumine sa journée : « {t} »")
    gift = []
    if L("colors"):
        gift.append(f"couleurs {_join(L('colors'))}")
    if L("perfume"):
        gift.append(f"parfums {_join(L('perfume'))}")
    if L("style"):
        gift.append(f"style {_join(L('style'))}")
    if gift:
        att.append(f"Pour un cadeau personnalisé : {_join(gift)}.")
    section("Petites attentions pertinentes", "gift", att)

    talk = []
    if L("music") or L("films"):
        talk.append(f"Ses goûts culturels : {_join(L('music') + L('films'))}.")
    for t in T("perfect_day"):
        talk.append(f"Sa journée parfaite : « {t} »")
    for t in T("romance"):
        talk.append(f"Sa définition d’un rendez-vous réussi : « {t} »")
    for t in T("kane_question"):
        talk.append(f"Elle aimerait vous demander : « {t} » — préparez une réponse sincère.")
    for t in T("about_her"):
        talk.append(f"Ce qu’elle souhaite que vous sachiez : « {t} »")
    if L("qualities"):
        talk.append(f"Qualités qu’elle apprécie : {_join(L('qualities'))}.")
    section("Sujets de conversation potentiels", "coffee", talk)
    return sections


PROFILE_GROUPS = [
    ("Couleurs", ["colors"]), ("Style", ["style"]), ("Parfums", ["perfume"]),
    ("Gastronomie", ["food", "restaurant"]), ("Boissons", ["drinks"]), ("Gourmandises", ["sweets"]),
    ("Musique", ["music"]), ("Loisirs", ["leisure", "films", "perfect_day"]),
    ("Sorties", ["outings", "timing", "ambiance", "organisation", "places"]),
    ("Petites attentions", ["attentions", "smile"]),
    ("Personnalité", ["qualities", "about_her"]),
    ("Préférences romantiques", ["romance"]),
    ("Le dossier Kane", ["kane_impression", "kane_traits", "kane_score", "kane_question"]),
]


def build_profile(session):
    d = collect(session)
    groups = []
    for title, cats in PROFILE_GROUPS:
        labels = [lab for c in cats for lab in d[c]["labels"]]
        texts = [t for c in cats for t in d[c]["texts"]]
        number = next((d[c]["number"] for c in cats if d[c]["number"] is not None), None)
        groups.append({"title": title, "labels": labels, "texts": texts, "number": number,
                       "empty": not (labels or texts or number is not None)})
    return groups
