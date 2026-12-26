"""Charge les données de démonstration (catégories, marques, produits, services)."""

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from boutique.models import Categorie, Marque, ParametresBoutique, Produit, Service

CATEGORIES_DEMO = [
    {
        'slug': 'ordinateurs',
        'libelle': 'Ordinateurs',
        'libelle_singulier': 'Ordinateur',
        'description': 'Portables neufs, reconditionnés ou d’occasion, pour le travail et les études.',
    },
    {
        'slug': 'batteries',
        'libelle': 'Batteries',
        'libelle_singulier': 'Batterie',
        'description': 'Batteries de remplacement pour les principales marques de portables.',
    },
    {
        'slug': 'chargeurs',
        'libelle': 'Chargeurs',
        'libelle_singulier': 'Chargeur',
        'description': 'Chargeurs secteur et USB-C pour votre ordinateur portable.',
    },
]


def _chemin_statique(chemin):
    """Retire le préfixe static/ pour stocker un chemin relatif à STATICFILES_DIRS."""
    chemin = (chemin or '').strip()
    if chemin.startswith('static/'):
        return chemin[len('static/'):]
    return chemin


class Command(BaseCommand):
    help = 'Charge (ou met à jour) les catégories, marques, produits et services de démonstration.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--fichier',
            default=str(Path(__file__).resolve().parents[2] / 'demo_data.json'),
            help='Chemin du fichier JSON de démonstration.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        chemin = Path(options['fichier'])
        if not chemin.exists():
            raise CommandError(f'Fichier de démonstration introuvable : {chemin}')

        try:
            donnees = json.loads(chemin.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            raise CommandError(f'Impossible de lire {chemin} : {exc}') from exc

        categories = {}
        for ordre, infos in enumerate(CATEGORIES_DEMO):
            categorie, _cree = Categorie.objects.update_or_create(
                slug=infos['slug'],
                defaults={
                    'libelle': infos['libelle'],
                    'libelle_singulier': infos['libelle_singulier'],
                    'description': infos['description'],
                    'ordre_affichage': ordre,
                    'publie': True,
                },
            )
            categories[categorie.slug] = categorie

        marques = {}
        produits_crees = 0
        produits_mis_a_jour = 0
        for ordre, infos in enumerate(donnees.get('produits', [])):
            slug_categorie = infos.get('categorie') or ''
            categorie = categories.get(slug_categorie)
            if categorie is None:
                raise CommandError(
                    f"Catégorie inconnue « {slug_categorie} » pour le produit {infos.get('slug')}."
                )

            nom_marque = (infos.get('marque') or '').strip()
            if not nom_marque:
                raise CommandError(f"Marque manquante pour le produit {infos.get('slug')}.")
            marque = marques.get(nom_marque)
            if marque is None:
                marque, _cree = Marque.objects.get_or_create(
                    nom=nom_marque,
                    defaults={'slug': slugify(nom_marque) or nom_marque.lower()},
                )
                marques[nom_marque] = marque

            images = [image for image in (infos.get('images') or []) if image]
            image_principale = infos.get('image_principale') or (images[0] if images else '')
            image_secours = _chemin_statique(image_principale)
            annexes = [_chemin_statique(image) for image in images[1:]]
            if image_secours:
                annexes = [image for image in annexes if image and image != image_secours]

            prix_barre = infos.get('prix_barre')
            if prix_barre is not None:
                prix_barre = int(prix_barre) if int(prix_barre) > int(infos['prix']) else None

            valeurs = {
                'categorie': categorie,
                'marque': marque,
                'nom': infos['nom'],
                'description': infos.get('description', ''),
                'caracteristiques': list(infos.get('caracteristiques') or []),
                'prix': int(infos['prix']),
                'prix_barre': prix_barre,
                'etat': infos.get('etat', 'neuf'),
                'garantie_mois': int(infos.get('garantie_mois', 3)),
                'stock': int(infos.get('stock', 0)),
                'image_secours': image_secours,
                'images_annexes': annexes,
                'modeles_compatibles': list(infos.get('modeles_compatibles') or []),
                'vedette': bool(infos.get('vedette', False)),
                'publie': True,
                'ordre_affichage': ordre,
            }
            _produit, cree = Produit.objects.update_or_create(
                slug=infos['slug'], defaults=valeurs,
            )
            if cree:
                produits_crees += 1
            else:
                produits_mis_a_jour += 1

        services_crees = 0
        services_mis_a_jour = 0
        for ordre, infos in enumerate(donnees.get('services', [])):
            _service, cree = Service.objects.update_or_create(
                slug=infos['slug'],
                defaults={
                    'titre': infos['titre'],
                    'description': infos.get('description', ''),
                    'icone': infos.get('icone', 'wrench'),
                    'prix_indicatif': infos.get('prix_indicatif', 'Sur devis'),
                    'publie': True,
                    'ordre_affichage': ordre,
                },
            )
            if cree:
                services_crees += 1
            else:
                services_mis_a_jour += 1

        ParametresBoutique.get_instance()

        self.stdout.write(self.style.SUCCESS(
            f'{len(categories)} catégories, {len(marques)} marques, '
            f'{produits_crees + produits_mis_a_jour} produits '
            f'({produits_crees} créés, {produits_mis_a_jour} mis à jour) et '
            f'{services_crees + services_mis_a_jour} services '
            f'({services_crees} créés, {services_mis_a_jour} mis à jour) chargés.'
        ))
