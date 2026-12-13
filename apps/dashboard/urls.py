from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "dashboard"
urlpatterns = [
    path("connexion/", views.LoginView.as_view(), name="login"),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.home, name="home"),
    path("profil/", views.profile, name="profile"),
    path("assistant/", views.assistant, name="assistant"),
    path("reponses/", views.responses, name="responses"),
    path("reponses/export.csv", views.export_csv, name="export_csv"),
    path("reponses/export.json", views.export_json, name="export_json"),
    path("reponses/fiche/", views.print_summary, name="print"),
    path("dossiers/<int:pk>/supprimer-reponses/", views.delete_answers, name="delete_answers"),
    path("dossiers/<int:pk>/reinitialiser/", views.reset_session, name="reset_session"),
    path("questionnaire/", views.questions, name="questions"),
    path("questionnaire/nouvelle/", views.question_edit, name="question_new"),
    path("questionnaire/<int:pk>/", views.question_edit, name="question_edit"),
    path("questionnaire/<int:pk>/supprimer/", views.question_delete, name="question_delete"),
    path("questionnaire/<int:pk>/basculer/", views.question_toggle, name="question_toggle"),
    path("questionnaire/<int:pk>/<str:direction>/", views.question_move, name="question_move"),
    path("chapitres/nouveau/", views.chapter_edit, name="chapter_new"),
    path("chapitres/<int:pk>/", views.chapter_edit, name="chapter_edit"),
    path("chapitres/<int:pk>/supprimer/", views.chapter_delete, name="chapter_delete"),
    path("chapitres/<int:pk>/<str:direction>/", views.chapter_move, name="chapter_move"),
    path("reglages/", views.site_settings, name="settings"),
    path("invitations/", views.invitations, name="invitations"),
    path("invitations/<int:pk>/<str:action>/", views.invitation_action, name="invitation_action"),
]
