"""Modèles du projet Doudou Électronique."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .utils import formater_prix

# Seuil en dessous duquel un stock est considéré comme faible.
SEUIL_STOCK_FAIBLE = 3


def chemin_upload_produit(instance, filename):
    """Range les photos produits dans media/produits/."""
    return f'produits/{filename}'


def chemin_upload_categorie(instance, filename):
    """Range les illustrations de catégories dans media/categories/."""
    return f'categories/{filename}'


class Categorie(models.Model):
    """Catégorie de produits (ordinateurs, batteries, chargeurs)."""

    IMAGE_PAR_DEFAUT = {
        'ordinateurs': 'img/products/portable-03.jpg',
        'batteries': 'img/products/batterie-hp.svg',
        'chargeurs': 'img/products/chargeur-hp.svg',
    }

    libelle = models.CharField(_('libellé'), max_length=50, unique=True)
    slug = models.SlugField(_('slug'), max_length=50, unique=True)
    libelle_singulier = models.CharField(_('libellé singulier'), max_length=50)
    description = models.TextField(_('description'), max_length=200)
    image = models.ImageField(
        _('illustration'), upload_to=chemin_upload_categorie,
        blank=True, null=True,
    )
    ordre_affichage = models.PositiveSmallIntegerField(_('ordre d\'affichage'), default=0)
    publie = models.BooleanField(_('publié'), default=True)

    class Meta:
        verbose_name = _('catégorie')
        verbose_name_plural = _('catégories')
        ordering = ['ordre_affichage', 'libelle']

    def __str__(self):
        return self.libelle

    def get_absolute_url(self):
        return f"{reverse('catalogue')}?categorie={self.slug}"

    @property
    def image_url(self):
        """Illustration de la catégorie : upload si présent, sinon image statique."""
        if self.image:
            return self.image.url
        return static(self.IMAGE_PAR_DEFAUT.get(self.slug, 'img/products/portable-01.jpg'))


class Marque(models.Model):
    """Marque des produits."""

    nom = models.CharField(_('nom'), max_length=50, unique=True)
    slug = models.SlugField(_('slug'), max_length=50, unique=True)

    class Meta:
        verbose_name = _('marque')
        verbose_name_plural = _('marques')
        ordering = ['nom']

    def __str__(self):
        return self.nom


class Produit(models.Model):
    """Produit de la boutique : ordinateurs, batteries, chargeurs."""

    ETAT_CHOICES = [
        ('neuf', _('Neuf')),
        ('occasion', _('Occasion')),
        ('reconditionne', _('Reconditionné')),
    ]

    categorie = models.ForeignKey(
        Categorie, on_delete=models.RESTRICT,
        verbose_name=_('catégorie'), related_name='produits',
    )
    marque = models.ForeignKey(
        Marque, on_delete=models.PROTECT,
        verbose_name=_('marque'), related_name='produits',
    )
    nom = models.CharField(_('nom'), max_length=200)
    slug = models.SlugField(_('slug'), max_length=200, unique=True)
    description = models.TextField(_('description'), max_length=500)
    caracteristiques = models.JSONField(
        _('caractéristiques'), default=list,
        help_text=_('Liste des caractéristiques techniques (une par ligne)'),
    )
    prix = models.PositiveIntegerField(_('prix FCFA'), validators=[MinValueValidator(0)])
    prix_barre = models.PositiveIntegerField(
        _('prix barré FCFA'), null=True, blank=True,
        validators=[MinValueValidator(0)],
    )
    etat = models.CharField(
        _('état'), max_length=20, choices=ETAT_CHOICES, default='neuf',
    )
    garantie_mois = models.PositiveSmallIntegerField(
        _('garantie (mois)'), default=3,
        validators=[MinValueValidator(0), MaxValueValidator(36)],
    )
    stock = models.PositiveIntegerField(_('stock'), default=0, validators=[MinValueValidator(0)])
    image_principale = models.ImageField(
        _('image principale'), upload_to=chemin_upload_produit,
        blank=True, null=True,
        help_text=_('Photo envoyée depuis l’administration. Si elle est vide, l’image de secours est utilisée.'),
    )
    image_secours = models.CharField(
        _('image de secours'), max_length=200, blank=True,
        help_text=_('Chemin d’une image statique, ex. img/products/portable-01.jpg'),
    )
    images_annexes = models.JSONField(
        _('images supplémentaires'), default=list, blank=True,
        help_text=_(
            'Liste des photos additionnelles : chemins statiques (img/products/photo.svg) '
            'ou chemins de fichiers envoyés (produits/photo-2.jpg), ou URL complètes.'
        ),
    )
    modeles_compatibles = models.JSONField(
        _('modèles compatibles'), default=list, blank=True,
        help_text=_('Pour batteries/chargeurs : liste des modèles d\'ordinateur compatibles'),
    )
    vedette = models.BooleanField(_('vedette'), default=False)
    publie = models.BooleanField(_('publié'), default=True)
    ordre_affichage = models.PositiveSmallIntegerField(_('ordre d\'affichage'), default=0)
    date_creation = models.DateTimeField(_('date de création'), auto_now_add=True)
    date_modification = models.DateTimeField(_('date de modification'), auto_now=True)

    class Meta:
        verbose_name = _('produit')
        verbose_name_plural = _('produits')
        ordering = ['-vedette', 'ordre_affichage', 'nom']
        indexes = [
            models.Index(fields=['categorie', 'publie']),
            models.Index(fields=['marque']),
            models.Index(fields=['etat']),
            models.Index(fields=['vedette']),
        ]

    def __str__(self):
        return f"{self.nom} ({self.marque})"

    def get_absolute_url(self):
        return reverse('produit', kwargs={'slug': self.slug})

    @property
    def prix_formate(self):
        """Prix formaté avec séparateur de milliers et devise."""
        return formater_prix(self.prix)

    @property
    def prix_barre_formate(self):
        return formater_prix(self.prix_barre) if self.prix_barre else ''

    @property
    def remise(self):
        """Pourcentage de réduction (0 si pas de prix barré pertinent)."""
        if self.prix_barre and self.prix_barre > self.prix:
            return round((1 - self.prix / self.prix_barre) * 100)
        return 0

    @property
    def en_stock(self):
        return self.stock > 0

    @property
    def stock_classe(self):
        """Classe CSS de stock."""
        if self.stock == 0:
            return 'stock--rupture'
        if self.stock <= SEUIL_STOCK_FAIBLE:
            return 'stock--faible'
        return 'stock--en-stock'

    @property
    def stock_libelle(self):
        if self.stock == 0:
            return 'Rupture'
        if self.stock <= SEUIL_STOCK_FAIBLE:
            return 'Stock faible'
        return 'En stock'

    @property
    def stock_note(self):
        """Précision affichée à côté du libellé de stock sur la fiche produit."""
        if self.stock == 0:
            return '(réapprovisionnement sur demande)'
        if self.stock <= SEUIL_STOCK_FAIBLE:
            return f"({self.stock} restant{'s' if self.stock > 1 else ''})"
        return ''

    @property
    def garantie_libelle(self):
        """Durée de garantie lisible (ou mention non applicable)."""
        if self.garantie_mois and self.garantie_mois > 0:
            return f'{self.garantie_mois} mois'
        return 'Non applicable'

    @property
    def image_url(self):
        """Image principale : première photo de la galerie, sinon image de secours."""
        if self.pk:
            for photo in self.photos.all():
                if photo.image:
                    return photo.image.url
        if self.image_principale:
            return self.image_principale.url
        if self.image_secours:
            if self.image_secours.startswith(('http://', 'https://', '/')):
                return self.image_secours
            return static(self.image_secours)
        slug = self.categorie.slug if self.categorie_id else ''
        return static(Categorie.IMAGE_PAR_DEFAUT.get(slug, 'img/products/portable-01.jpg'))

    @property
    def galerie_urls(self):
        """Toutes les photos de la galerie (galerie, principale puis annexes, sans doublon)."""
        images = []
        if self.pk:
            for photo in self.photos.all():
                if photo.image and photo.image.url not in images:
                    images.append(photo.image.url)
        if self.image_principale and self.image_principale.url not in images:
            images.append(self.image_principale.url)
        if not images:
            images.append(self.image_url)
        for chemin in self.images_annexes or []:
            if not isinstance(chemin, str) or not chemin.strip():
                continue
            chemin = chemin.strip()
            if chemin.startswith(('http://', 'https://', '/')):
                url = chemin
            elif chemin.startswith('static/'):
                url = static(chemin[len('static/'):])
            elif chemin.startswith('img/'):
                url = static(chemin)
            else:
                url = f'/media/{chemin.lstrip("/")}'
            if url not in images:
                images.append(url)
        return images

    @property
    def description_courte(self):
        """Description tronquée pour les métadonnées SEO."""
        if len(self.description) <= 155:
            return self.description
        return self.description[:152].rstrip() + '…'


class PhotoProduit(models.Model):
    """Photo supplémentaire de la galerie d'un produit (plusieurs photos par article)."""

    produit = models.ForeignKey(
        Produit, on_delete=models.CASCADE,
        verbose_name=_('produit'), related_name='photos',
    )
    image = models.ImageField(_('photo'), upload_to=chemin_upload_produit)
    legende = models.CharField(_('légende'), max_length=150, blank=True)
    ordre = models.PositiveSmallIntegerField(_('ordre d’affichage'), default=0)
    date_ajout = models.DateTimeField(_('date d’ajout'), auto_now_add=True)

    class Meta:
        verbose_name = _('photo du produit')
        verbose_name_plural = _('photos du produit')
        ordering = ['ordre', 'id']

    def __str__(self):
        return self.legende or f'Photo du produit {self.produit_id}'


class Service(models.Model):
    """Service de maintenance informatique."""

    ICONE_CHOICES = [
        ('wrench', _('Clef à molette')),
        ('monitor', _('Écran')),
        ('bouclier', _('Bouclier')),
        ('battery', _('Batterie')),
        ('database', _('Base de données')),
        ('building', _('Bâtiment')),
    ]
    titre = models.CharField(_('titre'), max_length=100)
    slug = models.SlugField(_('slug'), max_length=100, unique=True)
    description = models.TextField(_('description'), max_length=300)
    icone = models.CharField(
        _('icône'), max_length=20, choices=ICONE_CHOICES, default='wrench',
    )
    prix_indicatif = models.CharField(
        _('prix indicatif'), max_length=20, default='Sur devis',
    )
    publie = models.BooleanField(_('publié'), default=True)
    ordre_affichage = models.PositiveSmallIntegerField(_('ordre d\'affichage'), default=0)
    date_creation = models.DateTimeField(_('date de création'), auto_now_add=True)

    class Meta:
        verbose_name = _('service')
        verbose_name_plural = _('services')
        ordering = ['ordre_affichage', 'titre']

    def __str__(self):
        return f"{self.titre} — {self.get_icone_display()}"


class ParametresBoutique(models.Model):
    """Paramètres de la boutique (instance unique, pk=1)."""

    nom = models.CharField(_('nom'), max_length=100, default='Doudou Électronique')
    nom_court = models.CharField(_('nom court'), max_length=20, default='Doudou')
    signature = models.CharField(
        _('signature'), max_length=120,
        default='Électronique & maintenance informatique',
    )
    telephone = models.CharField(_('téléphone affiché'), max_length=20, default='07 48 42 66 07')
    telephone_lien = models.CharField(
        _('lien téléphonique'), max_length=30, default='tel:+2250748426607',
        help_text=_('Lien cliquable, ex. tel:+2250748426607'),
    )
    whatsapp = models.CharField(
        _('numéro WhatsApp (format international sans +)'), max_length=20,
        default='2250748426607',
    )
    email = models.EmailField(
        _('email'), max_length=100, default='contact@doudouelectronique.com',
    )
    email_provisoire = models.BooleanField(_('email provisoire'), default=True)
    domaine = models.CharField(
        _('domaine'), max_length=100, default='doudouelectronique.com',
    )
    site_url = models.URLField(
        _('URL du site'), max_length=200, default='https://doudouelectronique.com',
    )
    devise = models.CharField(_('devise'), max_length=5, default='FCFA')
    separateur_milliers = models.CharField(
        _('séparateur de milliers'), max_length=5, default=' ',
    )
    pays = models.CharField(_('pays'), max_length=50, default='Côte d’Ivoire')
    adresse = models.TextField(_('adresse'), blank=True)
    horaires = models.CharField(_('horaires'), max_length=100, blank=True)
    message_whatsapp_general = models.CharField(
        _('message WhatsApp général'), max_length=300,
        default="Bonjour Doudou Électronique, j'ai une question.",
    )
    message_whatsapp_depannage = models.CharField(
        _('message WhatsApp dépannage'), max_length=300,
        default=(
            "Bonjour Doudou Électronique, j'ai besoin d'un dépannage informatique. "
            "Pouvez-vous me conseiller ?"
        ),
    )
    pied_site_texte = models.CharField(
        _('texte du pied de page'), max_length=250,
        default='Ordinateurs, batteries et chargeurs. Commande et conseils sur WhatsApp.',
    )
    produits_par_page = models.PositiveSmallIntegerField(
        _('produits par page'), default=12,
        validators=[MinValueValidator(1), MaxValueValidator(48)],
    )
    reseaux_sociaux = models.JSONField(
        _('réseaux sociaux'), default=dict, blank=True,
        help_text=_('Dictionnaire avec clés éventuelles : facebook, twitter, linkedin, urls'),
    )
    date_creation = models.DateTimeField(_('date de création'), auto_now_add=True)
    date_modification = models.DateTimeField(_('date de modification'), auto_now=True)

    class Meta:
        verbose_name = _('paramètres boutique')
        verbose_name_plural = _('paramètres boutique')

    def __str__(self):
        return self.nom

    def save(self, *args, **kwargs):
        # Singleton : l'instance unique porte toujours la clé 1.
        self.pk = 1
        # Sans date de création, la première sauvegarde ferait un UPDATE sans
        # effet puis un INSERT avec une date NULL (auto_now_add ne s'applique
        # qu'aux ajouts) : on renseigne donc la valeur avant l'enregistrement.
        if self.date_creation is None:
            self.date_creation = timezone.now()
        super().save(*args, **kwargs)

    @classmethod
    def get_instance(cls):
        """Retourne l'instance unique, en la créant si nécessaire."""
        obj, _created = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def whatsapp_url(self):
        return f'https://wa.me/{self.whatsapp}'


class DemandeDepannage(models.Model):
    """Demande de dépannage reçue via le formulaire du site."""

    nom = models.CharField(_('nom complet'), max_length=120)
    telephone = models.CharField(_('téléphone'), max_length=24)
    appareil = models.CharField(_('appareil'), max_length=150)
    description = models.TextField(_('description du problème'))
    email = models.EmailField(_('email'), max_length=100, blank=True)
    date_creation = models.DateTimeField(_('date de création'), auto_now_add=True)
    lu = models.BooleanField(_('lu'), default=False)
    repondu = models.BooleanField(_('répondu'), default=False)

    class Meta:
        verbose_name = _('demande de dépannage')
        verbose_name_plural = _('demandes de dépannage')
        ordering = ['-date_creation']

    def __str__(self):
        return f"Dépannage de {self.nom} — {self.appareil}"


class MessageContact(models.Model):
    """Message de contact reçu via le formulaire du site."""

    nom = models.CharField(_('nom complet'), max_length=120)
    coordonnee = models.CharField(
        _('téléphone ou email'), max_length=120,
        help_text=_('Numéro de téléphone ivoirien ou adresse email'),
    )
    sujet = models.CharField(_('sujet'), max_length=150)
    message = models.TextField(_('message'))
    date_creation = models.DateTimeField(_('date de création'), auto_now_add=True)
    lu = models.BooleanField(_('lu'), default=False)

    class Meta:
        verbose_name = _('message de contact')
        verbose_name_plural = _('messages de contact')
        ordering = ['-date_creation']

    def __str__(self):
        return f"Message de {self.nom} — {self.sujet}"
