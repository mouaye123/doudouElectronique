# Doudou Électronique — Backend Django

Site vitrine dynamique pour la boutique **Doudou Électronique** (Côte d’Ivoire) :
ordinateurs, batteries, chargeurs et services de maintenance informatique.
Le catalogue, les services et les coordonnées sont gérés depuis une administration
Django protégée ; le public consulte les pages rendues côté serveur et passe
commande uniquement sur WhatsApp (pas de panier ni de paiement en ligne).

- Site : https://doudouelectronique.com
- Téléphone / WhatsApp : 07 48 42 66 07 (`https://wa.me/2250748426607`)
- E-mail : contact@doudouelectronique.com

## Prérequis

- Python 3.12 ou plus récent
- Django 6.1 (LTS/stable au moment de la rédaction) et Pillow 13 (voir `requirements.txt`)
- SQLite (fourni avec Python, aucune base externe n’est nécessaire)

## Installation

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS

pip install -r requirements.txt

cp .env.example .env           # facultatif en développement (valeurs par défaut utilisables)
python manage.py migrate
python manage.py creer_gerant  # crée le compte Gérant unique (gérant / Gérant2024!)
python manage.py loaddata_demo # jeu de démonstration : 3 catégories, 5 marques, 15 produits, 6 services
python manage.py runserver
```

Adresses :

- Site public : http://127.0.0.1:8000/
- Catalogue : http://127.0.0.1:8000/catalogue/
- Services : http://127.0.0.1:8000/services/
- Contact : http://127.0.0.1:8000/contact/
- Plan du site : http://127.0.0.1:8000/sitemap.xml
- Administration : http://127.0.0.1:8000/admin-secret-2024/ (l’URL est réglable via `ADMIN_URL`)

> Changez le mot de passe par défaut du compte Gérant dès la mise en ligne :
> `python manage.py changepassword gerant`.

## Administration : deux niveaux d’accès

| Rôle | Création | Accès |
| --- | --- | --- |
| **Superuser** | `python manage.py createsuperuser` | Accès total (utilisateurs, groupes, boutique). |
| **Gérant** (unique) | `python manage.py creer_gerant` | Accès à l’application `boutique` uniquement : catalogue, services, paramètres, demandes de dépannage et messages. |

- `creer_gerant` refuse si un compte Gérant (membre du groupe « Gérant ») existe déjà,
  si le nom d’utilisateur est pris ou si le mot de passe est trop faible.
  Options : `--username` (défaut `gerant`), `--password` (défaut `Gérant2024!`), `--email`.
- Les paramètres de la boutique (`ParametresBoutique`) sont un **singleton** (clé 1) :
  la liste de l’administration redirige vers l’unique fiche modifiable.
- L’URL `/admin/` par défaut n’existe pas : l’administration n’est servie que sur `ADMIN_URL`.
- Dans l’administration : actions « marquer comme lu », « marquer comme répondu »
  sur les demandes de dépannage et messages de contact ; l’ordre d’affichage
  s’ajuste via le champ `ordre_affichage`.

## Commandes utiles

```bash
python manage.py check             # vérifie la configuration
python manage.py loaddata_demo     # (re)charge les données de démonstration, idempotent
python manage.py creer_gerant      # crée le compte Gérant
python manage.py test              # lance la suite de tests (53 tests)
python manage.py collectstatic     # rassemble les fichiers statiques (production)
```

## Structure du projet

```text
doudou/
├── manage.py
├── requirements.txt
├── .env.example
├── db.sqlite3                 # créé par migrate (non versionné)
├── doudou/
│   ├── settings.py            # configuration, lecture automatique du .env
│   ├── urls.py                # admin secrète, sitemap, boutique, handlers 404/500
│   ├── wsgi.py
│   └── __init__.py
├── boutique/
│   ├── models.py              # Categorie, Marque, Produit, Service,
│   │                          # ParametresBoutique, DemandeDepannage, MessageContact
│   ├── views.py               # accueil, catalogue, fiche produit, services, contact, 404/500
│   ├── urls.py
│   ├── forms.py               # formulaires publics + formulaires d’administration
│   ├── admin.py               # administration personnalisée
│   ├── utils.py               # prix, messages et liens WhatsApp
│   ├── context_processors.py  # config boutique, navigation, catégories, canonical, OG
│   ├── sitemaps.py
│   ├── templatetags/ui.py     # icônes SVG, filtre/tag prix, liens WhatsApp
│   ├── tests.py
│   ├── demo_data.json         # 15 produits + 6 services de démonstration
│   ├── migrations/0001_initial.py
│   └── management/commands/
│       ├── creer_gerant.py
│       └── loaddata_demo.py
├── templates/
│   ├── base.html
│   ├── accueil.html
│   ├── shop.html              # catalogue (filtres, tri, pagination)
│   ├── product.html           # fiche produit
│   ├── services.html
│   ├── contact.html
│   ├── 404.html
│   ├── 500.html
│   └── includes/              # header, menu-mobile, footer, carte-produit, carte-service
├── static/
│   ├── css/tokens.css         # source unique des couleurs, polices, rayons, ombres
│   ├── css/style.css
│   ├── css/bootstrap.min.css  # conservé, non référencé par les templates
│   ├── js/doudou.js           # unique script du site
│   └── img/                   # logos, favicon, visuels produits
└── media/                     # uploads de l’administration (créé à la demande)
```

## Fonctionnement

### Pages publiques

- **Accueil** : hero avec recherche, catégories, produits vedettes publiés et en stock,
  services, bandeau CTA WhatsApp.
- **Catalogue** (`/catalogue/`) : filtres catégorie, marque, état, disponibilité,
  prix min/max, compatibilité modèle (batteries et chargeurs), recherche plein texte,
  tri, pagination et état vide. En desktop, les listes déroulantes et cases à cocher
  soumettent le formulaire automatiquement ; sur mobile, le panneau de filtres
  s’ouvre et le bouton « Voir les résultats » applique les filtres.
- **Fiche produit** (`/produit/<slug>/`) : galerie multi-photos (4 photos et plus
  par article dans l’administration), badges, prix barré/remise, caractéristiques,
  garantie, modèles compatibles, produits similaires, quantité avec total indicatif,
  lien WhatsApp pré-rempli, données structurées JSON-LD. Un produit non publié renvoie
  une 404.
- **Services** (`/services/`) : cartes de services + formulaire de demande de dépannage
  enregistré en base (`DemandeDepannage`) avec lien de confirmation WhatsApp.
- **Contact** (`/contact/`) : coordonnées + formulaire de message enregistré en base
  (`MessageContact`).
- **Erreurs** : pages 404 et 500 personnalisées (`handler404` / `handler500`).

### Formulaires et sécurité

- Tous les formulaires utilisent `POST` + jeton CSRF.
- Validation côté serveur (longueurs, e-mail, téléphone ivoirien 8 à 15 chiffres,
  prix barré supérieur au prix, slug unique, etc.) et messages d’erreur en français.
- Limite anti-spam : 30 secondes minimum entre deux envois depuis la même session.
- En-têtes `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: same-origin`.
- Avec `DEBUG=False` : cookies de session et CSRF `Secure`, redirection HTTPS
  optionnelle via `SECURE_SSL_REDIRECT=True`.

### Données et uploads

- Chaque produit possède une **galerie photos** (`PhotoProduit`, 4 emplacements
  d’ajout minimum dans l’administration) : les fichiers sont rangés dans
  `media/produits/` et la première photo sert d’image principale. À défaut,
  `image_principale`, `image_secours`, `images_annexes` et l’illustration de la
  catégorie prennent le relais.
- `caracteristiques`, `modeles_compatibles` et `images_annexes` sont stockés en JSON
  et saisis dans l’administration une ligne par élément.
- `ParametresBoutique` centralise nom, coordonnées, messages WhatsApp, réseaux
  sociaux et nombre de produits par page.
- Les montants sont formatés en FCFA avec séparateur de milliers (espace par défaut),
  en français.

## Variables d’environnement (`.env`)

`doudou/settings.py` lit automatiquement le fichier `.env` à la racine s’il existe
(sans écraser les variables déjà présentes dans le système).

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `SECRET_KEY` | clé de développement (à changer absolument en production) | Clé secrète Django |
| `DEBUG` | `True` | `False` en production |
| `ALLOWED_HOSTS` | `127.0.0.1,localhost,testserver` | Hôtes séparés par des virgules |
| `ADMIN_URL` | `admin-secret-2024/` | Chemin secret de l’administration |
| `SQLITE_PATH` | `db.sqlite3` à la racine | Emplacement de la base SQLite |
| `SECURE_SSL_REDIRECT` | désactivé | `True` pour forcer HTTPS quand `DEBUG=False` |

Les coordonnées et textes de la boutique ne sont **pas** dans `.env` :
ils se modifient dans l’administration (Paramètres boutique).

## Tests

```bash
python manage.py test
```

La suite (`boutique/tests.py`) couvre les modèles, les utilitaires prix/WhatsApp,
les pages publiques, tous les filtres et tris du catalogue, la pagination, la fiche
produit (dont 404), les formulaires valides/invalides, la protection CSRF, la limite
anti-spam, les commandes `creer_gerant`/`loaddata_demo` et les écrans d’administration.

## Déploiement (production)

1. `DEBUG=False`, `SECRET_KEY` unique et longue, `ALLOWED_HOSTS` avec le domaine réel,
   `ADMIN_URL` personnalisée.
2. `python manage.py collectstatic` : servir `staticfiles/` et `media/` via le serveur web
   (ou WhiteNoise si vous l’ajoutez).
3. Servir l’application avec un serveur WSGI/ASGI (Gunicorn, uWSGI, Waitress…).
4. Activer HTTPS et, si nécessaire, `SECURE_SSL_REDIRECT=True`.

Exemple Nginx :

```nginx
server {
    listen 443 ssl;
    server_name doudouelectronique.com;

    location /static/ { alias /chemin/vers/staticfiles/; }
    location /media/  { alias /chemin/vers/media/; }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## Crédit

Ce design reprend des éléments du template **Electro** de Colorlib. La mention de crédit a été retirée du pied de page.
