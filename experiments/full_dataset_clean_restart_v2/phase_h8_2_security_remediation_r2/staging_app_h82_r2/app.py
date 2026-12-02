import os, sys, traceback, json, logging
from pathlib import Path
from datetime import timedelta
from flask import Flask, jsonify, request, render_template, session, abort
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from validation import validate_payload, ValidationError
from app_feature_engineering import build_feature_df
from staging_inference import StagingUV2Service
from security_auth import login_required, verify_user, issue_csrf, verify_csrf, ensure_default_user, AUTH_ENABLED
from rate_limit import SimpleRateLimiter

SEC_CFG = json.loads((ROOT/'security_config.json').read_text(encoding='utf-8'))

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SECRET_KEY'] = os.environ.get('H8_SECRET_KEY', os.urandom(32))
app.config['SESSION_COOKIE_HTTPONLY'] = SEC_CFG.get('session_cookie_httponly', True)
app.config['SESSION_COOKIE_SAMESITE'] = SEC_CFG.get('session_cookie_samesite', 'Strict')
app.config['SESSION_COOKIE_SECURE'] = SEC_CFG.get('session_cookie_secure', True) and os.environ.get('H8_ALLOW_INSECURE_COOKIES','0') != '1'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=int(SEC_CFG.get('session_lifetime_minutes',30)))
app.config['MAX_CONTENT_LENGTH'] = int(SEC_CFG.get('max_request_bytes', 65536))

limiter = SimpleRateLimiter(per_minute=int(SEC_CFG.get('rate_limit_per_minute',30)))
service = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('h8_staging')
logger.setLevel(logging.INFO)


def get_service():
    global service
    if service is None:
        service = StagingUV2Service()
    return service

def client_key():
    return request.headers.get('X-Forwarded-For', request.remote_addr or 'unknown')

def origin_allowed():
    origin = request.headers.get('Origin')
    if not origin:
        return True
    allowed = set(SEC_CFG.get('allowed_origins', []))
    return origin in allowed

@app.before_request
def security_checks():
    # HTTPS enforcement for production-like config
    if SEC_CFG.get('https_enforced', True) and os.environ.get('H8_ALLOW_INSECURE_TRANSPORT','0') != '1':
        if not request.is_secure and request.headers.get('X-Forwarded-Proto','http') != 'https':
            # allow local test override
            if os.environ.get('H8_TEST_MODE','0') != '1':
                return jsonify({'ok': False, 'error':'https_required'}), 403
    if not origin_allowed():
        return jsonify({'ok': False, 'error':'origin_not_allowed'}), 403
    if request.endpoint in ('predict','login','logout'):
        if not limiter.allow(client_key()+':'+request.endpoint):
            return jsonify({'ok': False, 'error':'rate_limited'}), 429

@app.after_request
def security_headers(resp):
    resp.headers['X-Content-Type-Options'] = 'nosniff'
    resp.headers['X-Frame-Options'] = 'DENY'
    resp.headers['Referrer-Policy'] = 'no-referrer'
    resp.headers['Cache-Control'] = 'no-store'
    resp.headers['Content-Security-Policy'] = "default-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'"
    origin = request.headers.get('Origin')
    if origin and origin in SEC_CFG.get('allowed_origins', []):
        resp.headers['Access-Control-Allow-Origin'] = origin
        resp.headers['Vary'] = 'Origin'
        resp.headers['Access-Control-Allow-Headers'] = 'Content-Type, X-CSRF-Token'
        resp.headers['Access-Control-Allow-Methods'] = 'GET,POST,OPTIONS'
    return resp

@app.route('/api/login', methods=['POST'])
def login():
    ensure_default_user()
    try:
        payload = request.get_json(force=True, silent=False)
    except Exception:
        return jsonify({'ok': False, 'error':'invalid_json'}), 400
    username = str((payload or {}).get('username','')).strip()
    password = str((payload or {}).get('password',''))
    if not username or not password:
        return jsonify({'ok': False, 'error':'validation_error', 'detail':'username and password required'}), 400
    u = verify_user(username, password)
    if not u:
        return jsonify({'ok': False, 'error':'invalid_credentials'}), 401
    session.clear()
    session.permanent = True
    session['user'] = u
    csrf = issue_csrf()
    logger.info('login success user=%s', u['username'])
    return jsonify({'ok': True, 'user': {'username': u['username'], 'role': u['role']}, 'csrf_token': csrf})

@app.route('/api/logout', methods=['POST'])
@login_required
def logout():
    session.clear()
    return jsonify({'ok': True})

@app.get('/api/session')
def session_info():
    u = session.get('user')
    if not u:
        return jsonify({'ok': True, 'authenticated': False})
    return jsonify({'ok': True, 'authenticated': True, 'user': u, 'csrf_token': session.get('csrf')})

@app.get('/')
def index():
    return render_template('index.html', staging=True)

@app.get('/api/health')
def health():
    try:
        svc = get_service()
        h = svc.health()
        # no secrets, no traces
        return jsonify({'ok': True, **h, 'auth_enabled': AUTH_ENABLED})
    except Exception:
        return jsonify({'ok': False, 'error':'health_error'}), 500

@app.post('/api/predict')
@login_required
def predict():
    if SEC_CFG.get('csrf_enabled', True) and not verify_csrf(request):
        return jsonify({'ok': False, 'error':'csrf_failed'}), 403
    try:
        payload = request.get_json(force=True, silent=False)
    except (BadRequest, RequestEntityTooLarge):
        return jsonify({'ok': False, 'error': 'invalid_json'}), 400
    except Exception:
        return jsonify({'ok': False, 'error': 'invalid_json'}), 400
    try:
        clean = validate_payload(payload)
        feat_df = build_feature_df(clean['participant_id'], clean['eyes'], clean['age'],
                                   correct_format=clean.get('correct_format'),
                                   schema_version=clean.get('schema_version'))
        svc = get_service()
        backend = (payload or {}).get('backend', 'phase3_existing')
        out = svc.predict(feat_df, backend=backend)
        out['input_meta'] = {'correct_format': clean.get('correct_format'), 'schema_version': clean.get('schema_version'), 'backend_requested': backend}
        return jsonify({'ok': True, **out})
    except ValidationError as e:
        return jsonify({'ok': False, 'error': 'validation_error', 'detail': str(e)}), 400
    except Exception:
        logger.exception('prediction_error')
        return jsonify({'ok': False, 'error': 'prediction_error'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '5058'))
    debug = os.environ.get('H8_DEBUG','0') == '1'
    app.run(host='127.0.0.1', port=port, debug=debug)
