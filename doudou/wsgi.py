"""Configuration WSGI du projet Doudou Électronique."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'doudou.settings')

application = get_wsgi_application()
