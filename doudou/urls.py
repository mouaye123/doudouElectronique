"""Routage principal du projet Doudou Électronique."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from boutique.sitemaps import sitemaps

handler404 = 'boutique.views.erreur_404'
handler500 = 'boutique.views.erreur_500'

urlpatterns = [
    # Administration secrète
    path(settings.ADMIN_URL, admin.site.urls),
    # Plan du site
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
    # Application boutique
    path('', include('boutique.urls')),
]

# Fichiers multimédias (uploadés depuis l'administration) en développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
