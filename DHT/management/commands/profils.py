from secrets import token_urlsafe
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from DHT.models import Operateur


class Command(BaseCommand):
    help = "Crée les trois profils de test locaux sans modifier les comptes existants."

    def handle(self, *args, **options):
        for n, role in enumerate(Operateur.Role.values, 1):
            nom = role.lower()
            if User.objects.filter(username=nom).exists() or Operateur.objects.filter(role=role).exists():
                self.stdout.write(f"{nom} ou rôle déjà présent, vérifier dans /admin/.")
                continue
            code = token_urlsafe(12)
            user = User.objects.create_user(nom, f"{nom}@example.invalid", code,
                                           first_name=nom.capitalize(), last_name="Démo")
            Operateur.objects.create(user=user, role=role, telephone=f"000000000{n}")
            self.stdout.write(f"{nom} : {code}")
