"""Utilitaires du projet Doudou Électronique (formatage, liens WhatsApp)."""

from urllib.parse import quote


def _cfg(config, cle, defaut=''):
    """Lit une valeur de configuration depuis un modèle ou un dictionnaire."""
    if config is None:
        return defaut
    if isinstance(config, dict):
        valeur = config.get(cle, defaut)
    else:
        valeur = getattr(config, cle, defaut)
    return defaut if valeur in (None, '') else valeur


def _resoudre_config(config):
    if config is not None:
        return config
    from .models import ParametresBoutique
    return ParametresBoutique.get_instance()


def formater_prix(valeur, config=None, separateur=None, devise=None):
    """Formate un montant en entier avec séparateur de milliers et devise."""
    try:
        montant = int(round(float(valeur)))
    except (TypeError, ValueError):
        return ''
    sep = separateur if separateur is not None else _cfg(config, 'separateur_milliers', ' ')
    dev = devise if devise is not None else _cfg(config, 'devise', 'FCFA')
    chiffres = f'{abs(montant):,}'.replace(',', sep)
    return f"{'-' if montant < 0 else ''}{chiffres} {dev}"


def lien_whatsapp(message, config=None):
    """Construit un lien wa.me avec un message encodé proprement."""
    config = _resoudre_config(config)
    base = _cfg(config, 'whatsapp_url', '')
    if not base:
        base = f"https://wa.me/{_cfg(config, 'whatsapp', '')}"
    return f"{base}?text={quote(message, safe='')}"


def message_general(config=None):
    config = _resoudre_config(config)
    return _cfg(
        config, 'message_whatsapp_general',
        "Bonjour Doudou Électronique, j'ai une question.",
    )


def message_depannage_general(config=None):
    config = _resoudre_config(config)
    return _cfg(
        config, 'message_whatsapp_depannage',
        "Bonjour Doudou Électronique, j'ai besoin d'un dépannage informatique. "
        "Pouvez-vous me conseiller ?",
    )


def lien_whatsapp_general(config=None):
    config = _resoudre_config(config)
    return lien_whatsapp(message_general(config), config)


def lien_whatsapp_depannage_general(config=None):
    config = _resoudre_config(config)
    return lien_whatsapp(message_depannage_general(config), config)


def message_produit(produit, quantite=1, config=None):
    """Message pré-rempli de commande d'un produit."""
    config = _resoudre_config(config)
    try:
        quantite = max(1, int(quantite))
    except (TypeError, ValueError):
        quantite = 1
    site = _cfg(config, 'site_url', '').rstrip('/')
    lignes = [
        f"Bonjour {_cfg(config, 'nom', 'Doudou Électronique')},",
        'Je souhaite commander le produit suivant :',
        '',
        f'Produit : {produit.nom}',
        f'Référence : {produit.slug}',
        f'Prix unitaire : {formater_prix(produit.prix, config)}',
        f'Quantité : {quantite}',
        f'Total indicatif : {formater_prix(produit.prix * quantite, config)}',
        f'Lien : {site}{produit.get_absolute_url()}',
    ]
    if produit.stock <= 0:
        lignes.extend([
            '',
            'Le produit est indiqué en rupture de stock : merci de me prévenir dès son retour.',
        ])
    lignes.extend(['', 'Merci de me confirmer la disponibilité et les modalités de commande.'])
    return '\n'.join(lignes)


def lien_whatsapp_produit(produit, quantite=1, config=None):
    config = _resoudre_config(config)
    return lien_whatsapp(message_produit(produit, quantite, config), config)


def message_service(service, config=None):
    config = _resoudre_config(config)
    return (
        f"Bonjour {_cfg(config, 'nom', 'Doudou Électronique')}, "
        f"je souhaite des informations sur le service « {service.titre} ». "
        "Pouvez-vous me donner un devis ?"
    )


def lien_whatsapp_service(service, config=None):
    config = _resoudre_config(config)
    return lien_whatsapp(message_service(service, config), config)


def message_contact(contact, config=None):
    """Message WhatsApp à partir d'un MessageContact."""
    config = _resoudre_config(config)
    return '\n'.join([
        f"Bonjour {_cfg(config, 'nom', 'Doudou Électronique')},",
        'Je vous contacte depuis le site.',
        '',
        f'Nom : {contact.nom}',
        f'Contact : {contact.coordonnee}',
        f'Sujet : {contact.sujet}',
        f'Message : {contact.message}',
    ])


def lien_whatsapp_contact(contact, config=None):
    config = _resoudre_config(config)
    return lien_whatsapp(message_contact(contact, config), config)


def message_depannage(demande, config=None):
    """Message WhatsApp à partir d'une DemandeDepannage."""
    config = _resoudre_config(config)
    return '\n'.join([
        f"Bonjour {_cfg(config, 'nom', 'Doudou Électronique')},",
        "Je souhaite demander un dépannage informatique.",
        '',
        f'Nom : {demande.nom}',
        f'Téléphone : {demande.telephone}',
        f'Appareil : {demande.appareil}',
        f'Description : {demande.description}',
        '',
        "Merci de me recontacter pour convenir de l'intervention.",
    ])


def lien_whatsapp_demande(demande, config=None):
    config = _resoudre_config(config)
    return lien_whatsapp(message_depannage(demande, config), config)
