"""Crée le compte Gérant unique de la boutique (accès à l'administration secrète)."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

GROUPE_GERANT = 'Gérant'


class Command(BaseCommand):
    help = "Crée le compte Gérant unique (groupe Gérant, accès à l'administration de la boutique)."

    def add_arguments(self, parser):
        parser.add_argument('--username', default='gerant', help='Nom d’utilisateur (par défaut : gerant).')
        parser.add_argument('--password', default='Gérant2024!', help='Mot de passe du compte.')
        parser.add_argument('--email', default='', help='Adresse e-mail (facultative).')

    @transaction.atomic
    def handle(self, *args, **options):
        Utilisateur = get_user_model()
        username = (options['username'] or '').strip()
        password = options['password'] or ''
        email = (options['email'] or '').strip()

        if not username:
            raise CommandError("Le nom d'utilisateur ne peut pas être vide.")
        if len(password) < 8:
            raise CommandError('Le mot de passe doit contenir au moins 8 caractères.')

        if Utilisateur.objects.filter(username=username).exists():
            raise CommandError(
                f"Le compte « {username} » existe déjà : un seul gérant est autorisé."
            )

        groupe, _cree = Group.objects.get_or_create(name=GROUPE_GERANT)
        if Utilisateur.objects.filter(groups=groupe).exists():
            raise CommandError(
                "Un compte Gérant existe déjà : un seul gérant est autorisé. "
                "Supprimez-le d'abord si vous souhaitez le recréer."
            )

        permissions = Permission.objects.filter(content_type__app_label='boutique')
        groupe.permissions.set(permissions)

        gerant = Utilisateur.objects.create_user(
            username=username,
            password=password,
            email=email,
            is_staff=True,
            is_superuser=False,
            is_active=True,
        )
        gerant.groups.add(groupe)

        self.stdout.write(self.style.SUCCESS(
            f"Compte Gérant « {username} » créé avec {permissions.count()} permissions boutique."
        ))
