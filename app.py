import csv
import functools
import io
import os
import secrets
import sqlite3
from datetime import datetime, date
from urllib.parse import quote

from flask import Flask, g, render_template, request, redirect, url_for, send_file, flash, abort, session
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get('DB_PATH', os.path.join(BASE_DIR, 'httf.db'))
UPLOAD_DIR = os.environ.get('UPLOAD_DIR', os.path.join(BASE_DIR, 'uploads'))
ALLOWED_EXTENSIONS = {'.pdf', '.png', '.jpg', '.jpeg'}

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'local-demo-only')
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
db_dir = os.path.dirname(DB_PATH)
if db_dir:
    os.makedirs(db_dir, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

STATUS_OPTIONS = [
    'ΥΠΟ ΕΛΕΓΧΟ',
    'ΕΚΚΡΕΜΕΙ ΔΙΚΑΙΟΛΟΓΗΤΙΚΟ',
    'ΕΚΚΡΕΜΕΙ ΠΛΗΡΩΜΗ',
    'ΕΠΙΛΕΞΙΜΟΣ',
    'ΜΗ ΕΠΙΛΕΞΙΜΟΣ',
    'ΑΝΕΝΕΡΓΟΣ',
]

ROLE_OPTIONS = ['Αθλητής', 'Αθλήτρια', 'Προπονητής', 'Αρχηγός', 'Έφορος', 'Άλλος']
GENDER_OPTIONS = ['Άνδρας', 'Γυναίκα']
RELATION_OPTIONS = ['Πατέρας', 'Μητέρα', 'Νόμιμος Κηδεμόνας']
PAYMENT_OPTIONS = ['Πληρωμή από Σύλλογο', 'Πληρωμή από Αθλητή μέσω Συλλόγου', 'Ήδη πληρωμένη']
ADMIN_ROLES = ('super_admin', 'federation_admin')
CLUB_ROLES = ADMIN_ROLES + ('club_user',)
REFEREE_ROLES = ADMIN_ROLES + ('referee',)
CLUBS = [
    'Α.Ο. ΙΑΣΩΝ ΒΟΛΟΥ',
    'Α.Ο. ΜΥΤΙΛΗΝΗΣ',
    'Α.Ο. ΣΠΙΝΘΑΡΟΣ',
    'ΑΕ ΑΘΗΝΑ ΜΑΓΚΟΥΦΑΝΑΣ',
    'ΑΕ ΛΕΧΑΙΝΩΝ',
    'ΑΕ ΝΕΑΣ ΚΗΦΙΣΙΑΣ',
    'ΑΕΚ ΠΑΤΡΩΝ',
    'ΑΕΣ ΛΕΣΒΟΥ ΜΑΚΑΡΑΣ',
    'ΑΘΛ. ΕΝΩΣΗ ΚΩΝ/ΠΟΛΕΩΣ ΤΡΙΠΟΛΗΣ',
    'ΑΘΛ.ΕΞΩΡ.ΣΥΛ. ΙΚΑΡΟΣ ΚΑΣΤΡΙΤΣΙΟΥ',
    'ΑΘΛ.ΠΟΛ.ΣΥΛ. ΙΛΙΟΝ',
    'ΑΘΗΝΑΙΚΟΣ ΑΣ ΒΥΡΩΝΑ',
    'ΑΘΛΗΤΙΚΗ ΕΝΩΣΗ ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ',
    'ΑΘΛΗΤΙΚΗ ΕΝΩΣΗ ΠΟΝΤΙΩΝ ΜΕΛΙΣΣΙΩΝ',
    'ΑΘΛΗΤΙΚΟΣ ΟΜΙΛΟΣ ΘΕΡΜΗΣ "ΘΕΡΜΑΙΟΣ"',
    'ΑΘΛΗΤΙΚΟΣ ΣΥΛΛΟΓΟΣ ΡΑΔΑΜΑΝΘΥΣ',
    'ΑΙΓΑΙΟΝ ΕΠΙΤΡΑΠΕΖΙΑ ΑΝΤΙΣΦΑΙΡΙΣΗ',
    'ΑΚ ΖΩΓΡΑΦΟΥ',
    'ΑΝΠΟ ΑΜΟΡΓΟΥ',
    'ΑΟ ΑΝΘΟΥΠΟΛΗΣ',
    'ΑΟ ΑΡΗΣ 2006',
    'ΑΟ ΑΡΙΩΝ ΑΜΑΛΙΑΔΑΣ',
    'ΑΟ ΑΧΑΙΑΣ ΓΑΛΗΝΗ',
    'ΑΟ ΔΑΟ ΑΓΙΑΣ ΒΑΡΒΑΡΑΣ',
    'ΑΟ ΔΑΟ ΤΑΥΡΟΥ',
    'ΑΟ ΔΑΦΝΗΣ-ΥΜΗΤΤΟΥ ΕΥΖΗΝ & ΑΘΛΗΣΗ',
    'ΑΟ ΔΙΟΓΕΝΗΣ ΠΑΤΡΑΣ',
    'ΑΟ ΔΙΟΝΥΣΟΥ',
    'ΑΟ ΔΟΞΑ ΠΕΥΚΗΣ',
    'ΑΟ ΕΑ ΑΘΗΝΑ ΝΕΟΥ ΦΑΛΗΡΟΥ',
    'ΑΟ ΕΑ ΚΑΡΔΙΤΣΑΣ',
    'ΑΟ ΕΠΙΤΡ.ΑΝΤ. ΚΩ',
    'ΑΟ ΖΗΝΩΝ ΓΛΥΦΑΔΑΣ',
    'ΑΟ Η ΠΡΟΟΔΕΥΤΙΚΗ ΑΝΩ ΤΟΥΜΠΑΣ',
    'ΑΟ ΗΡΑΚΛΕΙΟ 2001',
    'ΑΟ ΙΛΙΣΣΟΣ ΚΑΛΛΙΘΕΑΣ',
    'ΑΟ ΚΑΡΕΑ',
    'ΑΟ ΚΗΠΟΥΠΟΛΗΣ',
    'ΑΟ ΚΟΡΩΝΙΔΑ ΓΑΛΑΤΣΙΟΥ',
    'ΑΟ ΞΥΛΟΚΑΣΤΡΟΥ',
    'ΑΟ ΟΡΕΣΤΙΑΔΑΣ',
    'ΑΟ ΠΑΓΩΝΑ ΠΑΤΡΑΣ',
    'ΑΟ ΠΑΡΑΔΕΙΣΟΣ ΑΓ. ΘΩΜΑ ΑΜΑΡΟΥΣΙΟΥ',
    'ΑΟ ΠΕΥΚΗΣ',
    'ΑΟ ΠΟΛΥΓΥΡΟΥ',
    'ΑΟ ΠΟΣΕΙΔΩΝ ΛΟΥΤΡΑΚΙΟΥ',
    'ΑΟ ΠΟΣΕΙΔΩΝΑΣ ΤΗΝΟΥ',
    'ΑΟ ΠΡΟΦΗΤΗ ΗΛΙΑ ΠΕΙΡΑΙΑ',
    'ΑΟ ΤΑΤΑΥΛΑ',
    'ΑΟ ΦΑΕΘΩΝ',
    'ΑΟ ΦΟΙΝΙΚΑΣ ΠΑΤΡΩΝ 2010',
    'ΑΟ ΦΟΙΝΙΞ ΑΓ ΣΟΦΙΑΣ',
    'ΑΟ. ΑΡΧΑΝΩΝ ΓΙΟΥΧΤΑΣ 2010',
    'ΑΟΝ ΦΑΛΗΡΟΥ',
    'ΑΟΣ ΤΕΛΑΜΩΝ',
    'ΑΠΣ ΑΙΑΣ ΕΥΟΣΜΟΥ',
    'ΑΠΣ ΑΝΑΓΕΝΝΗΣΙΑΚΟΣ ΠΑΤΡΩΝ',
    'ΑΠΣ ΝΑΥΑΡΧΟΣ ΒΟΤΣΗΣ',
    'ΑΣΕΑ ΑΝΟΔΟΣ ΠΑΤΡΩΝ',
    'ΑΣΕΑ ΒΕΡΟΙΑΣ',
    'ΑΣΕΑ ΒΟΛΟΥ ΚΕΝΤΑΥΡΟΣ',
    'ΑΣΕΑ ΚΑΒΑΛΑΣ',
    'ΑΣΕΑ "ΚΕΦΑΛΟΝΙΑ"',
    'ΑΣΕΑ ΣΑΡΙΣΕΣ ΦΛΩΡΙΝΑΣ',
    'ΑΣ ΑΤΛΑΝΤΑΣ ΑΓΙΑΣ ΒΑΡΒΑΡΑΣ',
    'ΑΣ ΑΕΤΟΙ ΠΟΛΗΣ',
    'ΑΣ ΔΗΜΟΚΡΙΤΕΙΟ',
    'ΑΣ ΙΦΙΤΟΣ ΠΑΤΡΩΝ',
    'ΑΣ ΚΑΛΛΙΘΕΑΣ ΑΛΦΑ',
    'ΑΣ ΚΛΑΣΣΙΚΟΥ ΑΘΛ. Ο ΠΡΟΜΗΘΕΑΣ',
    'ΑΣ ΜΑΚΕΔΝΟΣ',
    'ΑΣ ΜΑΝΙΑΚΩΝ ΚΕΝΤΑΥΡΟΣ',
    'ΑΣ ΞΑΝΘΗΣ ΖΕΥΣ',
    'ΑΣ ΟΛΥΜ.ΧΩΡΙΟΥ Ο ΦΟΙΒΟΣ',
    'ΑΣ ΠΑΤΡΩΝ ΠΡΟΜΗΘΕΑΣ',
    'ΑΣ ΠΕΡΑ',
    'ΑΣ ΠΕΡΑ ΘΕΣΣΑΛΟΝΙΚΗΣ',
    'ΑΣ ΠΚΔ ΤΑΥΡΟΥ',
    'ΑΣ ΣΕΡΡΩΝ Ο ΠΛΑΤΩΝ',
    'ΑΣ ΤΟ ΓΥΜΝΑΣΙΟ',
    'ΑΣ ΦΑΡΟΣ ΑΛΕΞ/ΠΟΛΗΣ',
    'ΑΣ ΦΙΛΟΝΙΚΗΣ',
    'Γ.Σ. ΚΑΡΔΑΜΥΛΩΝ "ΝΗΡΕΑΣ ΚΑΡΔΑΜΥΛΩΝ"',
    'ΓΑΟ ΠΕΙΡΑΙΑ',
    'ΓΑΣ ΛΕΣΒΟΥ',
    'ΓΑΣ Η ΕΛΕΥΣΙΣ-ΓΑΣΕ ΔΗΜΗΤΡΑ 1972',
    'ΓΑΣ ΧΟΛΑΡΓΟΥ',
    'ΓΝΟΝ ΑΡΗΣ',
    'ΓΟΠ Ο ΓΙΑΝΝΗΣ ΠΑΛΑΣΚΑΣ',
    'ΓΣ ΑΘΗΝΩΝ ΜΑΚΑΜΠΗ',
    'ΓΣ ΑΡΗΣ ΒΟΥΛΑΣ',
    'ΓΣ ΑΤΡΟΜΗΤΟΣ ΑΒΑΝΤΟΣ',
    'ΓΣ ΒΟΛΟΥ',
    'ΓΣ ΣΕΡΡΕΣ 93',
    'ΓΣ ΦΙΛΙΑ ΟΡΕΣΤΙΑΔΑΣ',
    'ΔΥΝΑΜΗ ΑΣ',
    'ΕΑ ΒΟΧΑΣ',
    'ΕΝΩΣΗ ΑΘΛΟΠΑΙΔΙΩΝ ΠΑΤΡΩΝ',
    'ΕΦΕΑ ΑΠΟΛΛΩΝ',
    'ΜΑΣ ΑΕΤΟΣ ΘΕΣ/ΝΙΚΗΣ',
    'ΜΕΓΑΣ ΑΛΕΞΑΝΔΡΟΣ ΗΛΙΟΥΠΟΛΗΣ',
    'ΜΕΣ ΝΕΝΗΤΩΝ Η ΒΟΚΑΡΙΑ',
    'ΜΕΣΟΓΕΙΑΚΟΣ Α.Σ.',
    'ΜΓΣ ΑΠΟΛΛΩΝ ΚΑΛΑΜΑΡΙΑΣ',
    'ΜΓΣ ΕΘΝΙΚΟΣ ΑΛΕΞΑΝΔΡΟΥΠΟΛΗΣ',
    'ΜΣΒ ΧΙΟΥ Ο ΦΑΡΟΣ',
    'Ν.Ο. ΠΕΥΚΗΣ-ΛΥΚΟΒΡΥΣΗΣ',
    'ΝΕΑΝΙΚΗ ΕΣΤΙΑ ΜΕΓΑΡΙΔΟΣ',
    'Ο.Ε.ΑΝΤΙΣΦΑΙΡΙΣΗΣ ΚΑΛΑΜΑΤΑΣ',
    'ΟΑ ΧΑΝΙΩΝ',
    'ΟΑΑ ΗΡΑΚΛΕΙΟΥ',
    'ΟΕΑ ΒΕΡΟΙΑΣ',
    'ΟΕΑ ΘΕΣΣΑΛΟΝΙΚΗΣ',
    'ΟΕΑ ΚΟΡΙΝΘΟΥ Ο ΛΕΩΝ',
    'ΟΕΑ ΡΕΘΥΜΝΟΥ',
    'ΟΕΑ ΦΛΩΡΙΝΑΣ',
    'ΟΕΑ ΧΙΟΥ',
    'ΟΕΑ ΕΔΕΣΣΑΣ',
    'ΟΛΥΜΠΙΑΚΟΣ ΣΦΠ',
    'ΟΦΝ ΙΩΝΙΑΣ',
    'ΠΑΓΧΙΑΚΟΣ ΓΣ',
    'PALOMA ΠΡΕΒΕΖΑΣ ΚΟΚΚΙΝΙΑ',
    'ΠΑΛ ΦΟΙΝΙΚΕΣ ΓΛΥΦ. ΠΑΤΡΩΝ',
    'ΠΑΝΑΘΗΝΑΙΚΟΣ ΑΟ',
    'ΠΑΝΕΛΛΗΝΙΟΣ ΓΣ',
    'ΠΑΝΙΩΝΙΟΣ ΑΟ ΧΙΟΥ',
    'ΠΑΝΙΩΝΙΟΣ ΓΣ',
    'ΠΑΟ ΦΥΛΗΣ',
    'ΠΑΣ ΕΧΕΔΩΡΟΣ',
    'ΠΟΚ ΕΣΠΕΡΟΣ',
    'ΡΟΥΦ 1980',
    'ΣΕΑ ΚΟΖΑΝΗΣ',
    'ΣΚΑΚΙΣΤΙΚΗ ΑΚΑΔΗΜΙΑ ΛΑΜΙΑΣ',
    'ΣΥΝΔΕΣΜΟΣ ΑΙΓΥΠΤΙΩΤΩΝ ΕΛΛΗΝΩΝ',
    'ΦΑΡΟΣ ΑΟ ΠΑΤΡΑΣ',
    'ΦΑΣΤ-ΦΙΛΟΔΟΞΟΣ ΣΥΛΛΟΓΟΣ ΤΡΙΚΑΛΩΝ ΕΑ',
    'ΦΕΑ ΙΩΑΝΝΙΝΩΝ',
    'ΦΕΣ Η ΚΑΝΤΖΑ',
    'ΦΟ ΚΑΡΔΙΤΣΑΣ',
    'ΧΑΝ ΘΕΣΣΑΛΟΝΙΚΗΣ',
    'ΧΡΙΣΤΙΑΝΙΚΗ ΑΔΕΛΦΟΤΗΤΑ ΝΕΩΝ ΑΘΗΝΩΝ',
    '"Η ΠΡΟΟΔΟΣ" ΑΣ Ν. ΒΟΥΤΖΑ ΡΑΦΗΝΑΣ',
]


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def get_user(user_id):
    if not user_id:
        return None
    return get_db().execute(
        'SELECT * FROM users WHERE id = ? AND is_active = 1',
        (user_id,)
    ).fetchone()


@app.before_request
def load_current_user():
    g.user = get_user(session.get('user_id'))
    if request.method == 'POST':
        token = session.get('_csrf_token')
        submitted = request.form.get('_csrf_token', '')
        if not token or not secrets.compare_digest(token, submitted):
            abort(400)


def csrf_token():
    token = session.get('_csrf_token')
    if not token:
        token = secrets.token_urlsafe(32)
        session['_csrf_token'] = token
    return token


def is_safe_next_url(next_url):
    return next_url and next_url.startswith('/') and not next_url.startswith('//')


def default_landing_for(user):
    if user['role'] == 'referee':
        return url_for('referee_lookup')
    if user['role'] == 'club_user':
        return url_for('club_dashboard')
    return url_for('index')


def login_required(view):
    @functools.wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            return redirect(url_for('login', next=request.path))
        return view(*args, **kwargs)
    return wrapped_view


def roles_required(*roles):
    def decorator(view):
        @functools.wraps(view)
        def wrapped_view(*args, **kwargs):
            if g.user is None:
                return redirect(url_for('login', next=request.path))
            if g.user['role'] == 'super_admin' or g.user['role'] in roles:
                return view(*args, **kwargs)
            abort(403)
        return wrapped_view
    return decorator


def has_role(*roles):
    return g.user is not None and (g.user['role'] == 'super_admin' or g.user['role'] in roles)


def available_clubs_for_current_user():
    if g.user and g.user['role'] == 'club_user':
        return [g.user['club_name']] if g.user['club_name'] else []
    return CLUBS


def current_user_can_edit_athlete(athlete):
    if has_role(*ADMIN_ROLES):
        return True
    return (
        g.user is not None
        and g.user['role'] == 'club_user'
        and g.user['club_name']
        and athlete['club_name'] == g.user['club_name']
    )


def record_audit(action, athlete_id=None, details=''):
    if g.get('user') is None:
        return
    get_db().execute('''
        INSERT INTO audit_log (user_id, action, athlete_id, details, created_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (
        g.user['id'],
        action,
        athlete_id,
        details,
        datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    ))


def allowed_file(filename: str) -> bool:
    return os.path.splitext(filename.lower())[1] in ALLOWED_EXTENSIONS


def save_upload(file_storage, prefix):
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    if not allowed_file(filename):
        raise ValueError('Μη αποδεκτός τύπος αρχείου.')
    stamped = f"{prefix}_{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{filename}"
    path = os.path.join(UPLOAD_DIR, stamped)
    file_storage.save(path)
    return stamped


def calculate_age(birth_date_str):
    try:
        dob = datetime.strptime(birth_date_str, '%Y-%m-%d').date()
    except Exception:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def compute_status(row):
    if row['status'] and row['status'] not in ('ΥΠΟ ΕΛΕΓΧΟ', ''):
        return row['status']
    if not row['medical_file'] or not row['terms_file']:
        return 'ΕΚΚΡΕΜΕΙ ΔΙΚΑΙΟΛΟΓΗΤΙΚΟ'
    if not row['payment_method']:
        return 'ΕΚΚΡΕΜΕΙ ΠΛΗΡΩΜΗ'
    if row['medical_expiry']:
        try:
            exp = datetime.strptime(row['medical_expiry'], '%Y-%m-%d').date()
            if exp < date.today():
                return 'ΜΗ ΕΠΙΛΕΞΙΜΟΣ'
        except Exception:
            pass
    return 'ΥΠΟ ΕΛΕΓΧΟ'


def current_season():
    today = date.today()
    year = today.year
    if today.month >= 9:
        return f'{year}-{year + 1}'
    return f'{year - 1}-{year}'


def init_db(seed=False):
    db = sqlite3.connect(DB_PATH)
    cur = db.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS athletes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submitted_at TEXT NOT NULL,
            club_name TEXT NOT NULL,
            club_registry TEXT,
            club_contact_name TEXT NOT NULL,
            club_email TEXT NOT NULL,
            club_phone TEXT NOT NULL,
            httf_id TEXT NOT NULL UNIQUE,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            birth_date TEXT NOT NULL,
            gender TEXT NOT NULL,
            role TEXT NOT NULL,
            medical_file TEXT,
            terms_file TEXT,
            payment_receipt_file TEXT,
            photo_file TEXT,
            payment_method TEXT,
            guardian_name TEXT,
            guardian_email TEXT,
            guardian_phone TEXT,
            guardian_relation TEXT,
            club_declaration INTEGER DEFAULT 0,
            federation_license TEXT,
            medical_expiry TEXT,
            status TEXT DEFAULT 'ΥΠΟ ΕΛΕΓΧΟ',
            reviewed_by TEXT,
            review_date TEXT,
            notes TEXT,
            active_season TEXT DEFAULT '2025-2026'
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('super_admin', 'federation_admin', 'club_user', 'referee')),
            club_name TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TEXT NOT NULL,
            last_login_at TEXT
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            athlete_id INTEGER,
            details TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(athlete_id) REFERENCES athletes(id)
        )
    ''')
    db.commit()

    if seed:
        existing = cur.execute('SELECT COUNT(*) FROM athletes').fetchone()[0]
        if existing == 0:
            rows = [
                ('2026-03-01 10:00', 'ΑΘΛΗΤΙΚΗ ΕΝΩΣΗ ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ', 'S-001', 'Μαρία Κωνσταντίνου', 'aek@example.gr', '2100000001', 'HTTF-1001', 'Γιώργος', 'Παπαδόπουλος', '2008-05-11', 'Άνδρας', 'Αθλητής', None, None, None, None, 'Ήδη πληρωμένη', 'Ελένη Παπαδοπούλου', 'parent1@example.gr', '6900000001', 'Μητέρα', 1, 'ΔΕΛ-5001', '2026-09-30', 'ΕΠΙΛΕΞΙΜΟΣ', 'ΕΤΤΟ Admin', '2026-03-02', 'Demo εγγραφή', '2025-2026'),
                ('2026-03-02 11:30', 'ΧΑΝ ΘΕΣΣΑΛΟΝΙΚΗΣ', 'S-002', 'Νίκος Ιωάννου', 'xan@example.gr', '2310000002', 'HTTF-1002', 'Άννα', 'Νικολάου', '2012-02-20', 'Γυναίκα', 'Αθλήτρια', None, None, None, None, 'Πληρωμή από Σύλλογο', 'Ιωάννα Νικολάου', 'parent2@example.gr', '6900000002', 'Μητέρα', 1, 'ΔΕΛ-5002', '2025-01-15', 'ΜΗ ΕΠΙΛΕΞΙΜΟΣ', 'ΕΤΤΟ Admin', '2026-03-03', 'Έληξε η ιατρική βεβαίωση', '2025-2026'),
                ('2026-03-03 09:15', 'ΟΛΥΜΠΙΑΚΟΣ ΣΦΠ', 'S-003', 'Στέλιος Δημητρίου', 'oly@example.gr', '2100000003', 'HTTF-1003', 'Πέτρος', 'Γεωργίου', '2005-10-08', 'Άνδρας', 'Αθλητής', None, None, None, None, '', None, None, None, None, 1, '', '', 'ΕΚΚΡΕΜΕΙ ΠΛΗΡΩΜΗ', 'ΕΤΤΟ Admin', '2026-03-03', 'Αναμένεται πληρωμή', '2025-2026'),
            ]
            cur.executemany('''
                INSERT INTO athletes (
                    submitted_at, club_name, club_registry, club_contact_name, club_email, club_phone,
                    httf_id, first_name, last_name, birth_date, gender, role, medical_file, terms_file,
                    payment_receipt_file, photo_file, payment_method, guardian_name, guardian_email,
                    guardian_phone, guardian_relation, club_declaration, federation_license, medical_expiry,
                    status, reviewed_by, review_date, notes, active_season
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', rows)
            db.commit()
        existing_users = cur.execute('SELECT COUNT(*) FROM users').fetchone()[0]
        if existing_users == 0:
            now = datetime.now().strftime('%Y-%m-%d %H:%M')
            users = [
                (
                    'superadmin@httf.local',
                    generate_password_hash('super123'),
                    'System Owner',
                    'super_admin',
                    None,
                    1,
                    now,
                    None,
                ),
                (
                    'admin@httf.local',
                    generate_password_hash('admin123'),
                    'ΕΤΤΟ Admin',
                    'federation_admin',
                    None,
                    1,
                    now,
                    None,
                ),
                (
                    'club@httf.local',
                    generate_password_hash('club123'),
                    'Υπεύθυνος Συλλόγου',
                    'club_user',
                    'ΑΘΛΗΤΙΚΗ ΕΝΩΣΗ ΚΩΝΣΤΑΝΤΙΝΟΥΠΟΛΕΩΣ',
                    1,
                    now,
                    None,
                ),
                (
                    'referee@httf.local',
                    generate_password_hash('referee123'),
                    'Διαιτητής Demo',
                    'referee',
                    None,
                    1,
                    now,
                    None,
                ),
            ]
            cur.executemany('''
                INSERT INTO users (
                    email, password_hash, full_name, role, club_name, is_active, created_at, last_login_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', users)
            db.commit()
    db.close()


@app.route('/login', methods=['GET', 'POST'])
def login():
    if g.user is not None:
        return redirect(default_landing_for(g.user))
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        next_url = request.form.get('next', '')
        user = get_db().execute(
            'SELECT * FROM users WHERE lower(email) = ? AND is_active = 1',
            (email,)
        ).fetchone()
        if user and check_password_hash(user['password_hash'], password):
            session.clear()
            session['user_id'] = user['id']
            csrf_token()
            get_db().execute(
                'UPDATE users SET last_login_at = ? WHERE id = ?',
                (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), user['id'])
            )
            get_db().commit()
            if is_safe_next_url(next_url):
                return redirect(next_url)
            return redirect(default_landing_for(user))
        flash('Λάθος email ή κωδικός πρόσβασης.', 'error')
    return render_template('login.html', next=request.args.get('next', ''))


@app.route('/logout', methods=['POST'])
@login_required
def logout():
    session.clear()
    flash('Αποσυνδεθήκατε επιτυχώς.', 'success')
    return redirect(url_for('login'))


@app.route('/')
@login_required
def index():
    if g.user['role'] == 'referee':
        return redirect(url_for('referee_lookup'))
    db = get_db()
    where = ''
    params = []
    if g.user['role'] == 'club_user':
        where = 'WHERE club_name = ?'
        params.append(g.user['club_name'])
    stats = db.execute(f'''
        SELECT
          COUNT(*) AS total,
          SUM(CASE WHEN status = 'ΕΠΙΛΕΞΙΜΟΣ' THEN 1 ELSE 0 END) AS eligible,
          SUM(CASE WHEN status LIKE 'ΕΚΚΡΕΜΕΙ%' OR status='ΥΠΟ ΕΛΕΓΧΟ' THEN 1 ELSE 0 END) AS pending,
          SUM(CASE WHEN status = 'ΜΗ ΕΠΙΛΕΞΙΜΟΣ' THEN 1 ELSE 0 END) AS blocked
        FROM athletes
        {where}
    ''', params).fetchone()
    latest = db.execute(f'SELECT * FROM athletes {where} ORDER BY id DESC LIMIT 8', params).fetchall()
    return render_template('index.html', stats=stats, latest=latest)


def generate_httf_id():
    db = get_db()
    row = db.execute("SELECT httf_id FROM athletes ORDER BY id DESC LIMIT 1").fetchone()
    if row and row['httf_id']:
        try:
            num = int(row['httf_id'].split('-')[-1]) + 1
        except ValueError:
            num = 1001
    else:
        num = 1001
    return f'HTTF-{num}'


@app.route('/submit', methods=['GET', 'POST'])
@roles_required(*CLUB_ROLES)
def submit_athlete():
    if request.method == 'POST':
        form = request.form
        httf_id = form.get('httf_id', '').strip()
        if not httf_id:
            httf_id = generate_httf_id()
        club_name = g.user['club_name'] if g.user['role'] == 'club_user' else form.get('club_name', '').strip()
        if not club_name:
            flash('Πρέπει να επιλεγεί σύλλογος.', 'error')
            return render_template('submit.html', clubs=available_clubs_for_current_user(), roles=ROLE_OPTIONS,
                                   genders=GENDER_OPTIONS, relations=RELATION_OPTIONS, payments=PAYMENT_OPTIONS,
                                   next_httf_id=generate_httf_id(), fixed_club=g.user['club_name'])
        age = calculate_age(form.get('birth_date', ''))
        guardian_needed = age is not None and age < 18
        try:
            medical = save_upload(request.files.get('medical_file'), httf_id or 'medical')
            terms = save_upload(request.files.get('terms_file'), httf_id or 'terms')
            payment_receipt = save_upload(request.files.get('payment_receipt_file'), httf_id or 'pay')
            photo = save_upload(request.files.get('photo_file'), httf_id or 'photo')
        except ValueError as exc:
            flash(str(exc), 'error')
            return render_template('submit.html', clubs=available_clubs_for_current_user(), roles=ROLE_OPTIONS, genders=GENDER_OPTIONS,
                                   relations=RELATION_OPTIONS, payments=PAYMENT_OPTIONS,
                                   next_httf_id=generate_httf_id(), fixed_club=g.user['club_name'] if g.user['role'] == 'club_user' else None)

        db = get_db()
        try:
            cur = db.execute('''
                INSERT INTO athletes (
                    submitted_at, club_name, club_registry, club_contact_name, club_email, club_phone,
                    httf_id, first_name, last_name, birth_date, gender, role, medical_file, terms_file,
                    payment_receipt_file, photo_file, payment_method, guardian_name, guardian_email,
                    guardian_phone, guardian_relation, club_declaration, medical_expiry, active_season, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().strftime('%Y-%m-%d %H:%M'),
                club_name,
                form.get('club_registry', '').strip(),
                form.get('club_contact_name', '').strip(),
                form.get('club_email', '').strip(),
                form.get('club_phone', '').strip(),
                httf_id,
                form.get('first_name', '').strip(),
                form.get('last_name', '').strip(),
                form.get('birth_date', '').strip(),
                form.get('gender', '').strip(),
                form.get('role', '').strip(),
                medical,
                terms,
                payment_receipt,
                photo,
                form.get('payment_method', '').strip(),
                form.get('guardian_name', '').strip() if guardian_needed else '',
                form.get('guardian_email', '').strip() if guardian_needed else '',
                form.get('guardian_phone', '').strip() if guardian_needed else '',
                form.get('guardian_relation', '').strip() if guardian_needed else '',
                1 if form.get('club_declaration') == 'on' else 0,
                form.get('medical_expiry', '').strip(),
                current_season(),
                'ΥΠΟ ΕΛΕΓΧΟ'
            ))
            record_audit('athlete_created', cur.lastrowid, f'HTTF ID {httf_id}')
            db.commit()
            flash('Η εγγραφή καταχωρήθηκε επιτυχώς.', 'success')
            return redirect(url_for('club_dashboard'))
        except sqlite3.IntegrityError:
            flash('Υπάρχει ήδη εγγραφή με τον ίδιο Αριθμό Μητρώου Ομοσπονδίας.', 'error')

    return render_template('submit.html', clubs=available_clubs_for_current_user(), roles=ROLE_OPTIONS, genders=GENDER_OPTIONS,
                           relations=RELATION_OPTIONS, payments=PAYMENT_OPTIONS,
                           next_httf_id=generate_httf_id(), fixed_club=g.user['club_name'] if g.user['role'] == 'club_user' else None)


@app.route('/edit/<int:athlete_id>', methods=['GET', 'POST'])
@roles_required(*CLUB_ROLES)
def edit_athlete(athlete_id):
    db = get_db()
    athlete = db.execute('SELECT * FROM athletes WHERE id=?', (athlete_id,)).fetchone()
    if not athlete:
        abort(404)
    if not current_user_can_edit_athlete(athlete):
        abort(403)
    if request.method == 'POST':
        form = request.form
        age = calculate_age(form.get('birth_date', ''))
        guardian_needed = age is not None and age < 18
        club_name = athlete['club_name'] if g.user['role'] == 'club_user' else form.get('club_name', '').strip()
        try:
            medical = save_upload(request.files.get('medical_file'), athlete['httf_id'])
            terms = save_upload(request.files.get('terms_file'), athlete['httf_id'])
            payment_receipt = save_upload(request.files.get('payment_receipt_file'), athlete['httf_id'])
            photo = save_upload(request.files.get('photo_file'), athlete['httf_id'])
        except ValueError as exc:
            flash(str(exc), 'error')
            return render_template('edit.html', athlete=athlete, clubs=available_clubs_for_current_user(), roles=ROLE_OPTIONS,
                                   genders=GENDER_OPTIONS, relations=RELATION_OPTIONS, payments=PAYMENT_OPTIONS,
                                   fixed_club=g.user['club_name'] if g.user['role'] == 'club_user' else None)
        db.execute('''
            UPDATE athletes SET
                club_name=?, club_registry=?, club_contact_name=?, club_email=?, club_phone=?,
                first_name=?, last_name=?, birth_date=?, gender=?, role=?,
                medical_file=COALESCE(NULLIF(?, ''), medical_file),
                terms_file=COALESCE(NULLIF(?, ''), terms_file),
                payment_receipt_file=COALESCE(NULLIF(?, ''), payment_receipt_file),
                photo_file=COALESCE(NULLIF(?, ''), photo_file),
                payment_method=?, guardian_name=?, guardian_email=?, guardian_phone=?,
                guardian_relation=?, club_declaration=?, medical_expiry=?
            WHERE id=?
        ''', (
            club_name,
            form.get('club_registry', '').strip(),
            form.get('club_contact_name', '').strip(),
            form.get('club_email', '').strip(),
            form.get('club_phone', '').strip(),
            form.get('first_name', '').strip(),
            form.get('last_name', '').strip(),
            form.get('birth_date', '').strip(),
            form.get('gender', '').strip(),
            form.get('role', '').strip(),
            medical or '',
            terms or '',
            payment_receipt or '',
            photo or '',
            form.get('payment_method', '').strip(),
            form.get('guardian_name', '').strip() if guardian_needed else '',
            form.get('guardian_email', '').strip() if guardian_needed else '',
            form.get('guardian_phone', '').strip() if guardian_needed else '',
            form.get('guardian_relation', '').strip() if guardian_needed else '',
            1 if form.get('club_declaration') == 'on' else 0,
            form.get('medical_expiry', '').strip(),
            athlete_id
        ))
        record_audit('athlete_updated', athlete_id, f'HTTF ID {athlete["httf_id"]}')
        db.commit()
        flash('Η εγγραφή ενημερώθηκε επιτυχώς.', 'success')
        return redirect(url_for('club_dashboard'))
    return render_template('edit.html', athlete=athlete, clubs=available_clubs_for_current_user(), roles=ROLE_OPTIONS,
                           genders=GENDER_OPTIONS, relations=RELATION_OPTIONS, payments=PAYMENT_OPTIONS,
                           fixed_club=g.user['club_name'] if g.user['role'] == 'club_user' else None)


@app.route('/club-dashboard')
@roles_required(*CLUB_ROLES)
def club_dashboard():
    db = get_db()
    club = request.args.get('club', '').strip()
    if g.user['role'] == 'club_user':
        club = g.user['club_name']
        if not club:
            abort(403)
    if club:
        athletes = db.execute('SELECT * FROM athletes WHERE club_name = ? ORDER BY id DESC', (club,)).fetchall()
        summary = db.execute('''
            SELECT club_name,
                   COUNT(*) AS total,
                   SUM(CASE WHEN status='ΕΠΙΛΕΞΙΜΟΣ' THEN 1 ELSE 0 END) AS eligible,
                   SUM(CASE WHEN status LIKE 'ΕΚΚΡΕΜΕΙ%' OR status='ΥΠΟ ΕΛΕΓΧΟ' THEN 1 ELSE 0 END) AS pending,
                   SUM(CASE WHEN status='ΜΗ ΕΠΙΛΕΞΙΜΟΣ' THEN 1 ELSE 0 END) AS blocked
            FROM athletes
            WHERE club_name = ?
            GROUP BY club_name
        ''', (club,)).fetchone()
        if g.user['role'] == 'club_user':
            club_summaries = db.execute('''
                SELECT club_name,
                       COUNT(*) AS total,
                       SUM(CASE WHEN status='ΕΠΙΛΕΞΙΜΟΣ' THEN 1 ELSE 0 END) AS eligible,
                       SUM(CASE WHEN status LIKE 'ΕΚΚΡΕΜΕΙ%' OR status='ΥΠΟ ΕΛΕΓΧΟ' THEN 1 ELSE 0 END) AS pending,
                       SUM(CASE WHEN status='ΜΗ ΕΠΙΛΕΞΙΜΟΣ' THEN 1 ELSE 0 END) AS blocked
                FROM athletes
                WHERE club_name = ?
                GROUP BY club_name
                ORDER BY club_name
            ''', (club,)).fetchall()
        else:
            club_summaries = db.execute('''
                SELECT club_name,
                       COUNT(*) AS total,
                       SUM(CASE WHEN status='ΕΠΙΛΕΞΙΜΟΣ' THEN 1 ELSE 0 END) AS eligible,
                       SUM(CASE WHEN status LIKE 'ΕΚΚΡΕΜΕΙ%' OR status='ΥΠΟ ΕΛΕΓΧΟ' THEN 1 ELSE 0 END) AS pending,
                       SUM(CASE WHEN status='ΜΗ ΕΠΙΛΕΞΙΜΟΣ' THEN 1 ELSE 0 END) AS blocked
                FROM athletes
                GROUP BY club_name
                ORDER BY club_name
            ''').fetchall()
    else:
        athletes = db.execute('SELECT * FROM athletes ORDER BY club_name, last_name').fetchall()
        summary = None
        club_summaries = db.execute('''
            SELECT club_name,
                   COUNT(*) AS total,
                   SUM(CASE WHEN status='ΕΠΙΛΕΞΙΜΟΣ' THEN 1 ELSE 0 END) AS eligible,
                   SUM(CASE WHEN status LIKE 'ΕΚΚΡΕΜΕΙ%' OR status='ΥΠΟ ΕΛΕΓΧΟ' THEN 1 ELSE 0 END) AS pending,
                   SUM(CASE WHEN status='ΜΗ ΕΠΙΛΕΞΙΜΟΣ' THEN 1 ELSE 0 END) AS blocked
            FROM athletes
            GROUP BY club_name
            ORDER BY club_name
        ''').fetchall()
    return render_template('club_dashboard.html', athletes=athletes, club=club, club_summaries=club_summaries,
                           summary=summary, can_view_all_clubs=has_role(*ADMIN_ROLES))


@app.route('/admin')
@roles_required(*ADMIN_ROLES)
def admin_list():
    db = get_db()
    status_filter = request.args.get('status', '').strip()
    search = request.args.get('q', '').strip()
    query = 'SELECT * FROM athletes WHERE 1=1'
    params = []
    if status_filter:
        query += ' AND status = ?'
        params.append(status_filter)
    if search:
        query += ' AND (httf_id LIKE ? OR first_name LIKE ? OR last_name LIKE ? OR club_name LIKE ?)'
        s = f'%{search}%'
        params.extend([s, s, s, s])
    query += ' ORDER BY id DESC'
    athletes = db.execute(query, params).fetchall()
    return render_template('admin_list.html', athletes=athletes, statuses=STATUS_OPTIONS,
                           status_filter=status_filter, search=search)


@app.route('/admin/review/<int:athlete_id>', methods=['GET', 'POST'])
@roles_required(*ADMIN_ROLES)
def admin_review(athlete_id):
    db = get_db()
    athlete = db.execute('SELECT * FROM athletes WHERE id=?', (athlete_id,)).fetchone()
    if not athlete:
        abort(404)
    if request.method == 'POST':
        status = request.form.get('status', '').strip()
        medical_expiry = request.form.get('medical_expiry', '').strip()
        reviewed_by = request.form.get('reviewed_by', '').strip()
        federation_license = request.form.get('federation_license', '').strip()
        notes = request.form.get('notes', '').strip()
        review_date = datetime.now().strftime('%Y-%m-%d %H:%M')
        db.execute('''
            UPDATE athletes
            SET status=?, medical_expiry=?, reviewed_by=?, federation_license=?, notes=?, review_date=?
            WHERE id=?
        ''', (status, medical_expiry, reviewed_by, federation_license, notes, review_date, athlete_id))
        record_audit('athlete_reviewed', athlete_id, f'Status {status}')
        db.commit()
        flash('Η εγγραφή ενημερώθηκε.', 'success')
        return redirect(url_for('admin_list'))
    computed = compute_status(athlete)
    return render_template('admin_review.html', athlete=athlete, statuses=STATUS_OPTIONS, suggested=computed)


@app.route('/referee', methods=['GET', 'POST'])
@roles_required(*REFEREE_ROLES)
def referee_lookup():
    athletes = []
    query = ''
    if request.method == 'POST':
        query = request.form.get('query', '').strip()
        db = get_db()
        athletes = db.execute('''
            SELECT * FROM athletes
            WHERE httf_id = ? OR last_name LIKE ? OR first_name LIKE ? OR federation_license = ?
            ORDER BY last_name, first_name
        ''', (query, f'%{query}%', f'%{query}%', query)).fetchall()
    return render_template('referee.html', athletes=athletes, query=query)


@app.route('/athlete/<httf_id>')
def athlete_public(httf_id):
    db = get_db()
    athlete = db.execute('SELECT * FROM athletes WHERE httf_id = ?', (httf_id,)).fetchone()
    if not athlete:
        abort(404)
    return render_template('athlete_public.html', athlete=athlete)


@app.route('/qr/<httf_id>')
def qr_redirect(httf_id):
    return redirect(url_for('athlete_public', httf_id=httf_id))


@app.route('/exports/athletes.csv')
@roles_required(*CLUB_ROLES)
def export_csv():
    db = get_db()
    if g.user['role'] == 'club_user':
        rows = db.execute(
            'SELECT * FROM athletes WHERE club_name = ? ORDER BY club_name, last_name, first_name',
            (g.user['club_name'],)
        ).fetchall()
        export_details = f'Club export {g.user["club_name"]}'
    else:
        rows = db.execute('SELECT * FROM athletes ORDER BY club_name, last_name, first_name').fetchall()
        export_details = 'Full export'
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'submitted_at', 'club_name', 'club_registry', 'club_contact_name', 'club_email', 'club_phone',
        'httf_id', 'first_name', 'last_name', 'birth_date', 'gender', 'role', 'payment_method',
        'guardian_name', 'guardian_email', 'guardian_phone', 'guardian_relation', 'club_declaration',
        'federation_license', 'medical_expiry', 'status', 'reviewed_by', 'review_date', 'notes', 'active_season'
    ])
    for r in rows:
        writer.writerow([r[k] for k in [
            'submitted_at', 'club_name', 'club_registry', 'club_contact_name', 'club_email', 'club_phone',
            'httf_id', 'first_name', 'last_name', 'birth_date', 'gender', 'role', 'payment_method',
            'guardian_name', 'guardian_email', 'guardian_phone', 'guardian_relation', 'club_declaration',
            'federation_license', 'medical_expiry', 'status', 'reviewed_by', 'review_date', 'notes', 'active_season'
        ]])
    record_audit('athletes_exported', None, export_details)
    db.commit()
    mem = io.BytesIO(output.getvalue().encode('utf-8-sig'))
    mem.seek(0)
    return send_file(mem, mimetype='text/csv', as_attachment=True, download_name='athletes_export.csv')


@app.template_filter('status_class')
def status_class(status):
    if status == 'ΕΠΙΛΕΞΙΜΟΣ':
        return 'green'
    if status in ('ΜΗ ΕΠΙΛΕΞΙΜΟΣ', 'ΑΝΕΝΕΡΓΟΣ'):
        return 'red'
    return 'amber'


@app.context_processor
def inject_globals():
    return {
        'clubs': CLUBS,
        'quote': quote,
        'current_user': g.get('user'),
        'csrf_token': csrf_token,
        'is_admin': has_role(*ADMIN_ROLES),
        'is_club_user': g.get('user') is not None and g.user['role'] == 'club_user',
        'is_referee': g.get('user') is not None and g.user['role'] == 'referee',
    }


def env_flag(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.lower() in ('1', 'true', 'yes', 'on')


init_db(seed=env_flag('SEED_DEMO_DATA', True))


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=env_flag('FLASK_DEBUG', True), port=port)
