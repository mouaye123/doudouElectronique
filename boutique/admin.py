"""Configuration de l'administration Django du projet Doudou Électronique."""

from django.contrib import admin
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html

from .forms import ParametresBoutiqueForm, ProduitForm, ServiceForm
from .models import (
    Categorie, DemandeDepannage, Marque, MessageContact,
    ParametresBoutique, PhotoProduit, Produit, Service,
)

admin.site.site_header = 'Administration Doudou Électronique'
admin.site.site_title = 'Doudou Électronique'
admin.site.index_title = 'Gestion de la boutique'


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ['libelle', 'slug', 'ordre_affichage', 'publie']
    list_editable = ['ordre_affichage', 'publie']
    list_filter = ['publie']
    search_fields = ['libelle', 'description']
    prepopulated_fields = {'slug': ('libelle',)}
    ordering = ['ordre_affichage', 'libelle']


@admin.register(Marque)
class MarqueAdmin(admin.ModelAdmin):
    list_display = ['nom', 'slug']
    list_display_links = ['nom']
    search_fields = ['nom']
    prepopulated_fields = {'slug': ('nom',)}
    ordering = ['nom']


class PhotoProduitInline(admin.TabularInline):
    """Galerie photos du produit : au moins 4 emplacements d'ajout."""

    model = PhotoProduit
    verbose_name = 'Photo du produit'
    verbose_name_plural = 'Galerie photos — ajoutez au moins 4 photos pour montrer le produit sous plusieurs angles'
    fields = ('apercu', 'image')
    readonly_fields = ('apercu',)
    extra = 4

    @admin.display(description='Aperçu')
    def apercu(self, obj):
        if obj and obj.pk and obj.image:
            return format_html(
                '<img src="{}" alt="" style="width:84px;height:84px;object-fit:cover;border-radius:8px;">',
                obj.image.url,
            )
        return '—'

    def get_extra(self, request, obj=None, **kwargs):
        """Affiche toujours assez d'emplacements pour atteindre 4 photos, puis permet d'en ajouter d'autres."""
        existantes = obj.photos.count() if obj and obj.pk else 0
        return max(1, 4 - existantes)


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    form = ProduitForm
    inlines = [PhotoProduitInline]
    list_display = ['nom', 'marque', 'categorie', 'etat', 'stock', 'prix', 'vedette', 'publie']
    list_filter = ['categorie', 'marque', 'etat', 'vedette', 'publie']
    list_select_related = ['categorie', 'marque']
    search_fields = ['nom', 'description', 'marque__nom']
    prepopulated_fields = {'slug': ('nom',)}
    date_hierarchy = 'date_creation'
    list_per_page = 25

    fieldsets = (
        (None, {
            'fields': ('categorie', 'marque', 'nom', 'slug'),
        }),
        ('Description', {
            'fields': ('description',),
        }),
        ('Prix et stock', {
            'fields': ('prix', 'prix_barre', 'stock'),
        }),
        ('État et garantie', {
            'fields': ('etat', 'garantie_mois'),
        }),
        ('Visibilité', {
            'fields': ('vedette', 'publie', 'ordre_affichage'),
        }),
        ('Caractéristiques et compatibilité', {
            'fields': ('caracteristiques', 'modeles_compatibles'),
        }),
        ('Images de secours (facultatif)', {
            'fields': ('image_principale', 'image_secours', 'images_annexes'),
            'classes': ('collapse',),
            'description': (
                'Les photos ajoutées dans la « Galerie photos » ci-dessous sont prioritaires. '
                'Ces champs servent d’anciennes images ou d’image de secours.'
            ),
        }),
        ('Dates', {
            'fields': ('date_creation', 'date_modification'),
            'classes': ('collapse',),
        }),
    )
    readonly_fields = ['date_creation', 'date_modification']


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    form = ServiceForm
    list_display = ['titre', 'icone', 'prix_indicatif', 'publie', 'ordre_affichage']
    list_editable = ['publie', 'ordre_affichage']
    list_filter = ['publie', 'icone']
    search_fields = ['titre', 'description']
    prepopulated_fields = {'slug': ('titre',)}
    date_hierarchy = 'date_creation'

    fieldsets = (
        (None, {
            'fields': ('titre', 'slug', 'icone'),
        }),
        ('Description et prix', {
            'fields': ('description', 'prix_indicatif'),
        }),
        ('Visibilité', {
            'fields': ('publie', 'ordre_affichage'),
        }),
        ('Dates', {
            'fields': ('date_creation',),
            'classes': ('collapse',),
        }),
    )
    readonly_fields = ['date_creation']


@admin.register(ParametresBoutique)
class ParametresBoutiqueAdmin(admin.ModelAdmin):
    """Administration du singleton des paramètres de la boutique."""

    form = ParametresBoutiqueForm
    fieldsets = (
        ('Identité', {
            'fields': ('nom', 'nom_court', 'signature', 'pied_site_texte'),
        }),
        ('Coordonnées', {
            'fields': (
                'telephone', 'telephone_lien', 'whatsapp', 'email',
                'email_provisoire', 'domaine', 'site_url',
                'pays', 'adresse', 'horaires',
            ),
        }),
        ('Messages WhatsApp', {
            'fields': ('message_whatsapp_general', 'message_whatsapp_depannage'),
        }),
        ('Affichage et devise', {
            'fields': (
                'devise', 'separateur_milliers',
                'produits_par_page', 'reseaux_sociaux',
            ),
        }),
        ('Dates', {
            'fields': ('date_creation', 'date_modification'),
            'classes': ('collapse',),
        }),
    )
    readonly_fields = ['date_creation', 'date_modification']

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        """Pas de liste : on ouvre directement l'unique fiche de paramètres."""
        obj = ParametresBoutique.get_instance()
        return redirect(
            reverse('admin:boutique_parametresboutique_change', args=[obj.pk])
        )

    def save_model(self, request, obj, form, change):
        obj.pk = 1
        super().save_model(request, obj, form, change)


@admin.register(DemandeDepannage)
class DemandeDepannageAdmin(admin.ModelAdmin):
    list_display = ['nom', 'appareil_court', 'telephone', 'date_creation', 'lu', 'repondu']
    list_display_links = ['nom']
    list_filter = ['lu', 'repondu']
    search_fields = ['nom', 'appareil', 'description', 'telephone']
    date_hierarchy = 'date_creation'
    readonly_fields = ['date_creation']
    actions = ['marquer_lus', 'marquer_repondus']

    @admin.display(description='Appareil')
    def appareil_court(self, obj):
        return obj.appareil[:50] + ('…' if len(obj.appareil) > 50 else '')

    @admin.action(description='Marquer comme lu')
    def marquer_lus(self, request, queryset):
        queryset.update(lu=True)

    @admin.action(description='Marquer comme répondu')
    def marquer_repondus(self, request, queryset):
        queryset.update(lu=True, repondu=True)


@admin.register(MessageContact)
class MessageContactAdmin(admin.ModelAdmin):
    list_display = ['nom', 'sujet_court', 'coordonnee', 'date_creation', 'lu']
    list_display_links = ['nom']
    list_filter = ['lu']
    search_fields = ['nom', 'sujet', 'message', 'coordonnee']
    date_hierarchy = 'date_creation'
    readonly_fields = ['date_creation']
    actions = ['marquer_lus']

    @admin.display(description='Sujet')
    def sujet_court(self, obj):
        return obj.sujet[:40] + ('…' if len(obj.sujet) > 40 else '')

    @admin.action(description='Marquer comme lu')
    def marquer_lus(self, request, queryset):
        queryset.update(lu=True)
