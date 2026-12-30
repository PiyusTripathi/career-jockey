"""Start the project's Django development server on a free loopback port."""
import argparse
import os
import webbrowser

import django
from django.contrib.staticfiles.management.commands.runserver import Command as RunServer
from django.core.management import call_command


class LocalServer(RunServer):
    def on_bind(self, server_port):
        super().on_bind(server_port)
        base = f"http://127.0.0.1:{server_port}/"
        self.stdout.write(f"Student site: {base}")
        self.stdout.write(f"Staff login:  {base}admin/")
        if self.open_browser:
            webbrowser.open(base + ("admin/" if self.admin_view else ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--admin", action="store_true", help="Set up and open local staff access")
    args = parser.parse_args()
    # This launcher must never apply migrations to a production database.
    os.environ["DJANGO_ENV"] = "development"
    os.environ["DJANGO_SETTINGS_MODULE"] = "careerjockey.settings"
    django.setup()
    from django.conf import settings
    if settings.ENVIRONMENT != "development":
        raise SystemExit("This launcher is for local development only.")
    call_command("migrate", interactive=False, verbosity=0)
    if args.admin:
        from django.contrib.auth import get_user_model
        staff = get_user_model().objects.filter(is_active=True, is_staff=True, is_superuser=True)
        if not staff.exists():
            print("First run: create your local Career Jockey administrator.")
            print("Choose a username and password. Password typing stays invisible.")
            call_command("createsuperuser", interactive=True)
            if not staff.exists():
                raise SystemExit("Setup incomplete. Run Start-Admin.bat again.")
    command = LocalServer()
    command.admin_view = args.admin
    command.open_browser = not args.no_browser
    call_command(command, "127.0.0.1:0", use_reloader=False)


if __name__ == "__main__":
    main()
