# HTTF Local Prototype v2

Το πακέτο αυτό είναι ένα τοπικό demo για να δοκιμαστεί στην πράξη η ροή:

Σύλλογος -> Ομοσπονδία -> Διαιτητής

με βασικό αναγνωριστικό το **HTTF ID**.

## Τι περιλαμβάνει η v2

- φόρμα καταχώρησης από σύλλογο
- αποθήκευση σε τοπική SQLite βάση
- ανέβασμα αρχείων τοπικά
- seeded demo εγγραφές
- σύνδεση χρήστη με demo ρόλους
- server-side access control ανά ρόλο και σύλλογο
- βασικό audit log ενεργειών
- dashboard συλλόγων
- σελίδα ελέγχου ομοσπονδίας
- σελίδα ελέγχου διαιτητή
- δημόσια σελίδα αθλητή για QR-based lookup
- export σε CSV

## Δεν είναι production

Το prototype αυτό **δεν** περιλαμβάνει:

- κρυπτογράφηση αρχείων
- GDPR production controls
- audit trail production-grade
- email notifications
- πραγματικά QR images
- user management UI

## Εγκατάσταση

1. Ανοίξτε terminal μέσα στον φάκελο.
2. Δημιουργήστε virtual environment (προαιρετικό αλλά προτείνεται).
3. Τρέξτε:

```bash
pip install -r requirements.txt
python app.py
```

4. Ανοίξτε στον browser:

```text
http://127.0.0.1:5000
```

## Environment variables

Η εφαρμογή δουλεύει τοπικά χωρίς `.env`, αλλά σε hosted περιβάλλον πρέπει να οριστούν:

| Variable | Παράδειγμα | Περιγραφή |
| --- | --- | --- |
| `SECRET_KEY` | `long-random-secret` | Flask session signing key |
| `DB_PATH` | `/data/httf.db` | Διαδρομή SQLite DB σε persistent volume |
| `UPLOAD_DIR` | `/data/uploads` | Διαδρομή uploaded αρχείων σε persistent volume |
| `SEED_DEMO_DATA` | `true` | Δημιουργεί demo εγγραφές/users όταν η DB είναι άδεια |
| `FLASK_DEBUG` | `false` | Τοπικά μπορεί να είναι `true`, hosted πρέπει `false` |

Για παραγωγική χρήση, θέστε `SEED_DEMO_DATA=false` και δημιουργήστε πραγματικούς χρήστες με ξεχωριστή διαδικασία.

## GitHub repo

Προτεινόμενο setup για Railway:

1. Δημιουργήστε private GitHub repository.
2. Κάντε commit τον φάκελο `httf_local_prototype_v2`.
3. Μην κάνετε commit runtime/local data:

```text
httf.db
uploads/*
__pycache__/
.env
```

Το `.gitignore` τα εξαιρεί ήδη. Τα αρχεία που πρέπει να μπουν στο repo είναι ο κώδικας, τα templates, τα static assets, το `requirements.txt`, το `Procfile`, το `.env.example` και το README.

## Railway deployment

Η εφαρμογή είναι έτοιμη για Railway με:

```text
Procfile
requirements.txt
environment-configurable DB_PATH / UPLOAD_DIR
```

Στο Railway:

1. Συνδέστε το private GitHub repo.
2. Δημιουργήστε νέο project από το repo.
3. Προσθέστε volume με mount path:

```text
/data
```

4. Προσθέστε environment variables:

```text
SECRET_KEY=<long random secret>
DB_PATH=/data/httf.db
UPLOAD_DIR=/data/uploads
SEED_DEMO_DATA=true
FLASK_DEBUG=false
```

5. Deploy. Το `Procfile` εκκινεί την εφαρμογή με:

```text
gunicorn app:app --bind 0.0.0.0:$PORT
```

Για feedback demo, κρατήστε μόνο demo/fake δεδομένα.

## Demo εγγραφές

Μόλις ξεκινήσει η εφαρμογή, δημιουργούνται demo εγγραφές μόνο αν η βάση είναι άδεια.

Δοκιμάστε στο Referee Lookup:

- `HTTF-1001`
- `HTTF-1002`
- `HTTF-1003`

Δημόσιες QR-style σελίδες:

- `http://127.0.0.1:5000/athlete/HTTF-1001`
- `http://127.0.0.1:5000/athlete/HTTF-1002`

## Demo λογαριασμοί

Οι χρήστες δημιουργούνται αυτόματα αν ο πίνακας `users` είναι άδειος:

| Ρόλος | Email | Κωδικός |
| --- | --- | --- |
| System Owner | `superadmin@httf.local` | `super123` |
| Ομοσπονδία | `admin@httf.local` | `admin123` |
| Σύλλογος | `club@httf.local` | `club123` |
| Διαιτητής | `referee@httf.local` | `referee123` |

Ο χρήστης συλλόγου βλέπει και επεξεργάζεται μόνο εγγραφές του συλλόγου `ΑΘΛΗΤΙΚΗ ΕΝΩΣΗ ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ`.

## Προτεινόμενο test script

1. Μπείτε στο `Νέα Καταχώρηση`.
2. Καταχωρήστε νέο αθλητή με νέο HTTF ID.
3. Ανοίξτε `Έλεγχος Ομοσπονδίας` και αλλάξτε κατάσταση.
4. Μπείτε στο `Dashboard Συλλόγων` και δείτε τη σύνοψη.
5. Μπείτε στο `Έλεγχος Διαιτητή` και αναζητήστε το HTTF ID.
6. Κατεβάστε το CSV export.

## Δομή φακέλων

- `app.py` - Flask εφαρμογή
- `httf.db` - SQLite βάση, δημιουργείται αυτόματα
- `uploads/` - τοπικά αρχεία
- `templates/` - HTML templates
- `static/style.css` - βασικό CSS

## Επόμενα λογικά βήματα

- πραγματικά QR images για κάθε HTTF ID
- user management UI για δημιουργία/απενεργοποίηση χρηστών
- bulk import από Excel
- απλό email reminder για ληγμένες ιατρικές βεβαιώσεις
- export σε Excel
