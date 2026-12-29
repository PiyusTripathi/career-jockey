# Development progress

## 29 December 2026

Rebuilt the student site in the existing workspace using the supplied logo, favicon and enquiry flow. Added shared HTML sections, responsive CSS, vanilla JavaScript and an illustrated campus photograph in two WebP sizes. The initial directory covers 8 institutions and 14 programme listings with official information links. The directory is maintained in static/catalogue.js.

Installed Django 5.2.20 and its dependencies in the project’s Python 3.12 environment using eight official PyPI wheels verified against their SHA-256 checksums. The Windows launcher now starts Django with the migrated local database. The older standalone server remains optional and uses a separate database.

Eleven Python tests and three Node tests passed. The Django system checks, migration consistency check and pip dependency check passed. HTTP requests to the Django homepage, stylesheet, logo, favicon, staff login and enquiry endpoint all returned 200. Test submissions used an isolated database and in-memory mail.

Pending checks include visual review at desktop and mobile sizes, client content approval and staging with the real production services. The local build is unpublished.
