"""Plan du site XML du projet Doudou Électronique."""

from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Produit


class ProduitSitemap(Sitemap):
    """Fiches produits publiées."""

    changefreq = 'weekly'
    priority = 0.7

    def items(self):
        return Produit.objects.filter(publie=True).order_by('ordre_affichage', 'nom')

    def lastmod(self, obj):
        return obj.date_modification

    def location(self, obj):
        return obj.get_absolute_url()


class PagesSitemap(Sitemap):
    """Pages fixes du site."""

    changefreq = 'monthly'
    priorities = {
        'accueil': 1.0,
        'catalogue': 0.9,
        'services': 0.8,
        'contact': 0.6,
    }

    def items(self):
        return ['accueil', 'catalogue', 'services', 'contact']

    def priority(self, item):
        return self.priorities.get(item, 0.5)

    def location(self, item):
        return reverse(item)


sitemaps = {
    'pages': PagesSitemap,
    'produits': ProduitSitemap,
}
