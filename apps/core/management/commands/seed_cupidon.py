"""python manage.py seed_cupidon — initialise (ou met à jour) tout le contenu. Idempotent."""
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from apps.core.models import SiteSettings
from apps.invitations.models import Invitation
from apps.questionnaire.models import Chapter, Question, QuestionOption
from apps.responses.models import ResponseSession

AUTRE = None  # « Autre » est géré par allow_other

CHAPTERS = [
    ("I", "L’univers secret d’Awa", "Où l’on tente, avec la plus grande délicatesse, de cartographier les goûts d’une personne remarquable."),
    ("II", "Les péchés mignons", "Section gastronomique. Chaque information sera traitée avec le sérieux d’un chef étoilé."),
    ("III", "Les petits plaisirs de la vie", "Musique, films, temps libre : ces petits indices qui en disent long."),
    ("IV", "L’art d’une belle sortie", "Le bureau s’intéresse désormais à la logistique… de manière purement hypothétique, bien entendu."),
    ("V", "Les affaires du cœur", "Section classée hautement confidentielle. Cupidon a retiré ses lunettes par discrétion."),
    ("VI", "Le dossier Kane", "Après avoir étudié votre univers, notre bureau souhaiterait maintenant recueillir quelques informations concernant le principal suspect de cette affaire : Monsieur Kane."),
]

SW = {"Noir": "#1f1b1b", "Blanc": "#fbf8f2", "Rose": "#e7a3b4", "Rouge": "#b3243a", "Bleu": "#2e5c8a",
      "Vert": "#3f7a55", "Violet": "#6b4a8c", "Beige": "#d9c3a0", "Marron": "#6e4a33"}

# (chapitre, clé, catégorie, type, titre, introduction, options, autre, facultative, placeholder)
QUESTIONS = [
    (0, "couleurs", "colors", "multi", "Quelle est ta couleur préférée ?",
     "Le bureau souhaite savoir quelles teintes accompagnent vos humeurs. Plusieurs couleurs peuvent être déclarées sans pénalité.",
     [(c, SW[c]) for c in ["Noir", "Blanc", "Rose", "Rouge", "Bleu", "Vert", "Violet", "Beige", "Marron"]], True, False, ""),
    (0, "style", "style", "multi", "Quel style vestimentaire apprécies-tu le plus ?",
     "Simple curiosité professionnelle. Le suspect affirme vouloir être à la hauteur.",
     ["Élégant", "Décontracté", "Classique", "Traditionnel", "Chic", "Minimaliste", "Streetwear"], True, False, ""),
    (0, "parfum", "perfume", "multi", "Quel genre de parfum apprécies-tu ?",
     "Les meilleurs souvenirs ont souvent une odeur. Cupidon prend des notes… de tête, de cœur et de fond.",
     ["Doux", "Sucré", "Fruité", "Boisé", "Frais", "Oriental", "Je n’ai pas de préférence"], True, False, ""),
    (1, "plats", "food", "multi", "Quels sont tes plats préférés ?",
     "Question d’intérêt national. Toute omission pourrait entraîner un repas décevant.",
     ["Tô", "Riz au gras", "Tieb", "Poulet braisé", "Brochettes", "Pizza", "Burger", "Shawarma", "Pâtes"], True, False, ""),
    (1, "gourmandises", "sweets", "multi", "Quelles gourmandises pourraient te faire sourire ?",
     "Le bureau rappelle qu’un sourire obtenu grâce au chocolat reste un sourire parfaitement valable.",
     ["Chocolat", "Pâtisserie", "Glace", "Crêpes", "Gaufres", "Gâteau", "Bonbons", "Fruits"], True, False, ""),
    (1, "boissons", "drinks", "multi", "Quelles boissons préfères-tu ?",
     "Bissap ou milkshake ? Le dossier ne juge pas, il consigne.",
     ["Jus de bissap", "Jus de gingembre", "Jus de mangue", "Cocktail sans alcool", "Milkshake", "Smoothie", "Thé", "Café"], True, False, ""),
    (1, "commande-ideale", "restaurant", "short", "Quelle serait ta commande idéale dans un restaurant ?",
     "Entrée, plat, dessert… ou directement le dessert. Le bureau respecte toutes les stratégies.",
     [], False, False, "Par exemple : poulet braisé, frites, et un grand jus de bissap…"),
    (2, "musique", "music", "multi", "Quels genres de musique apprécies-tu ?",
     "Afin d’éviter toute faute de goût lors d’une éventuelle bande-son.",
     ["Afrobeats", "R&B", "Rap", "Musique malienne", "Jazz", "Musique romantique", "Gospel", "Musique traditionnelle"], True, False, ""),
    (2, "temps-libre", "leisure", "multi", "Que préfères-tu faire pendant ton temps libre ?",
     "Dormir est une activité tout à fait honorable. Le bureau le confirme officiellement.",
     ["Lire", "Regarder des films", "Écouter de la musique", "Dormir", "Cuisiner", "Sortir", "Voyager", "Faire du shopping", "Discuter"], True, False, ""),
    (2, "films", "films", "multi", "Quels genres de films ou séries aimes-tu ?",
     "Pour savoir s’il faut prévoir des mouchoirs, du pop-corn, ou les deux.",
     ["Romance", "Comédie", "Action", "Drame", "Fantastique", "Thriller", "Documentaire", "Animation"], True, False, ""),
    (2, "journee-parfaite", "perfect_day", "long", "À quoi ressemblerait ta journée parfaite ?",
     "Du réveil jusqu’au coucher. Prends ton temps, la plume de Cupidon ne s’use jamais.",
     [], False, False, "Ma journée parfaite commencerait par…"),
    (3, "sorties", "outings", "cards", "Quels types de sorties te feraient plaisir ?",
     "Le bureau a préparé quelques cartes. Sélectionnez toutes celles qui vous font envie.",
     [("Dîner dans un restaurant élégant", "dinner"), ("Sortie au cinéma", "cinema"), ("Promenade au coucher du soleil", "sunset"),
      ("Pique-nique", "picnic"), ("Sortie autour d’une glace", "icecream"), ("Café et longues conversations", "coffee"),
      ("Shopping", "shop"), ("Découverte d’un nouvel endroit", "compass"), ("Activité amusante à deux", "duo"),
      ("Sortie surprise", "gift")], True, False, ""),
    (3, "moment", "timing", "cards", "À quel moment préfères-tu sortir ?",
     "Les lève-tôt et les oiseaux de nuit sont accueillis avec la même bienveillance.",
     [("Matin", "sunrise"), ("Après-midi", "sun"), ("Coucher du soleil", "sunset"), ("Soirée", "moon"), ("Peu importe", "infinity")], False, False, ""),
    (3, "ambiance", "ambiance", "cards", "Dans quelle ambiance te sentirais-tu le mieux ?",
     "L’atmosphère compte autant que la compagnie. Enfin… presque autant.",
     [("Calme et intime", "candle"), ("Élégante", "glass"), ("Animée et festive", "music"), ("En pleine nature", "leaf"),
      ("Avec une belle vue", "view"), ("Simple et chaleureuse", "home")], False, False, ""),
    (3, "organisation", "organisation", "single", "Comment aimerais-tu qu’une sortie soit organisée ?",
     "Une seule réponse possible. Cupidon déteste les plans B.",
     [("Tout planifier ensemble", "", "ensemble"), ("Être totalement surprise", "", "surprise"),
      ("Connaître uniquement le lieu", "", "lieu"), ("Laisser l’autre personne organiser avec quelques indications", "", "indications")], False, False, ""),
    (3, "lieu-bamako", "places", "short", "Existe-t-il un endroit à Bamako que tu aimerais découvrir ?",
     "Un lieu, un quartier, une terrasse dont tout le monde parle… Question facultative.", [], False, True, "Un endroit qui te fait envie…"),
    (4, "attentions", "attentions", "multi", "Quelles petites attentions te touchent le plus ?",
     "Ce sont souvent les plus petites choses qui occupent la plus grande place.",
     ["Les messages attentionnés", "Les lettres manuscrites", "Les cadeaux personnalisés", "Les surprises", "Les compliments sincères",
      "Le temps passé ensemble", "Les appels inattendus", "Les actes de bienveillance", "Une personne qui se souvient des petits détails"], False, False, ""),
    (4, "qualites", "qualities", "multi", "Quelles qualités apprécies-tu chez un homme ?",
     "Le suspect lit par-dessus l’épaule de Cupidon. Il a été prié de se retirer.",
     ["Sincérité", "Intelligence", "Humour", "Ambition", "Respect", "Attention", "Patience", "Générosité", "Fidélité", "Maturité"], True, False, ""),
    (4, "rendez-vous-reussi", "romance", "long", "Quelle serait pour toi la définition d’un rendez-vous réussi ?",
     "Le bureau ne cherche pas la perfection. Seulement votre définition.", [], False, False, "Un rendez-vous réussi, c’est…"),
    (4, "illuminer", "smile", "short", "Quelle petite chose pourrait facilement illuminer ta journée ?",
     "Indice précieux. Classé immédiatement « à retenir absolument ».", [], False, False, "Une petite chose qui me fait sourire…"),
    (5, "premiere-impression", "kane_impression", "short", "Quelle a été ta première impression de moi ?",
     "Le suspect affirme être prêt à tout entendre. Le bureau a quelques doutes.", [], False, False, "Honnêtement, au début, j’ai pensé que…"),
    (5, "me-decrire", "kane_traits", "multi", "Comment me décrirais-tu ?",
     "Plusieurs adjectifs autorisés. Même « un peu bizarre ». Surtout « un peu bizarre ».",
     ["Drôle", "Ambitieux", "Intelligent", "Mystérieux", "Attentionné", "Bavard", "Sérieux", "Romantique", "Un peu bizarre", "Difficile à cerner"], True, False, ""),
    (5, "note-seduction", "kane_score", "scale", "Sur une échelle de 0 à 10, comment évaluerais-tu mes talents de séducteur ?",
     "Évaluation strictement confidentielle. Le suspect a promis de ne pas pleurer.", [], False, False, ""),
    (5, "question-pour-kane", "kane_question", "short", "Quelle question aimerais-tu me poser ?",
     "Le suspect s’engage à répondre sous serment. Question facultative.", [], False, True, "Ma question pour Monsieur Kane…"),
    (5, "a-savoir", "about_her", "long", "Y a-t-il quelque chose que tu aimerais que je sache à ton sujet ?",
     "Le mot de la fin vous appartient. Facultatif, mais précieux.", [], False, True, "J’aimerais que tu saches que…"),
]


class Command(BaseCommand):
    help = "Crée ou met à jour les chapitres, les 25 clauses, les textes et l’invitation d’Awa Keita."

    def add_arguments(self, parser):
        parser.add_argument("--recipient", default="Awa Keita")
        parser.add_argument("--sender", default="Kane")

    @transaction.atomic
    def handle(self, *args, **opts):
        SiteSettings.load()
        chapters = []
        for i, (num, title, desc) in enumerate(CHAPTERS, start=1):
            ch, _ = Chapter.objects.update_or_create(numeral=num, defaults={"title": title, "description": desc, "order": i * 10})
            chapters.append(ch)

        created = 0
        for order, (ch, key, cat, qtype, title, intro, options, other, optional, ph) in enumerate(QUESTIONS, start=1):
            q, was_created = Question.objects.update_or_create(key=key, defaults={
                "chapter": chapters[ch], "category": cat, "question_type": qtype, "title": title, "introduction": intro,
                "order": order * 10, "allow_other": other, "is_required": not optional, "placeholder": ph,
            })
            created += was_created
            for k, opt in enumerate(options, start=1):
                if isinstance(opt, str):
                    label, icon, value = opt, "", ""
                elif len(opt) == 2:
                    (label, icon), value = opt, ""
                else:
                    label, icon, value = opt
                value = value or slugify(label)[:80]
                QuestionOption.objects.update_or_create(question=q, value=value,
                                                        defaults={"label": label, "icon": icon, "order": k * 10})

        inv = Invitation.objects.filter(recipient_name=opts["recipient"]).order_by("created_at").first()
        if not inv:
            inv = Invitation.objects.create(recipient_name=opts["recipient"], sender_name=opts["sender"])
        ResponseSession.for_invitation(inv)

        self.stdout.write(self.style.SUCCESS(
            f"{len(chapters)} chapitres, {len(QUESTIONS)} clauses ({created} nouvelles), réglages prêts."))
        self.stdout.write("Lien privé à envoyer :")
        self.stdout.write(self.style.WARNING(f"  {settings.SITE_URL}{inv.get_absolute_url()}"))
