"""Context processors du projet Doudou Électronique."""

from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone

from .utils import (
    lien_whatsapp_depannage_general,
    lien_whatsapp_general,
    message_depannage_general,
    message_general,
)


def _valeurs_config(params):
    """Dictionnaire de configuration de la boutique utilisé par les templates."""
    nom = params.nom or 'Doudou Électronique'
    nom_court = params.nom_court or 'Doudou'
    retour = {
        'nom': nom,
        'nom_court': nom_court,
        'nom_suite': nom.replace(nom_court, '').strip() or 'Électronique',
        'signature': params.signature,
        'telephone': params.telephone,
        'telephone_affiche': params.telephone,
        'telephone_lien': params.telephone_lien,
        'whatsapp': params.whatsapp,
        'whatsapp_url': params.whatsapp_url,
        'email': params.email,
        'email_provisoire': params.email_provisoire,
        'domaine': params.domaine,
        'site_url': params.site_url,
        'devise': params.devise,
        'separateur_milliers': params.separateur_milliers,
        'pays': params.pays,
        'adresse': params.adresse,
        'horaires': params.horaires,
        'mention_catalogue': params.mention_catalogue,
        'pied_site_texte': params.pied_site_texte,
        'produits_par_page': params.produits_par_page,
        'message_whatsapp_general': params.message_whatsapp_general,
        'message_whatsapp_depannage': params.message_whatsapp_depannage,
        'reseaux_sociaux': params.reseaux_sociaux or {},
    }
    retour['whatsapp_general_url'] = lien_whatsapp_general(retour)
    retour['whatsapp_depannage_url'] = lien_whatsapp_depannage_general(retour)
    return retour


def _navigation(request):
    """Liens de navigation principale avec état actif calculé par requête."""
    url_accueil = reverse('accueil')
    url_catalogue = reverse('catalogue')
    url_services = reverse('services')
    url_contact = reverse('contact')
    chemin = request.path
    categorie_active = request.GET.get('categorie', '')
    # Sur une fiche produit, la vue indique la catégorie du produit affiché.
    if not categorie_active:
        categorie_active = getattr(request, 'categorie_active', '')

    definitions = [
        ('accueil', 'Accueil', url_accueil, 'accueil', ''),
        ('ordinateurs', 'Ordinateurs', f'{url_catalogue}?categorie=ordinateurs', 'catalogue', 'ordinateurs'),
        ('batteries', 'Batteries', f'{url_catalogue}?categorie=batteries', 'catalogue', 'batteries'),
        ('chargeurs', 'Chargeurs', f'{url_catalogue}?categorie=chargeurs', 'catalogue', 'chargeurs'),
        ('services', 'Services', url_services, 'services', ''),
        ('contact', 'Contact', url_contact, 'contact', ''),
    ]

    navigation = []
    for identifiant, libelle, href, page, categorie in definitions:
        if page == 'accueil':
            actif = chemin == url_accueil
        elif page == 'catalogue':
            est_catalogue = chemin.startswith(url_catalogue) or chemin.startswith('/produit/')
            if est_catalogue and categorie:
                actif = categorie_active == categorie
            else:
                actif = False
        else:
            actif = chemin.startswith(href)
        navigation.append({
            'id': identifiant,
            'libelle': libelle,
            'href': href,
            'page': page,
            'categorie': categorie,
            'actif': actif,
        })
    return navigation


def boutique(request):
    """Contexte commun à tous les templates : config, navigation, catégories."""
    from .models import Categorie, ParametresBoutique

    try:
        params = ParametresBoutique.get_instance()
    except Exception:  # base non migrée (ex. premier lancement)
        params = ParametresBoutique()

    config_boutique = _valeurs_config(params)

    try:
        categories = list(
            Categorie.objects.filter(publie=True).order_by('ordre_affichage', 'libelle')
        )
    except Exception:
        categories = []

    site = config_boutique['site_url'].rstrip('/')
    chemin = request.path if request.path.startswith('/') else f'/{request.path}'
    canonical_url = f'{site}{chemin}' if site else request.build_absolute_uri(request.path)
    og_image_absolue = f"{site}{static('img/og-cover.png')}"

    return {
        'config_boutique': config_boutique,
        'config_js': {
            'nom': config_boutique['nom'],
            'nom_court': config_boutique['nom_court'],
            'site_url': site,
            'whatsapp': config_boutique['whatsapp'],
            'whatsapp_url': config_boutique['whatsapp_url'],
            'devise': config_boutique['devise'],
            'separateur_milliers': config_boutique['separateur_milliers'],
            'message_general': message_general(config_boutique),
            'message_depannage': message_depannage_general(config_boutique),
        },
        'navigation': _navigation(request),
        'categories': categories,
        'annee_courante': timezone.localdate().year,
        'canonical_url': canonical_url,
        'og_image_absolue': og_image_absolue,
    }
