from django.http import HttpResponse
from django.shortcuts import render


def home(request):
    """Page publique neutre : rien n'est accessible sans lien privé."""
    return render(request, "public/home.html")


def robots(request):
    return HttpResponse("User-agent: *\nDisallow: /\n", content_type="text/plain")


def not_found(request, exception=None):
    return render(request, "public/not_found.html", status=404)
