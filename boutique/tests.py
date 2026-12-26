"""Tests du projet Doudou Électronique."""

import json
import tempfile
from io import StringIO
from urllib.parse import unquote

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase
from django.urls import reverse

from .forms import DemandeDepannageForm, MessageContactForm, ProduitForm
from .models import (
    Categorie, DemandeDepannage, Marque, MessageContact, ParametresBoutique,
    PhotoProduit, Produit, Service,
)
from .utils import (
    formater_prix, lien_whatsapp_contact, lien_whatsapp_demande, lien_whatsapp_general,
    lien_whatsapp_produit, lien_whatsapp_service, message_produit,
)


class DonneesBoutiqueMixin:
    """Jeu de données minimal commun aux tests."""

    def creer_donnees(cls):
        """Crée les données sur `cls` (instance de test ou classe de test)."""
        cls.ordinateurs = Categorie.objects.create(
            libelle='Ordinateurs', slug='ordinateurs', libelle_singulier='Ordinateur',
            description='Portables neufs et reconditionnés.', ordre_affichage=0,
        )
        cls.batteries = Categorie.objects.create(
            libelle='Batteries', slug='batteries', libelle_singulier='Batterie',
            description='Batteries de remplacement.', ordre_affichage=1,
        )
        cls.chargeurs = Categorie.objects.create(
            libelle='Chargeurs', slug='chargeurs', libelle_singulier='Chargeur',
            description='Chargeurs secteur et USB-C.', ordre_affichage=2,
        )
        cls.hp = Marque.objects.create(nom='HP', slug='hp')
        cls.dell = Marque.objects.create(nom='Dell', slug='dell')

        cls.pc_hp = Produit.objects.create(
            categorie=cls.ordinateurs, marque=cls.hp, nom='HP 250 G9',
            slug='hp-250-g9', description='Portable neuf 15,6 pouces.',
            caracteristiques=['Processeur : Intel Core i5', 'Mémoire : 8 Go'],
            prix=385000, prix_barre=425000, etat='neuf', garantie_mois=12, stock=4,
            image_secours='img/products/portable-01.jpg',
            images_annexes=['img/products/portable-detail.svg'],
            vedette=True, ordre_affichage=0,
        )
        cls.pc_dell = Produit.objects.create(
            categorie=cls.ordinateurs, marque=cls.dell, nom='Dell Latitude 5410',
            slug='dell-latitude-5410', description='Portable reconditionné.',
            caracteristiques=['Processeur : Intel Core i5'],
            prix=245000, etat='reconditionne', garantie_mois=6, stock=2,
            image_secours='img/products/portable-02.jpg', ordre_affichage=1,
        )
        cls.pc_rupture = Produit.objects.create(
            categorie=cls.ordinateurs, marque=cls.hp, nom='HP ProBook 450 G8',
            slug='hp-probook-450-g8', description='Portable d’occasion.',
            caracteristiques=['Processeur : Intel Core i7'],
            prix=265000, etat='occasion', garantie_mois=3, stock=0,
            image_secours='img/products/portable-04.jpg', ordre_affichage=2,
        )
        cls.batterie_hp = Produit.objects.create(
            categorie=cls.batteries, marque=cls.hp, nom='Batterie HP 250 G7',
            slug='batterie-hp-250-g7', description='Batterie 41 Wh pour HP 250 G7.',
            caracteristiques=['Tension : 11,1 V'],
            prix=25000, prix_barre=30000, etat='neuf', garantie_mois=3, stock=6,
            image_secours='img/products/batterie-hp.svg',
            modeles_compatibles=['HP 250 G7', 'HP 255 G7', 'HP 15-da000'],
            ordre_affichage=3,
        )
        cls.batterie_dell = Produit.objects.create(
            categorie=cls.batteries, marque=cls.dell, nom='Batterie Dell Latitude 5410',
            slug='batterie-dell-latitude-5410', description='Batterie pour Dell Latitude 5410.',
            caracteristiques=['Tension : 11,4 V'],
            prix=28000, etat='neuf', garantie_mois=3, stock=1,
            image_secours='img/products/batterie-dell.svg',
            modeles_compatibles=['Dell Latitude 5410', 'Dell Latitude 5411'],
            ordre_affichage=4,
        )
        cls.chargeur_hp = Produit.objects.create(
            categorie=cls.chargeurs, marque=cls.hp, nom='Chargeur HP 65W',
            slug='chargeur-hp-65w', description='Chargeur secteur HP 65 W.',
            caracteristiques=['Puissance : 65 W'],
            prix=15000, etat='neuf', garantie_mois=3, stock=8,
            image_secours='img/products/chargeur-hp.svg',
            modeles_compatibles=['HP 250 G7', 'HP ProBook 450 G8'],
            ordre_affichage=5,
        )
        cls.produit_brouillon = Produit.objects.create(
            categorie=cls.ordinateurs, marque=cls.hp, nom='HP Masqué',
            slug='hp-masque', description='Produit non publié.',
            prix=100000, etat='neuf', stock=3, publie=False,
        )
        cls.services = [
            Service.objects.create(
                titre='Dépannage informatique', slug='depannage-informatique',
                description='Démarrage impossible, ralentissements.', icone='wrench',
                prix_indicatif='Sur devis', ordre_affichage=0,
            ),
            Service.objects.create(
                titre='Installation Windows', slug='installation-windows',
                description='Installation propre de Windows.', icone='monitor',
                prix_indicatif='Sur devis', ordre_affichage=1,
            ),
            Service.objects.create(
                titre='Nettoyage et antivirus', slug='nettoyage-antivirus',
                description='Nettoyage complet et antivirus.', icone='bouclier',
                prix_indicatif='Sur devis', ordre_affichage=2,
            ),
            Service.objects.create(
                titre='Service masqué', slug='service-masque',
                description='Non publié.', icone='wrench', publie=False,
            ),
        ]
        ParametresBoutique.get_instance()

    def donnees_formulaire_depannage(self, **extra):
        donnees = {
            'nom': 'Awa Koné',
            'telephone': '07 48 42 66 07',
            'appareil': 'HP 250 G7 sous Windows 11',
            'description': 'Mon ordinateur ne démarre plus depuis hier soir.',
            'email': 'awa@example.com',
        }
        donnees.update(extra)
        return donnees

    def donnees_formulaire_contact(self, **extra):
        donnees = {
            'nom': 'Awa Koné',
            'coordonnee': '07 48 42 66 07',
            'sujet': 'Compatibilité batterie HP 250 G7',
            'message': 'Bonjour, cette batterie est-elle compatible avec mon HP 250 G7 ?',
        }
        donnees.update(extra)
        return donnees


class ModelesEtUtilsTests(DonneesBoutiqueMixin, TestCase):
    def setUp(self):
        DonneesBoutiqueMixin.creer_donnees(self)

    def test_formater_prix(self):
        self.assertEqual(formater_prix(385000), '385 000 FCFA')
        self.assertEqual(formater_prix(0), '0 FCFA')
        self.assertEqual(formater_prix(25000, {'separateur_milliers': '.', 'devise': 'XOF'}), '25.000 XOF')
        self.assertEqual(formater_prix('invalide'), '')

    def test_produit_prix_formate_et_remise(self):
        self.assertEqual(self.pc_hp.prix_formate, '385 000 FCFA')
        self.assertEqual(self.pc_hp.prix_barre_formate, '425 000 FCFA')
        self.assertEqual(self.pc_hp.remise, 9)
        self.assertEqual(self.pc_dell.remise, 0)
        self.assertEqual(self.pc_dell.prix_barre_formate, '')

    def test_produit_stock(self):
        self.assertEqual(self.pc_hp.stock_classe, 'stock--en-stock')
        self.assertEqual(self.pc_hp.stock_libelle, 'En stock')
        self.assertEqual(self.batterie_dell.stock_classe, 'stock--faible')
        self.assertEqual(self.batterie_dell.stock_libelle, 'Stock faible')
        self.assertEqual(self.batterie_dell.stock_note, '(1 restant)')
        self.assertEqual(self.pc_rupture.stock_classe, 'stock--rupture')
        self.assertEqual(self.pc_rupture.stock_libelle, 'Rupture')
        self.assertFalse(self.pc_rupture.en_stock)
        self.assertTrue(self.pc_hp.en_stock)

    def test_produit_garantie_libelle(self):
        self.assertEqual(self.pc_hp.garantie_libelle, '12 mois')
        self.pc_hp.garantie_mois = 0
        self.assertEqual(self.pc_hp.garantie_libelle, 'Non applicable')

    def test_produit_image_et_galerie(self):
        self.assertEqual(self.pc_hp.image_url, '/static/img/products/portable-01.jpg')
        self.assertEqual(
            self.pc_hp.galerie_urls,
            ['/static/img/products/portable-01.jpg', '/static/img/products/portable-detail.svg'],
        )
        self.assertEqual(self.pc_dell.galerie_urls, ['/static/img/products/portable-02.jpg'])

    def test_produit_galerie_chemins_varies(self):
        self.pc_hp.images_annexes = ['produits/photo-2.jpg', 'https://exemple.com/photo.jpg', 'img/products/portable-01.jpg']
        self.assertIn('/media/produits/photo-2.jpg', self.pc_hp.galerie_urls)
        self.assertIn('https://exemple.com/photo.jpg', self.pc_hp.galerie_urls)
        # L'image principale n'est pas dupliquée.
        self.assertEqual(self.pc_hp.galerie_urls.count('/static/img/products/portable-01.jpg'), 1)

    def test_galerie_plusieurs_photos_produit(self):
        self.assertEqual(self.pc_hp.galerie_urls[0], '/static/img/products/portable-01.jpg')
        for numero in range(1, 5):
            PhotoProduit.objects.create(
                produit=self.pc_hp,
                image=f'produits/hp-250-g9-photo-{numero}.jpg',
            )
        galerie = self.pc_hp.galerie_urls
        self.assertEqual(galerie[:4], [
            '/media/produits/hp-250-g9-photo-1.jpg',
            '/media/produits/hp-250-g9-photo-2.jpg',
            '/media/produits/hp-250-g9-photo-3.jpg',
            '/media/produits/hp-250-g9-photo-4.jpg',
        ])
        self.assertEqual(self.pc_hp.image_url, '/media/produits/hp-250-g9-photo-1.jpg')
        self.assertIn('/static/img/products/portable-detail.svg', galerie)
        # L'ancienne image de secours n'est plus affichée quand des photos existent.
        self.assertNotIn('/static/img/products/portable-01.jpg', galerie)

    def test_categorie_image_par_defaut_et_url(self):
        self.assertEqual(self.ordinateurs.image_url, '/static/img/products/portable-03.jpg')
        self.assertEqual(self.ordinateurs.get_absolute_url(), '/catalogue/?categorie=ordinateurs')

    def test_parametres_singleton(self):
        params = ParametresBoutique.get_instance()
        self.assertEqual(params.pk, 1)
        autre = ParametresBoutique(nom='Autre nom')
        autre.save()
        self.assertEqual(autre.pk, 1)
        self.assertEqual(ParametresBoutique.objects.count(), 1)
        self.assertEqual(ParametresBoutique.get_instance().nom, 'Autre nom')
        self.assertEqual(ParametresBoutique.get_instance().whatsapp_url, 'https://wa.me/2250748426607')

    def test_message_produit_et_lien_whatsapp(self):
        message = message_produit(self.pc_hp, 2)
        self.assertIn('Bonjour Doudou Électronique,', message)
        self.assertIn('Produit : HP 250 G9', message)
        self.assertIn('Référence : hp-250-g9', message)
        self.assertIn('Prix unitaire : 385 000 FCFA', message)
        self.assertIn('Quantité : 2', message)
        self.assertIn('Total indicatif : 770 000 FCFA', message)
        self.assertIn('Lien : https://doudouelectronique.com/produit/hp-250-g9/', message)
        self.assertNotIn('rupture de stock', message)

        lien = lien_whatsapp_produit(self.pc_hp, 2)
        self.assertTrue(lien.startswith('https://wa.me/2250748426607?text='))
        self.assertIn('HP%20250%20G9', lien)

        message_rupture = message_produit(self.pc_rupture, 1)
        self.assertIn('indiqué en rupture de stock', message_rupture)

    def test_liens_whatsapp_general_service_contact_demande(self):
        general = lien_whatsapp_general()
        self.assertTrue(general.startswith('https://wa.me/2250748426607?text='))
        self.assertIn('question', unquote(general))

        service = lien_whatsapp_service(self.services[0])
        self.assertIn('Dépannage informatique', unquote(service))

        contact = MessageContact.objects.create(
            nom='Awa', coordonnee='awa@example.com', sujet='Devis', message='Bonjour',
        )
        self.assertIn('Sujet : Devis', unquote(lien_whatsapp_contact(contact)))

        demande = DemandeDepannage.objects.create(
            nom='Awa', telephone='07 48 42 66 07', appareil='HP 250 G7', description='Ne démarre plus',
        )
        lien = unquote(lien_whatsapp_demande(demande))
        self.assertIn('Appareil : HP 250 G7', lien)

    def test_str_des_modeles(self):
        self.assertEqual(str(self.ordinateurs), 'Ordinateurs')
        self.assertEqual(str(self.hp), 'HP')
        self.assertEqual(str(self.pc_hp), 'HP 250 G9 (HP)')
        self.assertIn('Dépannage informatique', str(self.services[0]))
        self.assertEqual(str(ParametresBoutique.get_instance()), 'Doudou Électronique')


class PagesPubliquesTests(DonneesBoutiqueMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        DonneesBoutiqueMixin.creer_donnees(cls)

    def test_accueil(self):
        reponse = self.client.get(reverse('accueil'))
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'Ordinateurs, batteries et chargeurs')
        self.assertContains(reponse, 'HP 250 G9')
        self.assertContains(reponse, 'Dépannage informatique')
        self.assertContains(reponse, 'Doudou Électronique')
        # Produits en rupture et non publiés exclus des vedettes.
        self.assertNotContains(reponse, 'HP ProBook 450 G8')
        self.assertNotContains(reponse, 'HP Masqué')
        # 3 services publiés au maximum sur l'accueil.
        self.assertNotContains(reponse, 'Service masqué')

    def test_catalogue(self):
        reponse = self.client.get(reverse('catalogue'))
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'Tous nos produits')
        self.assertContains(reponse, 'HP 250 G9')
        self.assertContains(reponse, 'Dell Latitude 5410')
        self.assertContains(reponse, 'Batterie HP 250 G7')
        self.assertContains(reponse, 'Chargeur HP 65W')
        self.assertNotContains(reponse, 'HP Masqué')
        self.assertContains(reponse, 'Commander maintenant')
        self.assertContains(reponse, 'Rupture de stock')
        self.assertContains(reponse, 'name="categorie"', count=4)
        self.assertContains(reponse, 'name="marque"', count=2)

    def test_catalogue_filtre_categorie(self):
        reponse = self.client.get(reverse('catalogue'), {'categorie': 'batteries'})
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'Batterie HP 250 G7')
        self.assertContains(reponse, 'Batterie Dell Latitude 5410')
        self.assertNotContains(reponse, 'HP 250 G9')
        self.assertContains(reponse, '2 produits trouvés sur 6 références')

    def test_catalogue_filtre_categorie_multi_et_toutes(self):
        reponse = self.client.get(reverse('catalogue'), {'categorie': 'batteries,chargeurs'})
        self.assertContains(reponse, 'Batterie HP 250 G7')
        self.assertContains(reponse, 'Chargeur HP 65W')
        self.assertNotContains(reponse, 'data-produit="dell-latitude-5410"')

        reponse = self.client.get(reverse('catalogue'), {'categorie': 'toutes'})
        self.assertContains(reponse, 'Tous nos produits')
        self.assertContains(reponse, 'HP 250 G9')

    def test_catalogue_filtre_marque_par_slug_ou_nom(self):
        for valeur in ('hp', 'HP'):
            reponse = self.client.get(reverse('catalogue'), {'marque': valeur})
            self.assertContains(reponse, 'HP 250 G9')
            self.assertContains(reponse, 'Chargeur HP 65W')
            self.assertNotContains(reponse, 'Dell Latitude 5410')

        reponse = self.client.get(reverse('catalogue'), {'marque': 'hp,dell'})
        self.assertContains(reponse, 'HP 250 G9')
        self.assertContains(reponse, 'Dell Latitude 5410')

    def test_catalogue_filtre_etat_et_prix(self):
        reponse = self.client.get(reverse('catalogue'), {'etat': 'neuf'})
        self.assertContains(reponse, 'HP 250 G9')
        # Le portable Dell est reconditionné ; la batterie Dell (neuve) reste visible.
        self.assertNotContains(reponse, 'data-produit="dell-latitude-5410"')
        self.assertNotContains(reponse, 'data-produit="hp-probook-450-g8"')

        reponse = self.client.get(reverse('catalogue'), {'prix_min': 20000, 'prix_max': 30000})
        self.assertContains(reponse, 'Batterie HP 250 G7')
        self.assertContains(reponse, 'Batterie Dell Latitude 5410')
        self.assertNotContains(reponse, 'HP 250 G9')
        self.assertNotContains(reponse, 'Chargeur HP 65W')

    def test_catalogue_filtre_disponibilite(self):
        reponse = self.client.get(reverse('catalogue'), {'dispo': 'en-stock'})
        self.assertContains(reponse, 'HP 250 G9')
        self.assertNotContains(reponse, 'HP ProBook 450 G8')

        reponse = self.client.get(reverse('catalogue'), {'dispo': 'stock-faible'})
        self.assertContains(reponse, 'Batterie Dell Latitude 5410')
        self.assertNotContains(reponse, 'HP 250 G9')
        self.assertNotContains(reponse, 'Batterie HP 250 G7')

        reponse = self.client.get(reverse('catalogue'), {'disponibilite': 'rupture'})
        self.assertContains(reponse, 'HP ProBook 450 G8')
        self.assertNotContains(reponse, 'HP 250 G9')

    def test_catalogue_filtre_modele(self):
        reponse = self.client.get(reverse('catalogue'), {'modele': 'HP 250'})
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'Batterie HP 250 G7')
        self.assertContains(reponse, 'Chargeur HP 65W')
        self.assertNotContains(reponse, 'Batterie Dell Latitude 5410')
        # Les ordinateurs ne remontent pas dans la recherche par modèle.
        self.assertNotContains(reponse, 'HP 250 G9')

        reponse = self.client.get(reverse('catalogue'), {'modele': 'Latitude 5410'})
        self.assertContains(reponse, 'Batterie Dell Latitude 5410')
        self.assertNotContains(reponse, 'Batterie HP 250 G7')

    def test_catalogue_recherche(self):
        reponse = self.client.get(reverse('catalogue'), {'q': 'batterie hp'})
        self.assertContains(reponse, 'Batterie HP 250 G7')
        self.assertNotContains(reponse, 'Chargeur HP 65W')

        reponse = self.client.get(reverse('catalogue'), {'q': 'intel core i7'})
        self.assertContains(reponse, 'HP ProBook 450 G8')
        self.assertNotContains(reponse, 'HP 250 G9')

    def test_catalogue_tri(self):
        reponse = self.client.get(reverse('catalogue'), {'tri': 'prix-asc'})
        self.assertContains(reponse, 'value="prix-asc" selected')
        contenu = reponse.content.decode('utf-8')
        grille = contenu[contenu.find('id="catalogue-grille"'):]
        self.assertLess(grille.find('Chargeur HP 65W'), grille.find('HP 250 G9'))

        reponse = self.client.get(reverse('catalogue'), {'tri': 'prix-desc'})
        contenu = reponse.content.decode('utf-8')
        grille = contenu[contenu.find('id="catalogue-grille"'):]
        self.assertLess(grille.find('HP 250 G9'), grille.find('Chargeur HP 65W'))

        reponse = self.client.get(reverse('catalogue'), {'tri': 'nom-asc'})
        contenu = reponse.content.decode('utf-8')
        grille = contenu[contenu.find('id="catalogue-grille"'):]
        self.assertLess(grille.find('Batterie Dell Latitude 5410'), grille.find('Chargeur HP 65W'))

    def test_catalogue_etat_vide(self):
        reponse = self.client.get(reverse('catalogue'), {'q': 'aucun-produit-ne-correspond'})
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'Aucun produit ne correspond à votre recherche')
        self.assertContains(reponse, 'Réinitialiser les filtres')

    def test_catalogue_pagination(self):
        for numero in range(12):
            Produit.objects.create(
                categorie=self.batteries, marque=self.hp, nom=f'Produit pagination {numero}',
                slug=f'produit-pagination-{numero}', description='Produit de test.',
                prix=10000 + numero, etat='neuf', stock=2,
            )
        reponse = self.client.get(reverse('catalogue'))
        self.assertEqual(len(reponse.context['page_obj'].object_list), 12)
        self.assertTrue(reponse.context['is_paginated'])
        self.assertContains(reponse, 'page=2')
        self.assertContains(reponse, 'Page 2')

        reponse = self.client.get(reverse('catalogue'), {'page': 2, 'tri': 'prix-asc'})
        self.assertEqual(reponse.context['page_obj'].number, 2)
        self.assertContains(reponse, 'tri=prix-asc')
        self.assertContains(reponse, 'aria-current="page">2</a>')

    def test_fiche_produit(self):
        reponse = self.client.get(self.pc_hp.get_absolute_url())
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'HP 250 G9')
        self.assertContains(reponse, '385 000 FCFA')
        self.assertContains(reponse, '425 000 FCFA')
        self.assertContains(reponse, 'Processeur : Intel Core i5')
        self.assertContains(reponse, '12 mois')
        self.assertContains(reponse, 'id="galerie-image"')
        self.assertContains(reponse, 'class="galerie__vignette est-active"', count=1)
        self.assertContains(reponse, 'data-index="1"', count=1)
        self.assertContains(reponse, 'id="whatsapp-produit"')
        self.assertContains(reponse, 'https://wa.me/2250748426607?text=')
        self.assertContains(reponse, 'application/ld+json')
        self.assertContains(reponse, 'id="produit-donnees"')
        self.assertContains(reponse, 'section-similaires')
        self.assertEqual(reponse.context['quantite_max'], 4)
        # Les similaires sont de la même catégorie, hors produit courant.
        self.assertContains(reponse, 'Dell Latitude 5410')
        self.assertNotContains(reponse, 'Batterie HP 250 G7')

    def test_fiche_produit_batterie_compatibilite(self):
        reponse = self.client.get(self.batterie_hp.get_absolute_url())
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'Compatibilité')
        self.assertContains(reponse, 'HP 250 G7')
        self.assertContains(reponse, 'HP 15-da000')

    def test_fiche_produit_rupture(self):
        reponse = self.client.get(self.pc_rupture.get_absolute_url())
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'Rupture')
        self.assertEqual(reponse.context['quantite_max'], 10)
        message = unquote(reponse.context['lien_whatsapp'])
        self.assertIn('indiqué en rupture de stock', message)

    def test_fiche_produit_introuvable_ou_non_publie(self):
        self.assertEqual(self.client.get('/produit/inexistant/').status_code, 404)
        self.assertEqual(self.client.get(self.produit_brouillon.get_absolute_url()).status_code, 404)

    def test_page_404_personnalisee(self):
        reponse = self.client.get('/page-qui-nexiste-pas/')
        self.assertEqual(reponse.status_code, 404)
        self.assertContains(reponse, 'Cette page est introuvable', status_code=404)
        self.assertContains(reponse, 'noindex', status_code=404)
        self.assertContains(reponse, 'Accès rapides', status_code=404)

    def test_services(self):
        reponse = self.client.get(reverse('services'))
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'Dépannage informatique')
        self.assertContains(reponse, 'Nettoyage et antivirus')
        self.assertNotContains(reponse, 'Service masqué')
        self.assertContains(reponse, 'id="formulaire-depannage"')
        self.assertContains(reponse, 'name="csrfmiddlewaretoken"')

    def test_contact(self):
        reponse = self.client.get(reverse('contact'))
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, '07 48 42 66 07')
        self.assertContains(reponse, 'contact@doudouelectronique.com')
        self.assertContains(reponse, 'Provisoire')
        self.assertContains(reponse, 'id="formulaire-contact"')
        self.assertContains(reponse, 'name="csrfmiddlewaretoken"')

    def test_sitemap(self):
        reponse = self.client.get('/sitemap.xml')
        self.assertEqual(reponse.status_code, 200)
        self.assertIn('application/xml', reponse['Content-Type'])
        contenu = reponse.content.decode('utf-8')
        self.assertIn('/produit/hp-250-g9/', contenu)
        self.assertNotIn('/produit/hp-masque/', contenu)
        self.assertIn('/catalogue/', contenu)

    def test_mentions_provisoires_supprimees(self):
        for url in ('/', '/catalogue/', self.pc_hp.get_absolute_url()):
            reponse = self.client.get(url)
            self.assertEqual(reponse.status_code, 200)
            self.assertNotContains(reponse, 'Catalogue provisoire')
            self.assertNotContains(reponse, 'Les conditions de garantie sont à confirmer')
        # Les mentions ne sont plus exposées aux gabarits.
        reponse = self.client.get('/')
        self.assertNotIn('mention_catalogue', reponse.context)

    def test_entete_affiche_le_logo_complet_sans_texte(self):
        reponse = self.client.get('/')
        contenu = reponse.content.decode('utf-8')
        entete = contenu.split('<header', 1)[1].split('</header>', 1)[0]
        self.assertIn('logo-entete.png', entete)
        self.assertNotIn('marque__texte', entete)
        self.assertNotIn('Doudou Électronique</span>', entete)

    def test_administration_url_secrete(self):
        self.assertEqual(self.client.get('/admin/').status_code, 404)
        reponse = self.client.get('/admin-secret-2024/')
        self.assertEqual(reponse.status_code, 302)
        self.assertIn('/admin-secret-2024/login/', reponse['Location'])


class FormulairesEtSecuriteTests(DonneesBoutiqueMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        DonneesBoutiqueMixin.creer_donnees(cls)

    def test_demande_depannage_valide(self):
        reponse = self.client.post(reverse('services'), self.donnees_formulaire_depannage())
        self.assertEqual(reponse.status_code, 200)
        self.assertTrue(reponse.context['demande_envoyee'])
        self.assertContains(reponse, 'Votre demande de dépannage a bien été enregistrée')
        self.assertContains(reponse, 'https://wa.me/2250748426607?text=')
        demande = DemandeDepannage.objects.get()
        self.assertEqual(demande.nom, 'Awa Koné')
        self.assertEqual(demande.telephone, '07 48 42 66 07')
        self.assertFalse(demande.lu)
        self.assertFalse(demande.repondu)
        lien_confirmation = unquote(reponse.context['lien_whatsapp_confirmation'])
        self.assertIn('Appareil : HP 250 G7 sous Windows 11', lien_confirmation)

    def test_demande_depannage_invalide(self):
        reponse = self.client.post(reverse('services'), {
            'nom': 'A', 'telephone': 'abc', 'appareil': 'X', 'description': 'court', 'email': 'pas-un-email',
        })
        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(reponse.context.get('demande_envoyee'))
        self.assertContains(reponse, 'champ-erreur')
        self.assertContains(reponse, 'aria-invalid="true"')
        self.assertEqual(DemandeDepannage.objects.count(), 0)

    def test_demande_depannage_email_facultatif(self):
        self.client.post(reverse('services'), self.donnees_formulaire_depannage(email=''))
        self.assertEqual(DemandeDepannage.objects.count(), 1)

    def test_demande_depannage_limite_de_temps(self):
        donnees = self.donnees_formulaire_depannage()
        self.client.post(reverse('services'), donnees)
        reponse = self.client.post(reverse('services'), donnees)
        self.assertContains(reponse, 'Merci de patienter quelques secondes')
        self.assertEqual(DemandeDepannage.objects.count(), 1)

    def test_message_contact_valide(self):
        donnees = self.donnees_formulaire_contact()
        reponse = self.client.post(reverse('contact'), donnees)
        self.assertEqual(reponse.status_code, 200)
        self.assertTrue(reponse.context['form_envoye'])
        self.assertContains(reponse, 'Votre message a bien été enregistré')
        message = MessageContact.objects.get()
        self.assertEqual(message.sujet, 'Compatibilité batterie HP 250 G7')
        self.assertEqual(message.coordonnee, '07 48 42 66 07')

    def test_message_contact_valide_avec_email(self):
        donnees = self.donnees_formulaire_contact(coordonnee='awa@example.com')
        self.client.post(reverse('contact'), donnees)
        self.assertEqual(MessageContact.objects.count(), 1)

    def test_message_contact_invalide(self):
        reponse = self.client.post(reverse('contact'), {
            'nom': 'A', 'coordonnee': 'abc', 'sujet': 'x', 'message': 'court',
        })
        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(reponse.context.get('form_envoye'))
        self.assertContains(reponse, 'champ-erreur')
        self.assertEqual(MessageContact.objects.count(), 0)

    def test_message_contact_email_invalide(self):
        reponse = self.client.post(reverse('contact'), self.donnees_formulaire_contact(coordonnee='awa@invalide'))
        self.assertFalse(reponse.context.get('form_envoye'))
        self.assertEqual(MessageContact.objects.count(), 0)

    def test_message_contact_limite_de_temps(self):
        donnees = self.donnees_formulaire_contact()
        self.client.post(reverse('contact'), donnees)
        reponse = self.client.post(reverse('contact'), donnees)
        self.assertContains(reponse, 'Merci de patienter quelques secondes')
        self.assertEqual(MessageContact.objects.count(), 1)

    def test_protection_csrf(self):
        client = Client(enforce_csrf_checks=True)
        reponse = client.post(reverse('contact'), self.donnees_formulaire_contact())
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(MessageContact.objects.count(), 0)
        reponse = client.post(reverse('services'), self.donnees_formulaire_depannage())
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(DemandeDepannage.objects.count(), 0)

    def test_formulaires_modeles(self):
        form = ProduitForm(data={
            'categorie': self.ordinateurs.pk, 'marque': self.hp.pk, 'nom': 'Test',
            'slug': 'test', 'description': 'Description', 'prix': 100000, 'prix_barre': 90000,
            'etat': 'neuf', 'garantie_mois': 3, 'stock': 2, 'vedette': False, 'publie': True,
            'ordre_affichage': 0, 'image_secours': '', 'caracteristiques': 'Ligne 1\nLigne 2',
            'modeles_compatibles': '', 'images_annexes': 'img/products/portable-01.jpg',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('prix_barre', form.errors)

        form = ProduitForm(data={
            'categorie': self.ordinateurs.pk, 'marque': self.hp.pk, 'nom': 'Test',
            'slug': 'test', 'description': 'Description', 'prix': 100000, 'prix_barre': 120000,
            'etat': 'neuf', 'garantie_mois': 3, 'stock': 2, 'vedette': False, 'publie': True,
            'ordre_affichage': 0, 'image_secours': '', 'caracteristiques': 'Ligne 1\nLigne 2',
            'modeles_compatibles': 'HP 250 G7', 'images_annexes': 'img/products/portable-01.jpg',
        })
        self.assertTrue(form.is_valid(), form.errors)
        produit = form.save()
        self.assertEqual(produit.caracteristiques, ['Ligne 1', 'Ligne 2'])
        self.assertEqual(produit.modeles_compatibles, ['HP 250 G7'])
        self.assertEqual(produit.images_annexes, ['img/products/portable-01.jpg'])
        self.assertEqual(produit.remise, 17)

        self.assertFalse(DemandeDepannageForm(data={'nom': 'A'}).is_valid())
        self.assertFalse(MessageContactForm(data={'nom': 'A'}).is_valid())


class AdministrationTests(DonneesBoutiqueMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        DonneesBoutiqueMixin.creer_donnees(cls)
        call_command('creer_gerant', stdout=StringIO())

    def test_compte_gerant_cree(self):
        Utilisateur = get_user_model()
        gerant = Utilisateur.objects.get(username='gerant')
        self.assertTrue(gerant.is_staff)
        self.assertFalse(gerant.is_superuser)
        self.assertTrue(gerant.check_password('Gérant2024!'))
        groupe = Group.objects.get(name='Gérant')
        self.assertIn(groupe, gerant.groups.all())
        self.assertTrue(groupe.permissions.filter(content_type__app_label='boutique').exists())
        self.assertFalse(groupe.permissions.exclude(content_type__app_label='boutique').exists())

    def test_creer_gerant_refuse_un_doublon(self):
        with self.assertRaises(CommandError):
            call_command('creer_gerant', username='gerant2', stdout=StringIO())

    def test_creer_gerant_refuse_un_nom_existant(self):
        get_user_model().objects.create_user(username='autre', password='MotDePasse123!')
        with self.assertRaises(CommandError):
            call_command('creer_gerant', username='autre', stdout=StringIO())

    def test_creer_gerant_mot_de_passe_trop_court(self):
        get_user_model().objects.all().delete()
        with self.assertRaises(CommandError):
            call_command('creer_gerant', password='court', stdout=StringIO())

    def test_administration_accessible_au_gerant(self):
        self.assertTrue(self.client.login(username='gerant', password='Gérant2024!'))
        reponse = self.client.get('/admin-secret-2024/')
        self.assertEqual(reponse.status_code, 200)
        for modele in ('categorie', 'marque', 'produit', 'service', 'demandedepannage', 'messagecontact'):
            url = f'/admin-secret-2024/boutique/{modele}/'
            self.assertEqual(self.client.get(url).status_code, 200, url)

        # Les paramètres sont un singleton : la liste redirige vers la fiche unique.
        reponse = self.client.get('/admin-secret-2024/boutique/parametresboutique/')
        self.assertEqual(reponse.status_code, 302)
        self.assertIn('/boutique/parametresboutique/1/change/', reponse['Location'])
        self.assertEqual(self.client.get(reponse['Location']).status_code, 200)

        # Le gérant n'a pas accès à la gestion des utilisateurs.
        self.assertEqual(self.client.get('/admin-secret-2024/auth/user/').status_code, 403)

    def test_fiche_produit_admin_et_validation_prix(self):
        self.assertTrue(self.client.login(username='gerant', password='Gérant2024!'))
        url = f'/admin-secret-2024/boutique/produit/{self.pc_hp.pk}/change/'
        reponse = self.client.get(url)
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'Processeur : Intel Core i5')
        self.assertContains(reponse, 'img/products/portable-detail.svg')
        self.assertContains(reponse, 'Galerie photos')
        for index in range(4):
            self.assertContains(reponse, f'name="photos-{index}-image"')
        self.assertContains(reponse, 'name="photos-TOTAL_FORMS"')

        donnees = {
            'categorie': self.ordinateurs.pk, 'marque': self.hp.pk, 'nom': 'HP 250 G9',
            'slug': 'hp-250-g9', 'description': 'Portable neuf 15,6 pouces.',
            'prix': 385000, 'prix_barre': 300000, 'etat': 'neuf', 'garantie_mois': 12,
            'stock': 4, 'image_secours': 'img/products/portable-01.jpg',
            'caracteristiques': 'Processeur : Intel Core i5', 'modeles_compatibles': '',
            'images_annexes': '', 'ordre_affichage': 0,
            'photos-TOTAL_FORMS': '0', 'photos-INITIAL_FORMS': '0',
            'photos-MIN_NUM_FORMS': '0', 'photos-MAX_NUM_FORMS': '1000',
        }
        reponse = self.client.post(url, donnees)
        self.assertEqual(reponse.status_code, 200)
        self.assertContains(reponse, 'Le prix barré doit être supérieur au prix affiché.')
        self.pc_hp.refresh_from_db()
        self.assertEqual(self.pc_hp.prix_barre, 425000)

    def test_admin_ajout_de_quatre_photos_produit(self):
        self.assertTrue(self.client.login(username='gerant', password='Gérant2024!'))
        url = f'/admin-secret-2024/boutique/produit/{self.pc_hp.pk}/change/'
        gif = (
            b'GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00'
            b'\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00'
            b'\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
        )
        donnees = {
            'categorie': self.ordinateurs.pk, 'marque': self.hp.pk, 'nom': 'HP 250 G9',
            'slug': 'hp-250-g9', 'description': 'Portable neuf 15,6 pouces.',
            'prix': 385000, 'prix_barre': 425000, 'etat': 'neuf', 'garantie_mois': 12,
            'stock': 4, 'image_secours': 'img/products/portable-01.jpg',
            'caracteristiques': 'Processeur : Intel Core i5', 'modeles_compatibles': '',
            'images_annexes': '', 'ordre_affichage': 0, 'vedette': 'on', 'publie': 'on',
            'photos-TOTAL_FORMS': '4', 'photos-INITIAL_FORMS': '0',
            'photos-MIN_NUM_FORMS': '0', 'photos-MAX_NUM_FORMS': '1000',
        }
        for index in range(4):
            donnees[f'photos-{index}-id'] = ''
            donnees[f'photos-{index}-produit'] = str(self.pc_hp.pk)
            donnees[f'photos-{index}-image'] = SimpleUploadedFile(
                f'hp-250-g9-face-{index + 1}.gif', gif, content_type='image/gif',
            )
        with tempfile.TemporaryDirectory() as media_root, self.settings(MEDIA_ROOT=media_root):
            reponse = self.client.post(url, donnees)
            self.assertEqual(reponse.status_code, 302)
            self.assertEqual(self.pc_hp.photos.count(), 4)
            self.assertEqual(self.pc_hp.image_url, '/media/produits/hp-250-g9-face-1.gif')
            self.assertEqual(self.pc_hp.galerie_urls[:4], [
                '/media/produits/hp-250-g9-face-1.gif',
                '/media/produits/hp-250-g9-face-2.gif',
                '/media/produits/hp-250-g9-face-3.gif',
                '/media/produits/hp-250-g9-face-4.gif',
            ])
            self.assertTrue(self.pc_hp.photos.first().image.storage.exists(
                self.pc_hp.photos.first().image.name
            ))

    def test_admin_non_accessible_sans_connexion(self):
        reponse = self.client.get('/admin-secret-2024/boutique/produit/')
        self.assertEqual(reponse.status_code, 302)
        self.assertTrue(reponse['Location'].startswith('/admin-secret-2024/login/'))


class CommandesTests(TestCase):
    def test_loaddata_demo_idempotent(self):
        sortie = StringIO()
        call_command('loaddata_demo', stdout=sortie)
        self.assertEqual(Categorie.objects.count(), 3)
        self.assertEqual(Marque.objects.count(), 5)
        self.assertEqual(Produit.objects.count(), 15)
        self.assertEqual(Service.objects.count(), 6)
        self.assertEqual(ParametresBoutique.objects.count(), 1)

        produit = Produit.objects.get(slug='hp-250-g9')
        self.assertEqual(produit.categorie.slug, 'ordinateurs')
        self.assertEqual(produit.marque.slug, 'hp')
        self.assertEqual(produit.image_url, '/static/img/products/portable-01.jpg')
        self.assertEqual(produit.galerie_urls, [
            '/static/img/products/portable-01.jpg',
            '/static/img/products/portable-detail.svg',
        ])
        self.assertEqual(produit.remise, 9)

        call_command('loaddata_demo', stdout=StringIO())
        self.assertEqual(Categorie.objects.count(), 3)
        self.assertEqual(Marque.objects.count(), 5)
        self.assertEqual(Produit.objects.count(), 15)
        self.assertEqual(Service.objects.count(), 6)

        batterie = Produit.objects.get(slug='batterie-hp-250-g7')
        self.assertEqual(len(batterie.modeles_compatibles), 5)
        self.assertTrue(Produit.objects.filter(slug='hp-250-g9', vedette=True).exists())

    def test_loaddata_demo_fichier_absent(self):
        with self.assertRaises(CommandError):
            call_command('loaddata_demo', fichier='chemin/inexistant.json', stdout=StringIO())

    def test_loaddata_demo_json_valide(self):
        sortie = StringIO()
        call_command('loaddata_demo', stdout=sortie)
        self.assertIn('15 produits', sortie.getvalue())
        self.assertEqual(Produit.objects.filter(publie=True).count(), 15)
