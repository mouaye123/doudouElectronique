"""Configuration Django du projet Doudou Électronique."""

import os
from pathlib import Path

# Charge un éventuel fichier .env placé à la racine du projet (sans dépendance).
BASE_DIR = Path(__file__).resolve().parent.parent


def _charger_env(chemin):
    """Lecture minimale d'un fichier .env (CLE=valeur), sans écraser l'environnement."""
    if not chemin.exists():
        return
    try:
        lignes = chemin.read_text(encoding='utf-8').splitlines()
    except OSError:
        return
    for ligne in lignes:
        ligne = ligne.strip()
        if not ligne or ligne.startswith('#') or '=' not in ligne:
            continue
        cle, valeur = ligne.split('=', 1)
        cle = cle.strip()
        valeur = valeur.strip().strip('"').strip("'")
        if cle:
            os.environ.setdefault(cle, valeur)


_charger_env(BASE_DIR / '.env')


def _liste_env(nom, defaut):
    """Transforme une variable d'environnement séparée par des virgules en liste propre."""
    brut = os.environ.get(nom, defaut)
    elements = [element.strip() for element in brut.split(',')]
    return [element for element in elements if element] or list(defaut)


# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-change-this-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get('DEBUG', '1').strip().lower() in ('1', 'true', 'oui', 'yes')

ALLOWED_HOSTS = _liste_env('ALLOWED_HOSTS', '127.0.0.1,localhost,testserver')

# URL secrète pour l'administration (toujours avec un slash final).
_admin_url = os.environ.get('ADMIN_URL', 'admin-secret-2024/').strip().strip('/')
ADMIN_URL = f'{_admin_url or "admin-secret-2024"}/'

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    'boutique',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'doudou.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'boutique.context_processors.boutique',
            ],
        },
    },
]

WSGI_APPLICATION = 'doudou.wsgi.application'

# Base de données (SQLite par défaut, suffisant pour un site vitrine)
_sqlite_path = os.environ.get('SQLITE_PATH', '').strip()
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': Path(_sqlite_path) if _sqlite_path else BASE_DIR / 'db.sqlite3',
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization
LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Africa/Abidjan'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']

# Fichiers envoyés depuis l'administration (photos produits, illustrations)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Session configuration
SESSION_COOKIE_AGE = 7200  # 2 heures
SESSION_SAVE_EVERY_REQUEST = True

# Security
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    if os.environ.get('SECURE_SSL_REDIRECT', '').strip().lower() in ('1', 'true', 'oui', 'yes'):
        SECURE_SSL_REDIRECT = True
        SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
