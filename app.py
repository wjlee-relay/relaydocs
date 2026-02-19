"""
RelayDocs — Protection Engineering Document Portal
Backend: Flask + SQLite
"""

from flask import Flask, request, jsonify, send_from_directory, session, redirect, url_for, render_template
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3, os, uuid

app = Flask(__name__)
app.secret_key = 'CHANGE-THIS-TO-A-RANDOM-SECRET-KEY'

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
ALLOWED_EXTENSIONS = {'pdf'}
DB_PATH = os.path.join(os.path.dirname(__file__), 'relaydocs.db')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                username  TEXT UNIQUE NOT NULL,
                password  TEXT NOT NULL,
                role      TEXT DEFAULT 'admin',
                created   TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS documents (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                device      TEXT NOT NULL,
                doc_type    TEXT NOT NULL,
                version     TEXT,
                filename    TEXT NOT NULL,
                uploaded_by TEXT,
                uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
                notes       TEXT
            );
            CREATE TABLE IF NOT EXISTS devices (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT UNIQUE NOT NULL,
                icon        TEXT DEFAULT '📁',
                description TEXT DEFAULT '',
                sort_order  INTEGER DEFAULT 0
            );
        """)
        existing = db.execute("SELECT id FROM users WHERE username='admin'").fetchone()
        if not existing:
            db.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                ('admin', generate_password_hash('changeme123'), 'admin'))
            db.commit()
            print("✅ Default admin created — username: admin, password: changeme123")
        count = db.execute("SELECT COUNT(*) FROM devices").fetchone()[0]
        if count == 0:
            db.executemany("INSERT INTO devices (name, icon, description, sort_order) VALUES (?, ?, ?, ?)", [
                ('SIPROTEC 5',  '⚡', 'Protection, automation & monitoring relay family', 1),
                ('SICAM A8000', '🔌', 'Substation automation & RTU systems', 2),
            ])
            db.commit()
            print("✅ Default devices seeded")

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated

# ── Public API ────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/api/devices')
def get_devices():
    with get_db() as db:
        rows = db.execute("""
            SELECT d.id, d.name, d.icon, d.description, d.sort_order,
                   COUNT(doc.id) as count
            FROM devices d
            LEFT JOIN documents doc ON doc.device = d.name
            GROUP BY d.id ORDER BY d.sort_order, d.name
        """).fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/api/doctypes')
def get_doctypes():
    device = request.args.get('device', '')
    with get_db() as db:
        rows = db.execute("""
            SELECT doc_type, COUNT(*) as count FROM documents
            WHERE device = ? GROUP BY doc_type ORDER BY doc_type
        """, (device,)).fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/api/documents')
def get_documents():
    device  = request.args.get('device', '')
    doctype = request.args.get('type', '')
    search  = request.args.get('search', '')
    query, params = "SELECT * FROM documents WHERE 1=1", []
    if device:  query += " AND device = ?";  params.append(device)
    if doctype: query += " AND doc_type = ?"; params.append(doctype)
    if search:
        query += " AND (title LIKE ? OR notes LIKE ? OR device LIKE ? OR doc_type LIKE ?)"
        s = f"%{search}%"; params.extend([s, s, s, s])
    query += " ORDER BY uploaded_at DESC"
    with get_db() as db:
        rows = db.execute(query, params).fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/api/documents/<int:doc_id>/file')
def download_document(doc_id):
    with get_db() as db:
        doc = db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    if not doc: return jsonify({'error': 'Not found'}), 404
    return send_from_directory(UPLOAD_FOLDER, doc['filename'], as_attachment=False)

# ── Admin Auth ────────────────────────────────────────────────────────────────

@app.route('/admin/login', methods=['GET'])
def login_page():
    return render_template('login.html')

@app.route('/admin/login', methods=['POST'])
def login():
    data = request.get_json()
    with get_db() as db:
        user = db.execute("SELECT * FROM users WHERE username = ?", (data.get('username','').strip(),)).fetchone()
    if user and check_password_hash(user['password'], data.get('password','')):
        session['user_id'] = user['id']; session['username'] = user['username']
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Invalid username or password'}), 401

@app.route('/admin/logout')
def logout():
    session.clear(); return redirect(url_for('login_page'))

# ── Admin Dashboard ───────────────────────────────────────────────────────────

@app.route('/admin')
@login_required
def admin_dashboard():
    return render_template('admin.html', username=session.get('username'))

# ── Admin: Documents ──────────────────────────────────────────────────────────

@app.route('/admin/upload', methods=['POST'])
@login_required
def upload_document():
    if 'file' not in request.files: return jsonify({'error': 'No file'}), 400
    file    = request.files['file']
    title   = request.form.get('title', '').strip()
    device  = request.form.get('device', '').strip()
    doctype = request.form.get('doc_type', '').strip()
    version = request.form.get('version', '').strip()
    notes   = request.form.get('notes', '').strip()
    if not all([title, device, doctype]): return jsonify({'error': 'Title, device and type required'}), 400
    if not file.filename or not allowed_file(file.filename): return jsonify({'error': 'Please upload a PDF'}), 400
    filename = f"{uuid.uuid4().hex}.pdf"
    file.save(os.path.join(UPLOAD_FOLDER, filename))
    with get_db() as db:
        db.execute("INSERT INTO documents (title,device,doc_type,version,filename,uploaded_by,notes) VALUES (?,?,?,?,?,?,?)",
            (title, device, doctype, version, filename, session.get('username'), notes))
        db.commit()
    return jsonify({'success': True, 'message': f'"{title}" uploaded successfully'})

@app.route('/admin/documents')
@login_required
def admin_list_documents():
    with get_db() as db:
        rows = db.execute("SELECT * FROM documents ORDER BY uploaded_at DESC").fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/admin/documents/<int:doc_id>', methods=['DELETE'])
@login_required
def delete_document(doc_id):
    with get_db() as db:
        doc = db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not doc: return jsonify({'error': 'Not found'}), 404
        fp = os.path.join(UPLOAD_FOLDER, doc['filename'])
        if os.path.exists(fp): os.remove(fp)
        db.execute("DELETE FROM documents WHERE id = ?", (doc_id,)); db.commit()
    return jsonify({'success': True})

# ── Admin: Devices ────────────────────────────────────────────────────────────

@app.route('/admin/devices', methods=['GET'])
@login_required
def admin_list_devices():
    with get_db() as db:
        rows = db.execute("SELECT * FROM devices ORDER BY sort_order, name").fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/admin/devices', methods=['POST'])
@login_required
def create_device():
    data = request.get_json()
    name = data.get('name', '').strip()
    icon = data.get('icon', '📁').strip() or '📁'
    desc = data.get('description', '').strip()
    if not name: return jsonify({'error': 'Device name is required'}), 400
    try:
        with get_db() as db:
            max_order = db.execute("SELECT COALESCE(MAX(sort_order),0) FROM devices").fetchone()[0]
            db.execute("INSERT INTO devices (name,icon,description,sort_order) VALUES (?,?,?,?)",
                (name, icon, desc, max_order + 1)); db.commit()
        return jsonify({'success': True})
    except sqlite3.IntegrityError:
        return jsonify({'error': 'A device with that name already exists'}), 409

@app.route('/admin/devices/<int:device_id>', methods=['PUT'])
@login_required
def update_device(device_id):
    data     = request.get_json()
    new_name = data.get('name', '').strip()
    icon     = data.get('icon', '📁').strip() or '📁'
    desc     = data.get('description', '').strip()
    if not new_name: return jsonify({'error': 'Device name is required'}), 400
    with get_db() as db:
        old = db.execute("SELECT name FROM devices WHERE id = ?", (device_id,)).fetchone()
        if not old: return jsonify({'error': 'Device not found'}), 404
        db.execute("UPDATE documents SET device = ? WHERE device = ?", (new_name, old['name']))
        db.execute("UPDATE devices SET name=?, icon=?, description=? WHERE id=?", (new_name, icon, desc, device_id))
        db.commit()
    return jsonify({'success': True})

@app.route('/admin/devices/<int:device_id>', methods=['DELETE'])
@login_required
def delete_device(device_id):
    with get_db() as db:
        device = db.execute("SELECT * FROM devices WHERE id = ?", (device_id,)).fetchone()
        if not device: return jsonify({'error': 'Device not found'}), 404
        doc_count = db.execute("SELECT COUNT(*) FROM documents WHERE device = ?", (device['name'],)).fetchone()[0]
        if doc_count > 0:
            return jsonify({'error': f'Cannot delete — {doc_count} document(s) use this device. Delete them first.'}), 400
        db.execute("DELETE FROM devices WHERE id = ?", (device_id,)); db.commit()
    return jsonify({'success': True})

@app.route('/admin/devices/reorder', methods=['POST'])
@login_required
def reorder_devices():
    order = request.get_json().get('order', [])
    with get_db() as db:
        for i, device_id in enumerate(order):
            db.execute("UPDATE devices SET sort_order = ? WHERE id = ?", (i + 1, device_id))
        db.commit()
    return jsonify({'success': True})

# ── Admin: Users ──────────────────────────────────────────────────────────────

@app.route('/admin/users', methods=['GET'])
@login_required
def list_users():
    with get_db() as db:
        rows = db.execute("SELECT id, username, role, created FROM users").fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/admin/users', methods=['POST'])
@login_required
def create_user():
    data = request.get_json()
    username = data.get('username','').strip(); password = data.get('password','')
    if not username or not password: return jsonify({'error': 'Username and password required'}), 400
    try:
        with get_db() as db:
            db.execute("INSERT INTO users (username,password) VALUES (?,?)", (username, generate_password_hash(password))); db.commit()
        return jsonify({'success': True})
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Username already exists'}), 409

@app.route('/admin/users/<int:user_id>', methods=['DELETE'])
@login_required
def delete_user(user_id):
    if user_id == session.get('user_id'): return jsonify({'error': "You can't delete yourself"}), 400
    with get_db() as db:
        db.execute("DELETE FROM users WHERE id = ?", (user_id,)); db.commit()
    return jsonify({'success': True})

# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    init_db()
    print("🚀 RelayDocs running at http://localhost:5000")
    print("📁 Admin panel at http://localhost:5000/admin")
    app.run(debug=True, port=5000)
