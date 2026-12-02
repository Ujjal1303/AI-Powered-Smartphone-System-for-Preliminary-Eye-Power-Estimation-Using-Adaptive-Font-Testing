import os, sys, traceback
from pathlib import Path
from flask import Flask, jsonify, request, render_template
from werkzeug.exceptions import BadRequest

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from validation import validate_payload, ValidationError
from app_feature_engineering import build_feature_df
from staging_inference import StagingUV2Service

app = Flask(__name__, template_folder='templates', static_folder='static')
service = None


def get_service():
    global service
    if service is None:
        service = StagingUV2Service()
    return service


@app.get('/')
def index():
    return render_template('index.html', staging=True)


@app.get('/api/health')
def health():
    try:
        svc = get_service()
        h = svc.health()
        return jsonify({'ok': True, **h})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e), 'trace': traceback.format_exc()[-1000:]}), 500


@app.post('/api/predict')
def predict():
    try:
        payload = request.get_json(force=True, silent=False)
    except BadRequest as e:
        return jsonify({'ok': False, 'error': 'Invalid JSON body.', 'detail': str(e)}), 400
    except Exception as e:
        return jsonify({'ok': False, 'error': 'Invalid JSON body.', 'detail': str(e)}), 400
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
    except Exception as e:
        return jsonify({'ok': False, 'error': 'prediction_error', 'detail': str(e), 'trace': traceback.format_exc()[-2000:]}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '5055'))
    app.run(host='127.0.0.1', port=port, debug=False)
