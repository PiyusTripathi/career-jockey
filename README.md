# Career Jockey

The public site lets students explore programmes by subject, study mode and city, compare up to three colleges and request a call. The orange wordmark and square favicon are the supplied brand artwork. The campus image is illustrative. The directory links to universities' own pages and makes no affiliation, placement, ranking or fee claims.

## Review on Windows

Double-click **Start-Website.bat** in this folder. It uses the project’s .venv, applies migrations to local db.sqlite3 and starts Django on a free loopback port. The homepage opens when the server has bound its port. Keep that window open during review. Press Ctrl+C there to stop it. Use sample details only.

- Run `.\Start-Website.bat --no-browser` to print the local address without opening a browser. Add `/admin/` to that address for staff access. Development mail stays in memory.
- The older standalone review server remains available with `.\.venv\Scripts\python.exe local.py --open`. It uses its own review.sqlite3 database and has no staff admin. Its data stays separate.
- Opening index.html directly also works for browsing and comparing colleges. The form requires a running server.

## Django development

This computer already has Django 5.2.20 installed in .venv. To restore dependencies offline on Windows x64 with CPython 3.12, use the verified wheels cached in `.deps\win312` on this computer. The wheel cache is excluded from Git.

```powershell
.\.venv\Scripts\python.exe -m pip install --no-index --find-links .deps\win312 --require-hashes -r requirements-win312.lock
.\.venv\Scripts\python.exe -m pip check
```

For a new checkout with Python 3.12 and access to PyPI, run the following in PowerShell. Create a staff account only if needed.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000/ for the student site and /admin/ for authorized staff. Django uses db.sqlite3 for development. It links requests to a contact by normalized Indian mobile number and retains the details of each enquiry separately. Development email stays in memory. For persistent local sessions, use an untracked .env with a random SECRET_KEY. There is no preset staff password.

## Content and tests

- Edit templates/index.html and its included navigation, finder, directory, footer and dialog files. Regenerate the offline homepage with `python build_home.py`.
- Edit static/catalogue.js to update colleges and programmes. Keep the JSON array syntax, unique identifiers and official source links. Restart the server after edits. The same catalogue drives the search, enquiry options and server validation.
- CSS and script files live in static/. Source Serif 4 and DM Sans load from Google Fonts, with system fallbacks. The brand files and responsive WebP images load locally. Lucide attribution is in static/lucide-license.txt.
- Run `python -m unittest tests.test_local -v` and `node --test tests/directory.test.cjs` for the independent HTTP, form, search and file checks. These use a temporary database.
- Optional layout regression test requires Playwright and Chromium. Install them with `npm install --no-save --package-lock=false playwright` and `npx playwright install chromium`. Run `node tests/layout.cjs` for 12 viewport sizes with fallback fonts. CHROME_PATH can point to a local Chromium executable. Screenshots go to .build. Inspect again with web fonts and real devices before sign-off.

## Production checklist

The local launcher is strictly for review. Only expose the Django WSGI application to a production reverse proxy.

1. Confirm the directory, contact details, privacy copy, consent, retention process and imagery with the client. The institution list is editorial and limited. It is not a feed of live admissions.
2. Provide the production variables listed in .env.example privately. Set DJANGO_ENV to production, use exact hostnames and configure PostgreSQL, SMTP over STARTTLS and Cloudflare Turnstile for the approved hosts. Use a unique secret key. Keep secrets, uploads and database files out of the public document root.
3. Terminate HTTPS at the proxy. Set TRUST_HTTPS_PROXY to 1 only if the proxy overwrites X-Forwarded-Proto and Gunicorn is unreachable from untrusted networks. Configure client address handling and shared request limits before opening the public endpoint.
4. Run migrations, collectstatic, manage.py check --deploy and the full test suite in the appropriate environments. Serve STATIC_ROOT at /static/ and send application traffic to careerjockey.wsgi:application via Gunicorn. Restrict access to the staff area. Back up PostgreSQL and verify restores.
5. Run an authorized staging enquiry through Turnstile, PostgreSQL and the admissions inbox. Verify failure handling and notification monitoring. An email delivery failure is logged after the enquiry is committed. Check the admin regularly because there is no automatic mail retry queue.

No public hosting or DNS changes are part of the local review.

## Campus photo previews

Replace the preview thumbnails with approved campus photography before publication. Use the matching school ID in static/colleges or change the image path in static/catalogue.js. A landscape image at least 800px wide is recommended.

- graphic-era  https://dl.geu.ac.in/uploads/image/qXNfrGmJ-unleash-your-potential-at-graphic-era-university.jpg
- upes  https://upeswebsitecdn-prod-hphqfhc0b8h2ffhf.a02.azurefd.net/drupal-data/2024-08/UPES-4.jpeg
- dit  https://www.dituniversity.edu.in/uploads/blog/Screen-Shot-2018-12-07-at-5.05.40-PM-1.png
- uu  https://www.uudoon.in/assets/images/banner-slide-3.jpg
- srhu  https://images1.livehindustan.com/uploadimage/library/2022/03/28/16_9/16_9_6/swami_rama_himalayan_university_jollygrant__1648468236.jpg
- christ  https://images.shiksha.com/mediadata/images/1746504440phpnMwCvR.jpeg
- muj  https://conference.manipal.edu/ARIIA2024/images/slider/4.%20MU%20Jaipur.jpg
- nmims  https://nmims.edu/images/nmimsbuilding2.jpg
