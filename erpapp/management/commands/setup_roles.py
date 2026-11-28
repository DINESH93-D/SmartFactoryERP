
import secrets

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission


class Command(BaseCommand):
    help = "Create ERP roles and staff accounts"

    def handle(self, *args, **kwargs):
        User = get_user_model()

        roles = {
            "Sales Staff": [
                "view_customer",
                "add_customer",
                "change_customer",
                "view_salesorder",
                "add_salesorder",
                "view_invoice",
            ],
            "Production Staff": [
                "view_rawmaterial",
                "view_finishedproduct",
                "view_billofmaterial",
                "view_bomitem",
                "view_productionrun",
                "add_productionrun",
                "view_productionconsumption",
            ],
            "Accountant": [
                "view_invoice",
                "view_payment",
                "add_payment",
                "view_customer",
            ],
        }

        for role_name, codes in roles.items():
            group, _ = Group.objects.get_or_create(
                name=role_name
            )

            permissions = Permission.objects.filter(
                content_type__app_label="erpapp",
                codename__in=codes,
            )

            group.permissions.set(permissions)

            found = set(
                permissions.values_list("codename", flat=True)
            )
            missing = set(codes) - found

            self.stdout.write(
                self.style.SUCCESS(
                    f"{role_name}: configured"
                )
            )

            if missing:
                self.stdout.write(
                    self.style.WARNING(
                        f"Missing permissions: {missing}"
                    )
                )

        accounts = {
            "sales1": "Sales Staff",
            "production1": "Production Staff",
            "accountant1": "Accountant",
        }

        for username, role_name in accounts.items():
            user, created = User.objects.get_or_create(
                username=username
            )

            if created:
                password = secrets.token_urlsafe(12)
                user.set_password(password)
                self.stdout.write(
                    self.style.WARNING(
                        f"NEW LOGIN: {username} | "
                        f"Temporary password: {password}"
                    )
                )

            user.is_active = True
            user.is_staff = True
            user.save()

            group = Group.objects.get(name=role_name)
            user.groups.set([group])

            self.stdout.write(
                self.style.SUCCESS(
                    f"{username} assigned to {role_name}"
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                "ERP role and account setup completed!"
            )
        )
