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
        if self.open_browser:
            webbrowser.open(f"http://127.0.0.1:{server_port}/")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    # This launcher must never apply migrations to a production database.
    os.environ["DJANGO_ENV"] = "development"
    os.environ["DJANGO_SETTINGS_MODULE"] = "careerjockey.settings"
    django.setup()
    call_command("migrate", interactive=False, verbosity=0)
    command = LocalServer()
    command.open_browser = not args.no_browser
    call_command(command, "127.0.0.1:0", use_reloader=False)


if __name__ == "__main__":
    main()
