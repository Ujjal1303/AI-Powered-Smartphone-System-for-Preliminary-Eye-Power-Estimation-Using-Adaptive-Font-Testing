import numpy as np
import pandas as pd
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'models' / 'source'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from config import FEATURE_COLS  # frozen schema
from feature_engineering import compute_latency_slope, compute_far_latency_slope

NEAR_SIZES = [8, 5, 3, 2, 1.5]
FAR_SIZES = [16, 10, 6, 4, 3]
LETTERS_PER_SIZE = 5
TOTAL_LETTERS_PER_DISTANCE = len(NEAR_SIZES) * LETTERS_PER_SIZE  # 25
PASS_LETTERS = 4


def _size_key(size, prefix):
    if prefix == 'near':
        return f'near_rt_{str(size).replace(".", "pt")}mm'
    return f'far_rt_{str(int(size)) if float(size).is_integer() else str(size).replace(".", "pt")}mm'


def _correct_key(size, prefix):
    if prefix == 'near':
        return f'near_correct_{str(size).replace(".", "pt")}mm'
    return f'far_correct_{str(int(size)) if float(size).is_integer() else str(size).replace(".", "pt")}mm'


def _coerce_float(v, field, eye):
    try:
        x = float(v)
    except Exception as e:
        raise ValueError(f'Field {field} for eye {eye} must be numeric.') from e
    if not np.isfinite(x):
        raise ValueError(f'Field {field} for eye {eye} must be finite.')
    return x


def _normalize_correct_values(eye_data, prefix, sizes, eye, correct_format=None):
    """Normalize correct fields to letter counts and pass flags.

    Ambiguity rule: 0/1 values can mean letter counts OR pass flags. Never guess.
    - correct_format='letter_counts_0_5': interpret 0-5 as letter counts.
    - correct_format='binary_pass_flags_0_1': interpret 0/1 as pass flags.
    - No format: accept only unambiguous values (>1 implies letter counts). If all
      values are in {0,1}, reject as ambiguous unless explicit format is provided.
    """
    vals = []
    for s in sizes:
        k = _correct_key(s, prefix)
        vals.append(_coerce_float(eye_data[k], k, eye))
    vmax = max(vals) if vals else 0.0
    all_binary = all(abs(v - round(v)) < 1e-9 and v in (0.0, 1.0) for v in vals)

    fmt = str(correct_format).strip().lower() if correct_format else None
    if fmt == 'letter_counts_0_5':
        semantics = 'letter_counts'
    elif fmt == 'binary_pass_flags_0_1':
        if not all_binary:
            raise ValueError(f'{prefix} correct fields for eye {eye} must be 0/1 when correct_format=binary_pass_flags_0_1.')
        semantics = 'pass_flags'
    elif fmt is None:
        if vmax > 1.0:
            semantics = 'letter_counts'
        elif all_binary:
            raise ValueError(
                f'Ambiguous {prefix} correct-field semantics for eye {eye}: values are all 0/1. '
                'Provide explicit correct_format="letter_counts_0_5" or "binary_pass_flags_0_1".'
            )
        else:
            semantics = 'letter_counts'
    else:
        raise ValueError(f'Unsupported correct_format: {correct_format}')

    counts = []
    pass_flags = []
    for s, raw in zip(sizes, vals):
        k = _correct_key(s, prefix)
        if semantics == 'pass_flags':
            flag = 1.0 if raw >= 0.5 else 0.0
            count = float(LETTERS_PER_SIZE) if flag >= 1.0 else 0.0  # legacy pass-flag surrogate
        else:
            if raw < 0 or raw > LETTERS_PER_SIZE:
                raise ValueError(f'Field {k} for eye {eye} must be between 0 and {LETTERS_PER_SIZE}.')
            count = float(int(round(raw)))
            flag = 1.0 if count >= PASS_LETTERS else 0.0
        counts.append(count)
        pass_flags.append(flag)
    return counts, pass_flags, semantics


def _rt_correct_for_slope(rt_values, correct_counts):
    pts = {}
    for (size, rt), corr in zip(rt_values, correct_counts):
        try:
            rt = float(rt); corr = float(corr)
        except Exception:
            continue
        if np.isfinite(rt) and rt > 0:
            pts[float(size)] = rt
    return pts


def compute_eye_features(eye_data, age, correct_format=None, schema_version=None):
    age = float(age)
    near_rts = []
    for s in NEAR_SIZES:
        rt = _coerce_float(eye_data[_size_key(s, 'near')], _size_key(s, 'near'), 'near')
        if rt <= 0 or rt > 60000:
            raise ValueError(f'near RT for {s}mm out of range')
        near_rts.append(rt)
    far_rts = []
    for s in FAR_SIZES:
        rt = _coerce_float(eye_data[_size_key(s, 'far')], _size_key(s, 'far'), 'far')
        if rt <= 0 or rt > 60000:
            raise ValueError(f'far RT for {s}mm out of range')
        far_rts.append(rt)

    near_counts, near_pass, near_sem = _normalize_correct_values(eye_data, 'near', NEAR_SIZES, 'near', correct_format=correct_format)
    far_counts, far_pass, far_sem = _normalize_correct_values(eye_data, 'far', FAR_SIZES, 'far', correct_format=correct_format)

    near_accuracy = float(np.sum(near_counts) / TOTAL_LETTERS_PER_DISTANCE)
    far_accuracy = float(np.sum(far_counts) / TOTAL_LETTERS_PER_DISTANCE)

    # Training semantics: smallest font size (best acuity) that was passed (>=4/5 letters).
    near_passed = [float(s) for s, c in zip(NEAR_SIZES, near_counts) if c >= PASS_LETTERS]
    if near_passed:
        near_min = min(near_passed)
    else:
        near_any = [float(s) for s, c in zip(NEAR_SIZES, near_counts) if c > 0]
        near_min = min(near_any) if near_any else 10.0  # training fallback when no size passed
    far_passed = [float(s) for s, c in zip(FAR_SIZES, far_counts) if c >= PASS_LETTERS]
    if far_passed:
        far_min = min(far_passed)
    else:
        far_any = [float(s) for s, c in zip(FAR_SIZES, far_counts) if c > 0]
        far_min = min(far_any) if far_any else 20.0  # training fallback when no size passed

    near_response_time = float(np.mean(near_rts)) if near_rts else np.nan
    far_response_time = float(np.mean(far_rts)) if far_rts else np.nan
    latency_slope = compute_latency_slope(_rt_correct_for_slope(list(zip(NEAR_SIZES, near_rts)), near_counts))
    far_latency_slope = compute_far_latency_slope(_rt_correct_for_slope(list(zip(FAR_SIZES, far_rts)), far_counts))
    A_max = float(max(0.0, 25.0 - 0.4 * age))
    cs_factor = float(max(0.60, 1.0 - 0.006 * max(0.0, age - 20.0)))

    row = {
        'near_min_font': float(near_min), 'near_accuracy': near_accuracy, 'near_response_time': near_response_time,
        'latency_slope': float(latency_slope), 'far_min_font': float(far_min), 'far_accuracy': far_accuracy,
        'far_response_time': far_response_time, 'far_latency_slope': float(far_latency_slope), 'age': age,
        'cs_factor': cs_factor, 'A_max': A_max,
    }
    for c in FEATURE_COLS:
        if c not in row:
            raise ValueError(f'Missing derived feature {c}')
    meta = {'near_correct_semantics': near_sem, 'far_correct_semantics': far_sem, 'near_pass_flags': near_pass, 'far_pass_flags': far_pass}
    return row, meta


RAW_PREFIXES = ('near_rt_', 'near_correct_', 'near_blur_', 'far_rt_', 'far_correct_', 'far_blur_')


def extract_raw_measurements(eye_data, meta, prefix):
    raw = {}
    sizes = NEAR_SIZES if prefix == 'near' else FAR_SIZES
    pass_flags = meta[f'{prefix}_pass_flags']
    for k, v in eye_data.items():
        if not (isinstance(k, str) and k.startswith(f'{prefix}_')):
            continue
        if k.startswith(f'{prefix}_correct_'):
            matched = None
            for s, flag in zip(sizes, pass_flags):
                if k == _correct_key(s, prefix):
                    matched = flag
                    break
            raw[k] = float(matched) if matched is not None else v
        elif k.startswith(f'{prefix}_rt_') or k.startswith(f'{prefix}_blur_'):
            raw[k] = v
    return raw


def build_feature_df(participant_id, eyes_payload, age, correct_format=None, schema_version=None):
    rows = []
    for eye, eye_data in eyes_payload.items():
        feat, meta = compute_eye_features(eye_data, age, correct_format=correct_format, schema_version=schema_version)
        feat['participant_id'] = str(participant_id)
        feat['eye'] = eye
        feat.update(extract_raw_measurements(eye_data, meta, 'near'))
        feat.update(extract_raw_measurements(eye_data, meta, 'far'))
        rows.append(feat)
    return pd.DataFrame(rows)
