import json

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from apps.core.models import SiteSettings
from apps.invitations.models import Invitation
from apps.questionnaire.models import Chapter, Question
from apps.responses.models import Answer, FinalDecision, ResponseSession


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_cupidon", stdout=open("/dev/null", "w"))
        cls.inv = Invitation.objects.get()
        cls.admin = get_user_model().objects.create_user("kane", password="motdepasse-test-123")

    def setUp(self):
        self.c = Client(enforce_csrf_checks=False)

    def url(self, name):
        return reverse(f"invitations:{name}", args=[self.inv.token])

    def post(self, name, data, client=None):
        return (client or self.c).post(self.url(name), json.dumps(data), content_type="application/json")

    def q(self, key):
        return Question.objects.get(key=key)

    def opt(self, key, value):
        return self.q(key).options.get(value=value).pk

    def login(self):
        self.c.login(username="kane", password="motdepasse-test-123")


class SeedTests(Base):
    def test_seed_is_idempotent(self):
        call_command("seed_cupidon", stdout=open("/dev/null", "w"))
        self.assertEqual(Chapter.objects.count(), 6)
        self.assertEqual(Question.objects.count(), 25)
        self.assertEqual(Invitation.objects.count(), 1)
        self.assertEqual(self.q("couleurs").options.count(), 9)


class InvitationTests(Base):
    def test_valid_link_renders_experience(self):
        r = self.c.get(self.url("experience"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "cupidon-config")
        self.assertContains(r, "Strictement confidentiel")
        self.assertEqual(r["X-Robots-Tag"], "noindex, nofollow, noarchive")

    def test_unknown_token_is_404(self):
        r = self.c.get("/invitation/nimportequoi/")
        self.assertEqual(r.status_code, 404)

    def test_disabled_link_is_404(self):
        self.inv.is_active = False
        self.inv.save()
        self.assertEqual(self.c.get(self.url("experience")).status_code, 404)

    def test_token_is_long_and_unique(self):
        other = Invitation.objects.create(recipient_name="X", sender_name="Y")
        self.assertGreaterEqual(len(other.token), 30)
        self.assertNotEqual(other.token, self.inv.token)

    def test_regenerated_token_invalidates_old_link(self):
        old = self.url("experience")
        self.inv.regenerate_token()
        self.assertEqual(self.c.get(old).status_code, 404)

    def test_csrf_is_enforced_on_api(self):
        strict = Client(enforce_csrf_checks=True)
        r = self.post("api_submit", {"consent": False}, client=strict)
        self.assertEqual(r.status_code, 403)


class ProgressTests(Base):
    def test_progress_updates_status_and_current_question(self):
        self.post("api_progress", {"event": "opened"})
        s = ResponseSession.objects.get()
        self.assertEqual(s.status, "opened")
        qid = self.q("plats").pk
        self.post("api_progress", {"event": "started", "question": qid})
        s.refresh_from_db()
        self.assertEqual(s.status, "started")
        self.assertEqual(s.current_question_id, qid)

    def test_progress_never_goes_backwards(self):
        self.post("api_progress", {"event": "started"})
        self.post("api_progress", {"event": "opened"})
        self.assertEqual(ResponseSession.objects.get().status, "started")

    def test_no_answer_is_stored_before_consent(self):
        self.post("api_progress", {"event": "started"})
        self.assertEqual(Answer.objects.count(), 0)


class SubmitTests(Base):
    def full_payload(self):
        return [
            {"question": self.q("couleurs").pk, "options": [self.opt("couleurs", "rose"), self.opt("couleurs", "beige")], "other": "Doré"},
            {"question": self.q("organisation").pk, "options": [self.opt("organisation", "surprise")]},
            {"question": self.q("commande-ideale").pk, "text": "  Poulet braisé et bissap  "},
            {"question": self.q("note-seduction").pk, "number": 8},
            {"question": self.q("lieu-bamako").pk, "skipped": True},
        ]

    def test_multiple_choice_free_text_scale_and_skip(self):
        r = self.post("api_submit", {"consent": True, "answers": self.full_payload()})
        self.assertEqual(r.status_code, 200, r.content)
        s = ResponseSession.objects.get()
        self.assertTrue(s.consent_to_share)
        self.assertEqual(s.status, "completed")
        colors = Answer.objects.get(question__key="couleurs")
        self.assertEqual(sorted(o.label for o in colors.selected_options.all()), ["Beige", "Rose"])
        self.assertEqual(colors.other_answer, "Doré")
        self.assertEqual(Answer.objects.get(question__key="commande-ideale").text_answer, "Poulet braisé et bissap")
        self.assertEqual(Answer.objects.get(question__key="note-seduction").numeric_answer, 8)
        self.assertTrue(Answer.objects.get(question__key="lieu-bamako").is_skipped)

    def test_resubmission_updates_without_duplicates(self):
        self.post("api_submit", {"consent": True, "answers": self.full_payload()})
        payload = [{"question": self.q("note-seduction").pk, "number": 10}]
        self.post("api_submit", {"consent": True, "answers": payload})
        self.assertEqual(Answer.objects.filter(question__key="note-seduction").count(), 1)
        self.assertEqual(Answer.objects.get(question__key="note-seduction").numeric_answer, 10)

    def test_refusing_to_share_stores_nothing(self):
        self.post("api_submit", {"consent": True, "answers": self.full_payload()})
        r = self.post("api_submit", {"consent": False, "answers": self.full_payload()})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Answer.objects.count(), 0)
        self.assertIs(ResponseSession.objects.get().consent_to_share, False)

    def test_consent_must_be_explicit(self):
        r = self.post("api_submit", {"answers": self.full_payload()})
        self.assertEqual(r.status_code, 400)

    def test_invalid_option_is_rejected(self):
        bad = [{"question": self.q("couleurs").pk, "options": [self.opt("plats", "pizza")]}]
        r = self.post("api_submit", {"consent": True, "answers": bad})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Answer.objects.count(), 0)

    def test_single_choice_accepts_one_answer_only(self):
        q = self.q("organisation")
        bad = [{"question": q.pk, "options": [o.pk for o in q.options.all()[:2]]}]
        self.assertEqual(self.post("api_submit", {"consent": True, "answers": bad}).status_code, 400)

    def test_scale_must_be_between_0_and_10(self):
        bad = [{"question": self.q("note-seduction").pk, "number": 11}]
        self.assertEqual(self.post("api_submit", {"consent": True, "answers": bad}).status_code, 400)

    def test_text_length_is_limited(self):
        bad = [{"question": self.q("commande-ideale").pk, "text": "x" * 5000}]
        self.assertEqual(self.post("api_submit", {"consent": True, "answers": bad}).status_code, 400)

    def test_inactive_question_is_rejected(self):
        q = self.q("plats")
        q.is_active = False
        q.save()
        bad = [{"question": q.pk, "options": []}]
        self.assertEqual(self.post("api_submit", {"consent": True, "answers": bad}).status_code, 400)

    def test_malformed_json(self):
        r = self.c.post(self.url("api_submit"), "pas du json", content_type="application/json")
        self.assertEqual(r.status_code, 400)


class DecisionTests(Base):
    def test_accept_generates_certificate(self):
        r = self.post("api_decision", {"decision": "yes"})
        data = r.json()
        self.assertEqual(r.status_code, 200)
        self.assertTrue(data["certificate_number"].startswith("CUP-"))
        self.assertTrue(data["date"])
        d = FinalDecision.objects.get()
        self.assertEqual(d.decision, "yes")
        self.assertEqual(d.certificate_number, data["certificate_number"])

    def test_refusal_is_recorded_without_certificate(self):
        r = self.post("api_decision", {"decision": "no"})
        self.assertEqual(r.status_code, 200)
        d = FinalDecision.objects.get()
        self.assertEqual(d.decision, "no")
        self.assertIsNone(d.certificate_number)

    def test_one_decision_per_session(self):
        self.post("api_decision", {"decision": "no"})
        self.post("api_decision", {"decision": "yes"})
        self.assertEqual(FinalDecision.objects.count(), 1)
        self.assertEqual(FinalDecision.objects.get().decision, "yes")

    def test_invalid_decision(self):
        self.assertEqual(self.post("api_decision", {"decision": "peut-etre"}).status_code, 400)

    def test_decision_is_restored_on_revisit(self):
        self.post("api_decision", {"decision": "yes"})
        r = self.c.get(self.url("experience"))
        self.assertContains(r, '"decision": "yes"')


class DashboardAccessTests(Base):
    PAGES = ["home", "profile", "assistant", "responses", "export_csv", "export_json", "print", "questions", "settings", "invitations"]

    def test_all_pages_require_login(self):
        for name in self.PAGES:
            r = self.c.get(reverse(f"dashboard:{name}"))
            self.assertEqual(r.status_code, 302, name)
            self.assertIn("/bureau-cupidon/connexion/", r["Location"])

    def test_answers_are_never_visible_publicly(self):
        SubmitTests.full_payload  # noqa: B018
        self.post("api_submit", {"consent": True, "answers": [
            {"question": self.q("commande-ideale").pk, "text": "SECRET-ANSWER"}]})
        for url in ["/", self.url("experience"), "/bureau-cupidon/reponses/export.json"]:
            self.assertNotContains(self.c.get(url, follow=True), "SECRET-ANSWER")

    def test_logged_in_pages_render(self):
        self.login()
        for name in self.PAGES:
            self.assertEqual(self.c.get(reverse(f"dashboard:{name}")).status_code, 200, name)

    def test_login_flow(self):
        r = self.c.post(reverse("dashboard:login"), {"username": "kane", "password": "motdepasse-test-123"})
        self.assertRedirects(r, reverse("dashboard:home"))


class DashboardFeatureTests(Base):
    def setUp(self):
        super().setUp()
        self.post("api_submit", {"consent": True, "answers": [
            {"question": self.q("sorties").pk, "options": [self.opt("sorties", "sortie-au-cinema")]},
            {"question": self.q("plats").pk, "options": [self.opt("plats", "tieb")]},
            {"question": self.q("organisation").pk, "options": [self.opt("organisation", "lieu")]},
            {"question": self.q("note-seduction").pk, "number": 9},
        ]})
        self.post("api_decision", {"decision": "yes"})
        self.login()

    def test_profile_and_assistant_use_only_real_answers(self):
        r = self.c.get(reverse("dashboard:profile"))
        self.assertContains(r, "Tieb")
        self.assertNotContains(r, "Pizza")
        r = self.c.get(reverse("dashboard:assistant"))
        self.assertContains(r, "Sortie au cinéma")
        self.assertContains(r, "uniquement le lieu")
        self.assertNotContains(r, "Burger")

    def test_dashboard_shows_decision_and_score(self):
        r = self.c.get(reverse("dashboard:home"))
        self.assertContains(r, "9/10")
        self.assertContains(r, "Oui")

    def test_exports(self):
        r = self.c.get(reverse("dashboard:export_csv"))
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("Tieb", r.content.decode("utf-8"))
        data = json.loads(self.c.get(reverse("dashboard:export_json")).content)
        self.assertEqual(data["decision"], "Oui, avec plaisir")
        self.assertEqual(len(data["reponses"]), 4)

    def test_filter_by_chapter(self):
        ch = self.q("plats").chapter
        r = self.c.get(reverse("dashboard:responses"), {"chapitre": ch.pk})
        self.assertContains(r, "Tieb")
        self.assertNotContains(r, "Sortie au cinéma")

    def test_delete_answers_requires_confirmation(self):
        s = ResponseSession.objects.get()
        self.c.post(reverse("dashboard:delete_answers", args=[s.pk]))
        self.assertEqual(Answer.objects.count(), 4)
        self.c.post(reverse("dashboard:delete_answers", args=[s.pk]), {"confirm": "on"})
        self.assertEqual(Answer.objects.count(), 0)

    def test_reset_session(self):
        s = ResponseSession.objects.get()
        self.c.post(reverse("dashboard:reset_session", args=[s.pk]), {"confirm": "on"})
        self.assertEqual(FinalDecision.objects.count(), 0)
        self.assertEqual(ResponseSession.objects.get().status, "not_opened")


class QuestionnaireEditTests(Base):
    def setUp(self):
        super().setUp()
        self.login()

    def test_create_question_with_options(self):
        ch = Chapter.objects.first()
        data = {
            "chapter": ch.pk, "title": "Ton dessert préféré ?", "introduction": "", "question_type": "single",
            "category": "sweets", "placeholder": "", "is_active": "on", "key": "",
            "options-TOTAL_FORMS": "3", "options-INITIAL_FORMS": "0", "options-MIN_NUM_FORMS": "0", "options-MAX_NUM_FORMS": "1000",
            "options-0-label": "Thiakry", "options-0-value": "", "options-0-icon": "", "options-0-order": "1",
            "options-1-label": "Glace", "options-1-value": "", "options-1-icon": "", "options-1-order": "2",
            "options-2-label": "", "options-2-value": "", "options-2-icon": "", "options-2-order": "",
        }
        r = self.c.post(reverse("dashboard:question_new"), data)
        self.assertEqual(r.status_code, 302, r.content[:2000])
        q = Question.objects.get(title="Ton dessert préféré ?")
        self.assertEqual(q.options.count(), 2)
        self.assertEqual(q.key, "ton-dessert-prefere")

    def test_toggle_and_reorder(self):
        q1, q2 = list(Question.objects.filter(chapter__numeral="I").order_by("order"))[:2]
        self.c.post(reverse("dashboard:question_move", args=[q2.pk, "haut"]))
        q1.refresh_from_db()
        q2.refresh_from_db()
        self.assertLess(q2.order, q1.order)
        self.c.post(reverse("dashboard:question_toggle", args=[q1.pk]))
        q1.refresh_from_db()
        self.assertFalse(q1.is_active)
        r = self.c.get(self.url("experience"))
        self.assertNotContains(r, q1.title.replace("’", "\\u2019"))

    def test_edit_site_texts(self):
        data = {f.name: getattr(SiteSettings.load(), f.name) for f in SiteSettings._meta.fields if f.name not in {"id", "updated_at"}}
        data["final_question"] = "Un café ensemble, un de ces jours ?"
        data = {k: ("on" if v is True else v) for k, v in data.items() if v is not False}
        self.c.post(reverse("dashboard:settings"), data)
        self.assertContains(self.c.get(self.url("experience")), "Un café ensemble")

    def test_invitation_management(self):
        self.c.post(reverse("dashboard:invitations"), {"recipient_name": "Awa Keita", "sender_name": "Kane", "is_active": "on"})
        self.assertEqual(Invitation.objects.count(), 2)
        inv = Invitation.objects.first()
        self.c.post(reverse("dashboard:invitation_action", args=[inv.pk, "basculer"]))
        inv.refresh_from_db()
        self.assertFalse(inv.is_active)
