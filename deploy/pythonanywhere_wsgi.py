# Contenu à coller dans le fichier WSGI de PythonAnywhere
# (onglet Web > "WSGI configuration file"), en remplaçant VOTREPSEUDO.
import os
import sys

path = "/home/VOTREPSEUDO/contrat_cupidon"
if path not in sys.path:
    sys.path.insert(0, path)

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"  # le fichier .env du projet est chargé automatiquement

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
