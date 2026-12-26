"""Vues publiques du projet Doudou Électronique."""

import json

from django.core.paginator import Paginator
from django.db.models import Case, Count, IntegerField, Q, TextField, Value, When
from django.db.models.functions import Cast
from django.http import QueryDict
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from .forms import DemandeDepannageForm, MessageContactForm
from .models import (
    SEUIL_STOCK_FAIBLE, Categorie, Marque, ParametresBoutique, Produit, Service,
)
from .utils import (
    formater_prix, lien_whatsapp_contact, lien_whatsapp_demande, lien_whatsapp_produit,
)

TRIS_AUTORISES = ('pertinence', 'prix-asc', 'prix-desc', 'nom-asc')
TRIS_LIBELLES = {
    'pertinence': 'Pertinence',
    'prix-asc': 'Prix croissant',
    'prix-desc': 'Prix décroissant',
    'nom-asc': 'Nom (A à Z)',
}
DISPONIBILITES_AUTORISEES = ('en-stock', 'stock-faible', 'rupture')
DISPONIBILITES_LIBELLES = {
    '': 'Toutes les disponibilités',
    'en-stock': 'En stock',
    'stock-faible': 'Stock faible',
    'rupture': 'Rupture',
}
CATEGORIES_COMPATIBILITE = ('batteries', 'chargeurs')
TYPES_CONDITION = {
    'neuf': 'https://schema.org/NewCondition',
    'occasion': 'https://schema.org/UsedCondition',
    'reconditionne': 'https://schema.org/RefurbishedCondition',
}


# --------------------------------------------------------------------------- #
# Aides internes
# --------------------------------------------------------------------------- #

def _liste_parametre(request, nom):
    """Lit un paramètre GET, en acceptant les valeurs répétées ou séparées par des virgules."""
    valeurs = []
    for brut in request.GET.getlist(nom):
        for morceau in brut.split(','):
            morceau = morceau.strip()
            if morceau and morceau not in valeurs:
                valeurs.append(morceau)
    return valeurs


def _entier_ou_none(valeur):
    """Convertit un paramètre en entier positif ou renvoie None."""
    if valeur in (None, ''):
        return None
    try:
        entier = int(str(valeur).strip())
    except (TypeError, ValueError):
        return None
    return entier if entier >= 0 else None


def _soumission_autorisee(request, cle, delai=30):
    """Anti-spam simple : une soumission toutes les `delai` secondes par session."""
    maintenant = timezone.now().timestamp()
    precedent = request.session.get(f'soumission_{cle}')
    if not precedent:
        return True
    try:
        return (maintenant - float(precedent)) >= delai
    except (TypeError, ValueError):
        return True


def _memoriser_soumission(request, cle):
    request.session[f'soumission_{cle}'] = timezone.now().timestamp()


def _url_absolue(url, site):
    """Rend une URL d'image absolue à partir de l'URL du site."""
    if url.startswith(('http://', 'https://')):
        return url
    return f"{site.rstrip('/')}/{url.lstrip('/')}"


# --------------------------------------------------------------------------- #
# Pages
# --------------------------------------------------------------------------- #

def accueil(request):
    """Page d'accueil : catégories, produits vedettes et aperçu des services."""
    config = ParametresBoutique.get_instance()
    categories = list(
        Categorie.objects.filter(publie=True)
        .annotate(nb_produits=Count('produits', filter=Q(produits__publie=True)))
        .order_by('ordre_affichage', 'libelle')
    )
    produits_vedettes = list(
        Produit.objects.filter(publie=True, stock__gt=0, vedette=True)
        .select_related('categorie', 'marque')
        .prefetch_related('photos')
        .order_by('ordre_affichage', 'nom')[:6]
    )
    if not produits_vedettes:
        produits_vedettes = list(
            Produit.objects.filter(publie=True, stock__gt=0)
            .select_related('categorie', 'marque')
            .prefetch_related('photos')
            .order_by('-date_creation', 'nom')[:6]
        )
    services = list(
        Service.objects.filter(publie=True).order_by('ordre_affichage', 'titre')[:3]
    )
    return render(request, 'accueil.html', {
        'titre_page': 'Doudou Électronique | Ordinateurs, batteries & maintenance',
        'description_page': (
            'Doudou Électronique en Côte d’Ivoire\u00a0: ordinateurs, batteries et chargeurs, '
            'conseils avant achat, commande sur WhatsApp et services de maintenance informatique.'
        ),
        'og_type': 'website',
        'categories': categories,
        'produits_vedettes': produits_vedettes,
        'services': services,
    })


def catalogue(request):
    """Catalogue filtrable : catégorie, marque, prix, état, disponibilité, modèle, recherche."""
    config = ParametresBoutique.get_instance()
    produits_qs = (
        Produit.objects.filter(publie=True)
        .select_related('categorie', 'marque')
        .prefetch_related('photos')
        .annotate(
            modeles_texte=Cast('modeles_compatibles', TextField()),
            caracteristiques_texte=Cast('caracteristiques', TextField()),
        )
    )

    toutes_categories = list(
        Categorie.objects.filter(publie=True)
        .annotate(nb_produits=Count('produits', filter=Q(produits__publie=True)))
        .order_by('ordre_affichage', 'libelle')
    )
    marques = list(
        Marque.objects.annotate(nb_produits=Count('produits', filter=Q(produits__publie=True)))
        .filter(nb_produits__gt=0)
        .order_by('nom')
    )
    compteurs_etats = {
        ligne['etat']: ligne['total']
        for ligne in Produit.objects.filter(publie=True)
        .values('etat').annotate(total=Count('id'))
    }
    etats = [
        {'code': code, 'libelle': libelle, 'total': compteurs_etats.get(code, 0)}
        for code, libelle in Produit.ETAT_CHOICES
    ]
    total_produits = Produit.objects.filter(publie=True).count()

    # --- Lecture des filtres -------------------------------------------------
    # Les valeurs sont normalisées en slugs : « HP » et « hp » désignent la même marque,
    # et « toutes » (ancienne URL du front) équivaut à « toutes les catégories ».
    categories_choisies = [
        valeur for valeur in (slugify(v) for v in _liste_parametre(request, 'categorie'))
        if valeur and valeur != 'toutes'
    ]
    marques_choisies = [
        valeur for valeur in (slugify(v) for v in _liste_parametre(request, 'marque'))
        if valeur
    ]
    etats_choisis = [
        code for code in _liste_parametre(request, 'etat')
        if code in dict(Produit.ETAT_CHOICES)
    ]
    prix_min = _entier_ou_none(request.GET.get('prix_min'))
    prix_max = _entier_ou_none(request.GET.get('prix_max'))
    dispo_brut = (request.GET.get('dispo') or request.GET.get('disponibilite') or '').strip()
    if dispo_brut == 'tous':
        dispo_brut = ''
    dispo = dispo_brut if dispo_brut in DISPONIBILITES_AUTORISEES else ''
    modele = (request.GET.get('modele') or '').strip()
    recherche = (request.GET.get('q') or '').strip()
    tri_brut = request.GET.get('tri', 'pertinence')
    tri = tri_brut if tri_brut in TRIS_AUTORISES else 'pertinence'

    # --- Application des filtres --------------------------------------------
    if categories_choisies:
        produits_qs = produits_qs.filter(categorie__slug__in=categories_choisies)

    if marques_choisies:
        produits_qs = produits_qs.filter(marque__slug__in=marques_choisies)

    if etats_choisis:
        produits_qs = produits_qs.filter(etat__in=etats_choisis)

    if prix_min is not None:
        produits_qs = produits_qs.filter(prix__gte=prix_min)

    if prix_max is not None:
        produits_qs = produits_qs.filter(prix__lte=prix_max)

    if dispo == 'en-stock':
        produits_qs = produits_qs.filter(stock__gt=0)
    elif dispo == 'stock-faible':
        produits_qs = produits_qs.filter(stock__gt=0, stock__lte=SEUIL_STOCK_FAIBLE)
    elif dispo == 'rupture':
        produits_qs = produits_qs.filter(stock=0)

    if modele:
        produits_qs = produits_qs.filter(categorie__slug__in=CATEGORIES_COMPATIBILITE)
        for token in modele.lower().split():
            produits_qs = produits_qs.filter(modeles_texte__icontains=token)

    if recherche:
        for token in recherche.lower().split():
            produits_qs = produits_qs.filter(
                Q(nom__icontains=token)
                | Q(marque__nom__icontains=token)
                | Q(description__icontains=token)
                | Q(categorie__libelle__icontains=token)
                | Q(modeles_texte__icontains=token)
                | Q(caracteristiques_texte__icontains=token)
            )

    # --- Tri -----------------------------------------------------------------
    if tri == 'prix-asc':
        produits_qs = produits_qs.order_by('prix', 'nom')
    elif tri == 'prix-desc':
        produits_qs = produits_qs.order_by('-prix', 'nom')
    elif tri == 'nom-asc':
        produits_qs = produits_qs.order_by('nom')
    else:
        produits_qs = produits_qs.order_by('-vedette', 'ordre_affichage', 'nom')

    # --- Pagination ----------------------------------------------------------
    paginator = Paginator(produits_qs, config.produits_par_page or 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    # Paramètres propres (sans page, sans valeurs vides) pour les liens de pagination.
    params_propres = QueryDict(mutable=True)
    for valeur in categories_choisies:
        params_propres.appendlist('categorie', valeur)
    for valeur in marques_choisies:
        params_propres.appendlist('marque', valeur)
    for valeur in etats_choisis:
        params_propres.appendlist('etat', valeur)
    if prix_min is not None:
        params_propres['prix_min'] = str(prix_min)
    if prix_max is not None:
        params_propres['prix_max'] = str(prix_max)
    if dispo:
        params_propres['dispo'] = dispo
    if modele:
        params_propres['modele'] = modele
    if recherche:
        params_propres['q'] = recherche
    if tri != 'pertinence':
        params_propres['tri'] = tri

    url_catalogue = reverse('catalogue')

    def url_page(numero):
        params = params_propres.copy()
        if numero and numero > 1:
            params['page'] = str(numero)
        elif 'page' in params:
            params.pop('page')
        query = params.urlencode()
        return f'{url_catalogue}?{query}' if query else url_catalogue

    pages = []
    for element in paginator.get_elided_page_range(page_obj.number, on_each_side=1, on_ends=1):
        if isinstance(element, int):
            pages.append({
                'numero': element,
                'actif': element == page_obj.number,
                'url': url_page(element),
            })
        else:
            pages.append({'ellipse': True, 'url': ''})

    # --- Options d'affichage des filtres ------------------------------------
    categories_options = [
        {
            'slug': categorie.slug,
            'libelle': categorie.libelle,
            'total': categorie.nb_produits,
            'actif': categorie.slug in categories_choisies,
            'id': f'categorie-{categorie.slug}',
        }
        for categorie in toutes_categories
    ]
    marques_options = [
        {
            'slug': marque.slug,
            'nom': marque.nom,
            'total': marque.nb_produits,
            'actif': marque.slug in marques_choisies,
            'id': f'marque-{marque.slug}',
        }
        for marque in marques
    ]
    etats_options = [
        {
            'code': etat['code'],
            'libelle': etat['libelle'],
            'total': etat['total'],
            'actif': etat['code'] in etats_choisis,
            'id': f'etat-{etat["code"]}',
        }
        for etat in etats
    ]
    dispos_options = [
        {'code': code, 'libelle': libelle, 'actif': code == dispo}
        for code, libelle in DISPONIBILITES_LIBELLES.items()
    ]
    tris_options = [
        {'code': code, 'libelle': TRIS_LIBELLES[code], 'actif': code == tri}
        for code in TRIS_AUTORISES
    ]

    filtres = {
        'categories': categories_choisies,
        'marques': marques_choisies,
        'etats': etats_choisis,
        'prix_min': '' if prix_min is None else prix_min,
        'prix_max': '' if prix_max is None else prix_max,
        'dispo': dispo,
        'modele': modele,
        'q': recherche,
        'tri': tri,
    }

    groupes_actifs = [
        bool(categories_choisies),
        bool(marques_choisies),
        bool(etats_choisis),
        prix_min is not None or prix_max is not None,
        bool(dispo),
        bool(modele),
        bool(recherche),
    ]

    titre_catalogue = 'Tous nos produits'
    if len(categories_choisies) == 1:
        categorie_unique = next(
            (c for c in toutes_categories if c.slug == categories_choisies[0]), None
        )
        if categorie_unique:
            titre_catalogue = categorie_unique.libelle

    return render(request, 'shop.html', {
        'titre_page': f'{titre_catalogue} — Catalogue — {config.nom}',
        'description_page': (
            'Parcourez le catalogue Doudou Électronique\u00a0: ordinateurs portables, '
            'batteries et chargeurs. Filtrez par catégorie, marque, prix, état et '
            'disponibilité, ou cherchez par modèle d’ordinateur.'
        ),
        'og_type': 'website',
        'categories': toutes_categories,
        'categories_options': categories_options,
        'toutes_categories_actives': not categories_choisies,
        'marques': marques,
        'marques_options': marques_options,
        'etats_options': etats_options,
        'etats': etats,
        'dispos_options': dispos_options,
        'tris_options': tris_options,
        'total_produits': total_produits,
        'page_obj': page_obj,
        'pages': pages,
        'page_precedente_url': url_page(page_obj.number - 1) if page_obj.has_previous() else '',
        'page_suivante_url': url_page(page_obj.number + 1) if page_obj.has_next() else '',
        'is_paginated': page_obj.has_other_pages(),
        'query_sans_page': params_propres.urlencode(),
        'filtres': filtres,
        'nb_filtres_actifs': sum(groupes_actifs),
        'titre_catalogue': titre_catalogue,
    })


def produit(request, slug):
    """Fiche détaillée d'un produit publié."""
    config = ParametresBoutique.get_instance()
    produit_obj = get_object_or_404(
        Produit.objects.select_related('categorie', 'marque').prefetch_related('photos'),
        slug=slug, publie=True,
    )
    # Permet au context processor de surligner la bonne catégorie dans le menu.
    request.categorie_active = produit_obj.categorie.slug

    similaires = list(
        Produit.objects.filter(categorie=produit_obj.categorie, publie=True)
        .exclude(pk=produit_obj.pk)
        .select_related('categorie', 'marque')
        .prefetch_related('photos')
        .annotate(
            priorite_marque=Case(
                When(marque_id=produit_obj.marque_id, then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            )
        )
        .order_by('priorite_marque', '-vedette', 'ordre_affichage', 'nom')[:4]
    )

    site = config.site_url.rstrip('/')
    galerie = produit_obj.galerie_urls
    images_absolues = [_url_absolue(image, site) for image in galerie]
    quantite_max = produit_obj.stock if produit_obj.stock > 0 else 10
    url_produit = f'{site}{produit_obj.get_absolute_url()}'

    donnees_structurees = {
        '@context': 'https://schema.org',
        '@type': 'Product',
        'name': produit_obj.nom,
        'description': produit_obj.description,
        'sku': produit_obj.slug,
        'brand': {'@type': 'Brand', 'name': produit_obj.marque.nom},
        'category': produit_obj.categorie.libelle,
        'image': images_absolues,
        'offers': {
            '@type': 'Offer',
            'url': url_produit,
            'priceCurrency': 'XOF',
            'price': produit_obj.prix,
            'availability': (
                'https://schema.org/InStock' if produit_obj.en_stock
                else 'https://schema.org/OutOfStock'
            ),
            'itemCondition': TYPES_CONDITION.get(
                produit_obj.etat, 'https://schema.org/NewCondition'
            ),
        },
    }

    description_seo = (
        f"{produit_obj.description_courte} Prix indicatif : "
        f"{formater_prix(produit_obj.prix, config)}."
    )

    return render(request, 'product.html', {
        'titre_page': f'{produit_obj.nom} — {produit_obj.categorie.libelle} — {config.nom}',
        'description_page': description_seo,
        'og_type': 'product',
        'og_image_absolue': images_absolues[0],
        'canonical_url': url_produit,
        'produit': produit_obj,
        'similaires': similaires,
        'quantite_max': quantite_max,
        'galerie': galerie,
        'lien_whatsapp': lien_whatsapp_produit(produit_obj, 1, config),
        'produit_json_ld': json.dumps(donnees_structurees, ensure_ascii=False).replace('<', '\\u003c'),
        'produit_donnees': {
            'nom': produit_obj.nom,
            'slug': produit_obj.slug,
            'prix': produit_obj.prix,
            'stock': produit_obj.stock,
            'url': produit_obj.get_absolute_url(),
            'quantite_max': quantite_max,
        },
    })


def services(request):
    """Services de maintenance et formulaire de demande de dépannage."""
    config = ParametresBoutique.get_instance()
    liste_services = list(
        Service.objects.filter(publie=True).order_by('ordre_affichage', 'titre')
    )
    contexte = {
        'titre_page': 'Services de maintenance informatique | Doudou Électronique',
        'description_page': (
            'Dépannage informatique, installation de Windows, nettoyage et antivirus, '
            'remplacement de batterie, d’écran ou de disque, récupération de données et '
            'contrat d’entretien pour entreprises en Côte d’Ivoire.'
        ),
        'og_type': 'website',
        'services': liste_services,
    }

    if request.method == 'POST':
        form = DemandeDepannageForm(request.POST)
        if not _soumission_autorisee(request, 'depannage'):
            form.add_error(
                None,
                "Votre demande précédente vient d'être envoyée. "
                "Merci de patienter quelques secondes avant de réessayer.",
            )
        elif form.is_valid():
            demande = form.save()
            _memoriser_soumission(request, 'depannage')
            contexte.update({
                'demande_envoyee': True,
                'demande': demande,
                'lien_whatsapp_confirmation': lien_whatsapp_demande(demande, config),
                'form': DemandeDepannageForm(),
            })
            return render(request, 'services.html', contexte)
    else:
        form = DemandeDepannageForm()

    contexte['form'] = form
    return render(request, 'services.html', contexte)


def contact(request):
    """Page de contact et formulaire de message."""
    config = ParametresBoutique.get_instance()
    contexte = {
        'titre_page': 'Contact — Conseil, devis et commande | Doudou Électronique',
        'description_page': (
            'Contactez Doudou Électronique en Côte d’Ivoire\u00a0: téléphone, WhatsApp, '
            'e-mail ou formulaire de contact pour une question sur un produit, une '
            'compatibilité ou une intervention.'
        ),
        'og_type': 'website',
    }

    if request.method == 'POST':
        form = MessageContactForm(request.POST)
        if not _soumission_autorisee(request, 'contact'):
            form.add_error(
                None,
                "Votre message précédent vient d'être envoyé. "
                "Merci de patienter quelques secondes avant de réessayer.",
            )
        elif form.is_valid():
            message = form.save()
            _memoriser_soumission(request, 'contact')
            contexte.update({
                'form_envoye': True,
                'message_envoye': message,
                'lien_whatsapp_confirmation': lien_whatsapp_contact(message, config),
                'form': MessageContactForm(),
            })
            return render(request, 'contact.html', contexte)
    else:
        form = MessageContactForm()

    contexte['form'] = form
    return render(request, 'contact.html', contexte)


def erreur_404(request, exception=None):
    """Page d'erreur 404 personnalisée."""
    return render(request, '404.html', {
        'titre_page': 'Page introuvable (404) | Doudou Électronique',
        'description_page': (
            'La page demandée est introuvable sur le site Doudou Électronique. Revenez à '
            'l’accueil ou consultez le catalogue d’ordinateurs, de batteries et de chargeurs.'
        ),
        'og_type': 'website',
    }, status=404)


def erreur_500(request):
    """Page d'erreur 500 personnalisée."""
    return render(request, '500.html', {
        'titre_page': 'Erreur serveur (500) | Doudou Électronique',
        'description_page': (
            'Une erreur inattendue s’est produite. Réessayez dans un instant ou écrivez-nous '
            'sur WhatsApp.'
        ),
        'og_type': 'website',
    }, status=500)
