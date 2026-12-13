# Le Contrat de Cupidon — L’affaire Awa Keita

Une expérience web romantique et humoristique en forme de contrat : une enveloppe scellée, une lettre, 25 clauses réparties en 6 chapitres, puis l'Article 26 (la proposition de rendez-vous) et un certificat officiel si la réponse est oui.

Le projet comprend aussi un back-office privé, `/bureau-cupidon/`, qui sert à consulter les réponses, préparer le rendez-vous et modifier le questionnaire.

Stack : Django 5.2, SQLite, HTML/CSS/JavaScript vanilla. Le projet ne dépend d'aucun service externe payant ni d'aucun outil de suivi.

---

## Lancer en local

```bash
cd contrat_cupidon
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # puis mettez DJANGO_DEBUG=True pour le local
python manage.py migrate
python manage.py seed_cupidon # crée les 25 clauses + affiche le lien privé
python manage.py createsuperuser
python manage.py runserver
```

- Expérience d'Awa : le lien affiché par `seed_cupidon` (`/invitation/<token>/`).
- Back-office : <http://127.0.0.1:8000/bureau-cupidon/>
- Tests : `DJANGO_TESTING=1 python manage.py test tests`

---

## Déploiement sur PythonAnywhere (offre gratuite)

Remplacez `VOTREPSEUDO` par votre nom d'utilisateur PythonAnywhere.

### 1. Envoyer le code
Dans une console **Bash** sur PythonAnywhere, vous avez deux possibilités :
- avec Git : `git clone https://github.com/Kane005005/Burocupidon.git contrat_cupidon` ;
- sans Git : envoyez un zip du dossier (sans `.venv`, `db.sqlite3` ni `.env`) depuis l'onglet **Files**, puis lancez `unzip contrat_cupidon.zip`.

### 2. Environnement virtuel
```bash
cd ~/contrat_cupidon
python3.13 -m venv ~/.virtualenvs/cupidon
source ~/.virtualenvs/cupidon/bin/activate
pip install -r requirements.txt
```
(Python 3.10 ou plus récent fonctionne aussi.)

### 3. Variables d'environnement
```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"   # copiez le résultat
nano .env
```
Remplissez le fichier ainsi :
```
DJANGO_SECRET_KEY=<la clé générée>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=VOTREPSEUDO.pythonanywhere.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://VOTREPSEUDO.pythonanywhere.com
SITE_URL=https://VOTREPSEUDO.pythonanywhere.com
```

### 4. Base de données, contenu et compte administrateur
```bash
python manage.py migrate
python manage.py seed_cupidon         # note le lien privé affiché
python manage.py createsuperuser      # choisissez un mot de passe solide
python manage.py collectstatic --noinput
```

### 5. Application web
Dans l'onglet **Web**, cliquez sur **Add a new web app**, puis choisissez **Manual configuration** et **Python 3.13**.
- **Virtualenv** : `/home/VOTREPSEUDO/.virtualenvs/cupidon`
- **Source code** : `/home/VOTREPSEUDO/contrat_cupidon`
- **WSGI configuration file** : remplacez son contenu par celui de [`deploy/pythonanywhere_wsgi.py`](deploy/pythonanywhere_wsgi.py) (avec votre pseudo).
- **Static files** : URL `/static/`, dossier `/home/VOTREPSEUDO/contrat_cupidon/staticfiles`
- **Security** : activez **Force HTTPS**. Le HTTPS est inclus gratuitement sur `*.pythonanywhere.com`.
- Cliquez sur **Reload**.

### 6. Vérifier puis envoyer le lien
1. Ouvrez `https://VOTREPSEUDO.pythonanywhere.com/bureau-cupidon/` et connectez-vous.
2. Dans **Invitations**, copiez le lien privé. Testez-le vous-même jusqu'à la lettre, sans répondre.
3. Envoyez-le à Awa.

> ⚠️ L'offre gratuite de PythonAnywhere désactive le site s'il n'est pas prolongé : allez dans **Web**, puis cliquez sur **Run until 3 months from today**.

### Mettre à jour le site
```bash
cd ~/contrat_cupidon && git pull   # ou ré-uploadez les fichiers
source ~/.virtualenvs/cupidon/bin/activate
python manage.py migrate && python manage.py collectstatic --noinput
```
Terminez en cliquant sur **Reload** dans l'onglet Web.

### Sauvegarder la base
```bash
bash deploy/backup.sh      # crée backups/db-AAAAMMJJ-HHMMSS.sqlite3 (14 dernières gardées)
```
Pour une sauvegarde automatique, ajoutez cette commande dans l'onglet **Tasks** (une tâche quotidienne est gratuite) : `bash /home/VOTREPSEUDO/contrat_cupidon/deploy/backup.sh`.
Pour restaurer une sauvegarde, copiez le fichier voulu sur `db.sqlite3`, puis cliquez sur **Reload**.

---

## Confidentialité : ce qui est enregistré

- Les réponses restent **sur le téléphone d'Awa** (stockage local du navigateur) tant qu'elle n'a pas coché la case de consentement et cliqué sur « Transmettre ».
- Si elle choisit **« Continuer sans transmettre »**, rien n'est enregistré côté serveur, et une éventuelle transmission précédente est effacée.
- Le serveur reçoit uniquement l'avancement du dossier (ouvert, commencé, numéro de la clause en cours) et la décision finale qu'elle a confirmée.
- Rien d'autre n'est collecté : ni mouvements de souris, ni tentatives sur le bouton « Non », ni localisation, ni outil de suivi.
- Toutes les pages portent `noindex` (balise meta, en-tête `X-Robots-Tag` et `robots.txt`).
- Les liens d'invitation utilisent un jeton aléatoire de 192 bits. Vous pouvez désactiver ou régénérer un lien depuis le back-office.

## Back-office `/bureau-cupidon/`

| Page | Contenu |
|---|---|
| Tableau de bord | État du dossier, progression, réponses/passées, décision, note de séduction, lien privé |
| Profil d'Awa | Réponses regroupées par thème, sous forme de badges |
| Assistant rendez-vous | Plan construit par des règles locales, sans IA ; rien n'est inventé |
| Réponses | Filtre par chapitre, export CSV/JSON, fiche imprimable, suppression et réinitialisation (avec confirmation) |
| Questionnaire | Créer, modifier, supprimer, réordonner et activer/désactiver les clauses et les chapitres, modifier les options et les icônes |
| Invitations | Créer, copier, désactiver et régénérer les liens |
| Textes & réglages | Lettre, invitation finale, certificat, message de refus, messages de Cupidon, animations |

## Structure

```
contrat_cupidon/
├── config/            réglages, urls, wsgi
├── apps/
│   ├── core/          SiteSettings, noindex, commande seed_cupidon
│   ├── invitations/   liens privés + expérience publique + API JSON
│   ├── questionnaire/ Chapter, Question, QuestionOption
│   ├── responses/     ResponseSession, Answer, FinalDecision + validation
│   └── dashboard/     back-office + moteur de recommandations
├── templates/{public,dashboard,components}/
├── static/{css,js}/
├── deploy/            WSGI PythonAnywhere + script de sauvegarde
└── tests/             39 tests
```

---

*Développé avec du Python, quelques lignes de JavaScript et une quantité juridiquement discutable de romantisme.*
— Kane, avec la complicité de Cupidon.
