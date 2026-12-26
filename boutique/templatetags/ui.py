"""Balises et filtres de template du projet Doudou Électronique."""

from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from ..utils import (
    formater_prix as _formater_prix,
    lien_whatsapp_produit as _lien_whatsapp_produit,
    lien_whatsapp_service as _lien_whatsapp_service,
)

register = template.Library()

# Contenu SVG des icônes (mêmes tracés que le front-end d'origine).
ICONES = {
    'menu': '<path d="M4 7h16M4 12h16M4 17h16"/>',
    'fermer': '<path d="M6 6l12 12M18 6L6 18"/>',
    'telephone': '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>',
    'whatsapp': '<path fill="currentColor" stroke="none" d="M17.5 14.4c-.3-.2-1.7-.9-2-1-.3-.1-.5-.2-.7.2-.2.3-.8 1-.9 1.2-.2.2-.3.2-.6.1-.3-.2-1.2-.5-2.3-1.4-.9-.8-1.4-1.7-1.6-2-.2-.3 0-.5.1-.6l.5-.6c.1-.2.2-.3.3-.5.1-.2 0-.4 0-.5 0-.2-.7-1.6-.9-2.2-.2-.6-.5-.5-.7-.5h-.6c-.2 0-.5.1-.8.4-.3.3-1 1-1 2.5s1 2.9 1.2 3.1c.1.2 2 3.1 4.9 4.3.7.3 1.2.5 1.6.6.7.2 1.3.2 1.8.1.6-.1 1.7-.7 1.9-1.4.2-.7.2-1.2.2-1.4-.1-.1-.3-.2-.6-.3zM12 2a10 10 0 0 0-8.6 15L2 22l5.2-1.4A10 10 0 1 0 12 2zm0 18.2c-1.6 0-3.2-.4-4.6-1.3l-.3-.2-3.1.8.8-3-.2-.3a8.2 8.2 0 1 1 7.4 4z"/>',
    'recherche': '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.35-4.35"/>',
    'filtre': '<path d="M3 5h18l-7 8v6l-4 2v-8L3 5z"/>',
    'reinitialiser': '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
    'chevron-droit': '<path d="M9 6l6 6-6 6"/>',
    'chevron-gauche': '<path d="M15 6l-6 6 6 6"/>',
    'check': '<path d="M20 6L9 17l-5-5"/>',
    'check-cercle': '<circle cx="12" cy="12" r="10"/><path d="M8 12l3 3 5-6"/>',
    'bouclier': '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/>',
    'wrench': '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4 2.5-2.5z"/>',
    'monitor': '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
    'battery': '<rect x="2" y="7" width="17" height="10" rx="2"/><path d="M22 11v2"/><path d="M8 10l3 2.5-3 2.5M13 10l3 2.5-3 2.5"/>',
    'database': '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
    'building': '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M9 8h1M14 8h1M9 12h1M14 12h1M9 16h1M14 16h1"/>',
    'mail': '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M22 6l-10 7L2 6"/>',
    'globe': '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20z"/>',
    'pin': '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0z"/><circle cx="12" cy="10" r="3"/>',
    'plus': '<path d="M12 5v14M5 12h14"/>',
    'moins': '<path d="M5 12h14"/>',
    'ordinateur': '<rect x="4" y="4" width="16" height="11" rx="2"/><path d="M2 19h20l-2-4H4l-2 4z"/>',
    'chargeur': '<path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z"/>',
    'info': '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
    'alerte': '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    'envoyer': '<path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"/>',
    'sac-catalogue': '<path d="M6 7h12l1 13H5L6 7z"/><path d="M9 7a3 3 0 0 1 6 0"/>',
    'modele': '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M7 20h10M12 16v4"/>',
}


def _svg(nom, classe=''):
    contenu = ICONES.get(nom, ICONES['info'])
    classes = 'icone' + (f' {classe}' if classe else '')
    return (
        f'<svg class="{classes}" width="24" height="24" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true" focusable="false">{contenu}</svg>'
    )


@register.simple_tag
def icone_svg(nom, classe=''):
    """Affiche uniquement le SVG de l'icône (sans conteneur [data-icone])."""
    return format_html('{}', mark_safe(_svg(nom, classe)))


@register.simple_tag
def icone(nom, classe=''):
    """Affiche une icône dans son conteneur [data-icone] stylé par le CSS.

    La classe éventuelle est posée sur le conteneur (ex. bandeau-atouts__icone,
    etat-vide__icone, carte-service__icone...).
    """
    attribut_classe = f' class="{classe}"' if classe else ''
    return format_html(
        '<span data-icone="{}"{}>{}</span>',
        nom, mark_safe(attribut_classe), mark_safe(_svg(nom)),
    )


@register.simple_tag(takes_context=True)
def prix(context, valeur):
    """Formate un prix avec la configuration de la boutique du contexte."""
    return _formater_prix(valeur, context.get('config_boutique'))


@register.filter(name='formatter_prix')
def formatter_prix(value):
    """Filtre de template : 385000 -> « 385 000 FCFA »."""
    return _formater_prix(value)


@register.simple_tag(takes_context=True)
def lien_whatsapp_produit(context, produit, quantite=1):
    """Lien WhatsApp de commande d'un produit (config issue du contexte)."""
    return _lien_whatsapp_produit(produit, quantite, context.get('config_boutique'))


@register.simple_tag(takes_context=True)
def lien_whatsapp_service(context, service):
    """Lien WhatsApp de demande de devis pour un service."""
    return _lien_whatsapp_service(service, context.get('config_boutique'))
