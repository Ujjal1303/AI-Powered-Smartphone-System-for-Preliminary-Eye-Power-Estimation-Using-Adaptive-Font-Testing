import os, hmac, hashlib, secrets, time, json
from pathlib import Path
from functools import wraps
from flask import session, request, jsonify

ROOT = Path(__file__).resolve().parent
USERS_FILE = ROOT / 'staging_users.json'
AUTH_ENABLED = os.environ.get('H8_AUTH_ENABLED', '1') == '1'

def _pbkdf2_hash(password: str, salt: bytes, iterations: int = 200_000) -> str:
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, iterations)
    return dk.hex()

def create_user_record(username: str, password: str, role: str = 'user') -> dict:
    salt = secrets.token_bytes(16)
    return {
        'username': username,
        'role': role,
        'salt_hex': salt.hex(),
        'iterations': 200000,
        'pw_hash': _pbkdf2_hash(password, salt, 200000),
        'created_at': int(time.time())
    }

def ensure_default_user():
    if USERS_FILE.exists():
        return
    # staging-only bootstrap from env; no hardcoded credentials
    user = os.environ.get('H8_BOOTSTRAP_USER')
    pw = os.environ.get('H8_BOOTSTRAP_PASSWORD')
    if not user or not pw:
        # create locked placeholder; tests must set env or create file
        rec = {'users': [], 'bootstrap_required': True}
        USERS_FILE.write_text(json.dumps(rec, indent=2), encoding='utf-8')
        return
    rec = {'users': [create_user_record(user, pw, 'admin')], 'bootstrap_required': False}
    USERS_FILE.write_text(json.dumps(rec, indent=2), encoding='utf-8')

def load_users():
    ensure_default_user()
    return json.loads(USERS_FILE.read_text(encoding='utf-8'))

def verify_user(username: str, password: str):
    data = load_users()
    for u in data.get('users', []):
        if not hmac.compare_digest(u.get('username',''), username):
            continue
        salt = bytes.fromhex(u['salt_hex'])
        it = int(u.get('iterations', 200000))
        expected = u.get('pw_hash','')
        got = _pbkdf2_hash(password, salt, it)
        if hmac.compare_digest(expected, got):
            return {'username': u['username'], 'role': u.get('role','user')}
    return None

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not AUTH_ENABLED:
            return fn(*args, **kwargs)
        u = session.get('user')
        if not u:
            return jsonify({'ok': False, 'error': 'auth_required', 'detail': 'Authentication required.'}), 401
        return fn(*args, **kwargs)
    return wrapper

def issue_csrf():
    tok = secrets.token_urlsafe(32)
    session['csrf'] = tok
    session['csrf_issued'] = int(time.time())
    return tok

def verify_csrf(req):
    header = req.headers.get('X-CSRF-Token','')
    sess = session.get('csrf','')
    return bool(header) and bool(sess) and hmac.compare_digest(header, sess)
