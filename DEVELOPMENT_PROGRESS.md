# Development progress

## 29 December 2026

Rebuilt the student site in the existing workspace using the supplied logo, favicon and enquiry flow. Added shared HTML sections, responsive CSS, vanilla JavaScript and an illustrated campus photograph in two WebP sizes. The initial directory covers 8 institutions and 14 programme listings with official information links. The directory is maintained in static/catalogue.js.

Installed Django 5.2.20 and its dependencies in the project’s Python 3.12 environment using eight official PyPI wheels verified against their SHA-256 checksums. The Windows launcher now starts Django with the migrated local database. The older standalone server remains optional and uses a separate database.

Eleven Python tests and three Node tests passed. The Django system checks, migration consistency check and pip dependency check passed. HTTP requests to the Django homepage, stylesheet, logo, favicon, staff login and enquiry endpoint all returned 200. Test submissions used an isolated database and in-memory mail.

Pending checks include visual review at desktop and mobile sizes, client content approval and staging with the real production services. The local build is unpublished.

## 30 December 2026

The local Django database now contains the CRM, staff assignments, notes, follow-ups, appointments and the editable college catalogue. The migration preserved the existing lead and enquiry and seeded 8 colleges with 14 programmes. The local SQLite backup was checked before migration and the original records were compared afterwards. The student homepage fetches the catalogue in two queries without loading PDF or image bodies. HTML compression, lazy photos and visibility-aware video playback reduce initial work.

Before launch, confirm founder details, developer portfolio, fees, eligibility, brochures and approved photos. Check desktop and phone layouts in a real browser. Production still requires private PostgreSQL, SMTP, Turnstile and host settings, an end-to-end staging check and approval to publish.

The student leads workspace, overview, lead profile, team creation and Excel import use the new CRM layout. The Excel export follows the current search and filters across pages. Administrators can also export selected rows. Counsellors cannot download spreadsheets. Desktop and mobile CRM checks used Chromium and an isolated temporary database with synthetic students. Live integrations and public deployment remain separate.

The student homepage now has a responsive search hero with a branded student video, catalogue-driven stream totals, removable filters and course selection on cards. Tested in Chromium with synthetic data on 21 viewport widths between 320 and 1920 pixels. Checks included keyboard suggestions, saved colleges, three-way comparison on mobile, a callback and a successful enquiry before a simulated university redirect. The local browser tests blocked external resources and did not contact a college or a live admissions inbox.
