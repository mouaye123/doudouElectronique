"""Formulaires du projet Doudou Électronique."""

import re

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from .models import DemandeDepannage, Marque, MessageContact, ParametresBoutique, Produit, Service

TELEPHONE_RE = re.compile(r'^\+?[\d\s.\-()]{8,24}$')


def _valider_telephone(valeur):
    """Valide un numéro de téléphone (8 à 15 chiffres, séparateurs tolérés)."""
    valeur = (valeur or '').strip()
    chiffres = re.sub(r'\D', '', valeur)
    if not TELEPHONE_RE.match(valeur) or not (8 <= len(chiffres) <= 15):
        raise ValidationError(
            'Saisissez un numéro de téléphone valide (ex. : 07 48 42 66 07).'
        )
    return valeur


def _liste_en_texte(valeur):
    """Transforme une liste JSON en texte (une entrée par ligne) pour l'administration."""
    if isinstance(valeur, (list, tuple)):
        return '\n'.join(str(element) for element in valeur)
    return valeur or ''


def _texte_en_liste(valeur):
    """Transforme un texte (une entrée par ligne) en liste nettoyée."""
    if isinstance(valeur, (list, tuple)):
        return [str(element).strip() for element in valeur if str(element).strip()]
    return [ligne.strip() for ligne in (valeur or '').splitlines() if ligne.strip()]


class ProduitForm(forms.ModelForm):
    """Formulaire Produit avec validation du prix barré et saisie simplifiée des listes."""

    caracteristiques = forms.CharField(
        label='Caractéristiques',
        required=False,
        widget=forms.Textarea(attrs={'rows': 6}),
        help_text='Une caractéristique par ligne.',
    )
    modeles_compatibles = forms.CharField(
        label='Modèles compatibles',
        required=False,
        widget=forms.Textarea(attrs={'rows': 4}),
        help_text='Un modèle d’ordinateur par ligne (batteries et chargeurs).',
    )
    images_annexes = forms.CharField(
        label='Images supplémentaires',
        required=False,
        widget=forms.Textarea(attrs={'rows': 3}),
        help_text=(
            'Un chemin par ligne : img/products/photo.svg (fichier statique), '
            'produits/photo.jpg (fichier envoyé) ou une URL complète.'
        ),
    )

    class Meta:
        model = Produit
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'marque' in self.fields:
            self.fields['marque'].queryset = Marque.objects.order_by('nom')
        if self.instance and self.instance.pk:
            for nom in ('caracteristiques', 'modeles_compatibles', 'images_annexes'):
                self.initial[nom] = _liste_en_texte(getattr(self.instance, nom))
        else:
            for nom in ('caracteristiques', 'modeles_compatibles', 'images_annexes'):
                self.initial.setdefault(nom, '')

    def clean_caracteristiques(self):
        return _texte_en_liste(self.cleaned_data.get('caracteristiques'))

    def clean_modeles_compatibles(self):
        return _texte_en_liste(self.cleaned_data.get('modeles_compatibles'))

    def clean_images_annexes(self):
        return _texte_en_liste(self.cleaned_data.get('images_annexes'))

    def clean(self):
        cleaned_data = super().clean()
        prix = cleaned_data.get('prix')
        prix_barre = cleaned_data.get('prix_barre')
        if prix is not None and prix_barre is not None and prix_barre <= prix:
            self.add_error(
                'prix_barre',
                'Le prix barré doit être supérieur au prix affiché.',
            )
        return cleaned_data


class ServiceForm(forms.ModelForm):
    """Formulaire Service."""

    class Meta:
        model = Service
        fields = '__all__'


class ParametresBoutiqueForm(forms.ModelForm):
    """Formulaire des paramètres de la boutique."""

    class Meta:
        model = ParametresBoutique
        fields = '__all__'


class DemandeDepannageForm(forms.ModelForm):
    """Formulaire de demande de dépannage (front)."""

    nom = forms.CharField(
        max_length=80,
        widget=forms.TextInput(attrs={
            'autocomplete': 'name', 'placeholder': 'Ex. : Awa Koné', 'maxlength': 80,
        }),
    )
    telephone = forms.CharField(
        max_length=24,
        widget=forms.TextInput(attrs={
            'type': 'tel', 'inputmode': 'tel', 'autocomplete': 'tel',
            'placeholder': 'Ex. : 07 00 00 00 00', 'maxlength': 24,
        }),
    )
    appareil = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={
            'placeholder': 'Ex. : HP 250 G7 sous Windows 11', 'maxlength': 120,
        }),
    )
    description = forms.CharField(
        max_length=1000,
        widget=forms.Textarea(attrs={
            'rows': 5, 'maxlength': 1000,
            'placeholder': 'Décrivez le problème : message affiché, panne, lenteurs, bruit anormal, chute…',
        }),
    )
    email = forms.EmailField(
        required=False,
        max_length=100,
        widget=forms.EmailInput(attrs={
            'autocomplete': 'email', 'placeholder': 'Ex. : awa@exemple.com',
        }),
        help_text='Facultatif : pour recevoir le devis par e-mail.',
    )

    class Meta:
        model = DemandeDepannage
        fields = ['nom', 'telephone', 'appareil', 'description', 'email']

    def clean_nom(self):
        nom = (self.cleaned_data.get('nom') or '').strip()
        if len(nom) < 2:
            raise ValidationError('Indiquez votre nom complet (2 caractères minimum).')
        return nom

    def clean_telephone(self):
        return _valider_telephone(self.cleaned_data.get('telephone'))

    def clean_appareil(self):
        appareil = (self.cleaned_data.get('appareil') or '').strip()
        if len(appareil) < 2:
            raise ValidationError("Précisez l'appareil concerné (2 caractères minimum).")
        return appareil

    def clean_description(self):
        description = (self.cleaned_data.get('description') or '').strip()
        if len(description) < 10:
            raise ValidationError('Décrivez le problème en 10 caractères minimum.')
        return description


class MessageContactForm(forms.ModelForm):
    """Formulaire de message de contact (front)."""

    nom = forms.CharField(
        max_length=80,
        widget=forms.TextInput(attrs={
            'autocomplete': 'name', 'placeholder': 'Ex. : Awa Koné', 'maxlength': 80,
        }),
    )
    coordonnee = forms.CharField(
        label='Téléphone ou e-mail',
        max_length=120,
        widget=forms.TextInput(attrs={
            'autocomplete': 'on', 'placeholder': 'Ex. : 07 00 00 00 00 ou nom@exemple.com',
            'maxlength': 120,
        }),
    )
    sujet = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={
            'placeholder': 'Ex. : Compatibilité batterie HP 250 G7', 'maxlength': 120,
        }),
    )
    message = forms.CharField(
        max_length=1500,
        widget=forms.Textarea(attrs={
            'rows': 6, 'maxlength': 1500,
            'placeholder': 'Écrivez votre question ou décrivez votre besoin…',
        }),
    )

    class Meta:
        model = MessageContact
        fields = ['nom', 'coordonnee', 'sujet', 'message']

    def clean_nom(self):
        nom = (self.cleaned_data.get('nom') or '').strip()
        if len(nom) < 2:
            raise ValidationError('Indiquez votre nom complet (2 caractères minimum).')
        return nom

    def clean_coordonnee(self):
        coordonnee = (self.cleaned_data.get('coordonnee') or '').strip()
        if '@' in coordonnee:
            try:
                validate_email(coordonnee)
            except ValidationError as exc:
                raise ValidationError(
                    'Saisissez une adresse email valide ou un numéro de téléphone.'
                ) from exc
        else:
            _valider_telephone(coordonnee)
        return coordonnee

    def clean_sujet(self):
        sujet = (self.cleaned_data.get('sujet') or '').strip()
        if len(sujet) < 3:
            raise ValidationError('Indiquez un sujet (3 caractères minimum).')
        return sujet

    def clean_message(self):
        message = (self.cleaned_data.get('message') or '').strip()
        if len(message) < 10:
            raise ValidationError('Écrivez votre message en 10 caractères minimum.')
        return message
