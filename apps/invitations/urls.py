from django.urls import path

from . import views

app_name = "invitations"
urlpatterns = [
    path("invitation/<str:token>/", views.experience, name="experience"),
    path("invitation/<str:token>/api/progress/", views.api_progress, name="api_progress"),
    path("invitation/<str:token>/api/submit/", views.api_submit, name="api_submit"),
    path("invitation/<str:token>/api/decision/", views.api_decision, name="api_decision"),
]
