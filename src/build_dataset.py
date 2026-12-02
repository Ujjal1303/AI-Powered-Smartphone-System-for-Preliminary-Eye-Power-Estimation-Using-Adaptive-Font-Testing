"""
VisionScreen Pro - Real-data audit + eye-level dataset build (myopia/normal).

Inputs (read-only):
  data/raw/Blank Quiz (Responses).xlsx        labels: ID, Sphere OD/OS, diagnosis
  data/raw/real_participant/myopia/*.csv      per-EYE test exports (1 row each)
  data/raw/real_participant/Normal/*.csv
  data/raw/real_participant/Hyperopia/*.csv   (expected empty)

Outputs (data/processed/ only):
  missing_data_report.csv / .md   full audit: every Excel row and every CSV
                                  file gets exactly one disposition
  label_xlsx_diff.csv/.md         every ID/power/diagnosis diff vs label.xlsx (audit only)
  id_collision_detail.csv         per-ID block for IDs present in BOTH folders
  duplication_clusters.csv        cross-ID measurement-hash clusters
  eye_level_dataset.csv           PRIMARY: 1 row per valid eye (cross-ID dup content excluded)
  participant_level_dataset.csv   PRIMARY participant reference
  eye_level_dataset_sensitivity.csv        SENSITIVITY: includes dup-content eyes, cluster-grouped
  participant_level_dataset_sensitivity.csv
  data_summary.md                 counts, power stats, class balance, primary vs sensitivity

Rules (as agreed):
  * IDs: normalized (numeric-like -> canonical string, '02' -> '2').
  * Excel rows with duplicate IDs (213/214/215/242/353) -> both rows excluded.
  * Diagnosis scope: myopia / normal only (hyperopia, both, blank -> excluded).
  * Files: identical variants -> keep canonical (exact _myopia/_normal suffix,
    non-copy, folder matching diagnosis), list the ignored ones.
    Different content for the same (id, eye) -> exclude that eye.
    ID present in both folders with differing content -> exclude the whole ID.
  * Power: 'normal'/'plano'/'nil'/0 -> 0.0 D; numeric parse with unicode minus,
    Bengali digits, comma decimals, trailing D/DS.
    Allowed typo fix ONLY: -450 -> -4.50, -350 -> -3.50 when /100 lands in
    [-8.00, -0.25]; every fix is listed. Nothing else auto-fixed, ever.
  * Valid eye: myopia dx + power in [-8.00, -0.25] -> label myopia
               (any dx)     + power == 0             -> label normal
    Excluded eye: positive power, power < -8.00, power in (-0.25, 0),
               normal dx with negative power, unparseable power,
               truly-missing model measurement.
  * Blank min_font with all correct_* == 0 (and accuracy/RT present) means the
    eye failed every font size: KEEP, encode sentinel 10 mm (near) / 20 mm
    (far) plus near_failed_all / far_failed_all = 1.
  * No imputation, no guessing, no silent drops. Each excluded eye is listed
    with ID, eye, diagnosis, raw power, reason and the other eye's status.

Usage:
    python src/build_dataset.py
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src'))

RAW_DIR = ROOT / 'data' / 'raw'
EXCEL_PATH = RAW_DIR / 'Blank Quiz (Responses).xlsx'
LABEL_XLSX_PATH = RAW_DIR / 'label.xlsx'
PARTICIPANT_DIR = RAW_DIR / 'real_participant'
OUT_DIR = ROOT / 'data' / 'processed'

FOLDERS = ('myopia', 'Normal', 'Hyperopia')
FILE_RE = re.compile(r'^p\((?P<pid>\d+)\)_(?P<eye>left|right)(?:_(?P<suffix>[a-z0-9_]+))?\.csv$',
                     re.IGNORECASE)

ID_COLS = ['participant_id', 'age', 'gender', 'sphere_od', 'sphere_os']
META_COLS = ['distance_order', 'letter_set_near', 'letter_set_far', 'notes']

EXPECTED_CSV_COLS = [
    'participant_id', 'age', 'gender', 'sphere_od', 'sphere_os',
    'distance_order', 'letter_set_near', 'letter_set_far', 'notes',
    'near_accuracy', 'near_response_time_ms', 'near_min_font_mm',
    'near_rt_8mm', 'near_rt_5mm', 'near_rt_3mm', 'near_rt_2mm', 'near_rt_1pt5mm',
    'near_correct_8mm', 'near_correct_5mm', 'near_correct_3mm',
    'near_correct_2mm', 'near_correct_1pt5mm',
    'near_blur_8mm', 'near_blur_5mm', 'near_blur_3mm',
    'near_blur_2mm', 'near_blur_1pt5mm',
    'far_accuracy', 'far_response_time_ms', 'far_min_font_mm',
    'far_rt_16mm', 'far_rt_10mm', 'far_rt_6mm', 'far_rt_4mm', 'far_rt_3mm',
    'far_correct_16mm', 'far_correct_10mm', 'far_correct_6mm',
    'far_correct_4mm', 'far_correct_3mm',
    'far_blur_16mm', 'far_blur_10mm', 'far_blur_6mm',
    'far_blur_4mm', 'far_blur_3mm',
]
CSV_FEATURE_COLS = [c for c in EXPECTED_CSV_COLS
                    if c not in ID_COLS and c not in META_COLS]

NEAR_RT_COLS = ['near_rt_8mm', 'near_rt_5mm', 'near_rt_3mm', 'near_rt_2mm',
                'near_rt_1pt5mm']
FAR_RT_COLS = ['far_rt_16mm', 'far_rt_10mm', 'far_rt_6mm', 'far_rt_4mm',
               'far_rt_3mm']
NEAR_CORRECT_COLS = [c for c in EXPECTED_CSV_COLS if c.startswith('near_correct_')]
FAR_CORRECT_COLS = [c for c in EXPECTED_CSV_COLS if c.startswith('far_correct_')]
REQUIRED_MEASURE_COLS = ['near_accuracy', 'near_response_time_ms',
                         'far_accuracy', 'far_response_time_ms']
SENTINEL = {'near_min_font_mm': 10.0, 'far_min_font_mm': 20.0}

ZERO_TEXT = {'normal', 'nomal', 'no', 'nil', 'plano', 'none', 'zero',
             '0', '00', '0.0', '0.00', '-0', '-0.0'}
BENGALI_DIGITS = {ord(c): str(i) for i, c in enumerate('০১২৩৪৫৬৭৮৯')}
MINUS_CHARS = ['\u2013', '\u2014', '\u2212', '\ufffd']

MYOPIA_MIN, MYOPIA_MAX = -8.00, -0.25

audit_rows: list[dict] = []
eye_rows: list[dict] = []           # PRIMARY
sens_eye_rows: list[dict] = []      # SENSITIVITY (includes dup-content files)
participant_rows: list[dict] = []
sens_participant_rows: list[dict] = []
file_rows: list[dict] = []          # every scanned file, one line each
collision_rows: list[dict] = []     # detail block for IDs in both folders
dup_cluster_rows: list[dict] = []


def add_audit(category: str, *, pid='', eye='', diagnosis='', location='',
              detail='', raw_value='', reason='', action='', other_power='',
              other_diagnosis='', other_status='') -> None:
    audit_rows.append({
        'category': category,
        'participant_id': pid,
        'eye': eye,
        'diagnosis': diagnosis,
        'location': location,
        'detail': detail,
        'raw_value': raw_value,
        'reason': reason,
        'action': action,
        'other_eye_power': other_power,
        'other_eye_diagnosis': other_diagnosis,
        'other_eye_status': other_status,
    })


# --------------------------------------------------------------------------- #
# parsers
# --------------------------------------------------------------------------- #
def norm_pid(value):
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    if isinstance(value, (int, float, np.integer, np.floating)):
        f = float(value)
        return str(int(f)) if f.is_integer() else str(value)
    s = str(value).strip()
    if re.fullmatch(r'\d+(\.0+)?', s):
        return str(int(float(s)))
    return s or None


def map_diagnosis(value) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return 'missing'
    s = str(value).strip().lower()
    if 'myopia' in s and 'hyperopia' in s:
        return 'both'
    if s.startswith('myopia'):
        return 'myopia'
    if 'hyperopia' in s:
        return 'hyperopia'
    if s.startswith('no eye'):
        return 'normal'
    return 'unknown'


def parse_age(value):
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None, 'blank'
    s = str(value).strip()
    if re.fullmatch(r'\d+(\.\d+)?', s):
        return float(s), 'ok'
    m = re.search(r'(\d+(?:\.\d+)?)', s)
    if m:
        return float(m.group(1)), f'parsed_from_text:{s}'
    return None, f'unparseable:{s}'


def parse_power(raw):
    """Return (value | None, action, detail). Never guesses."""
    if raw is None or (isinstance(raw, float) and np.isnan(raw)):
        return None, 'blank', 'cell is empty'
    if isinstance(raw, (int, float, np.integer, np.floating)):
        value = float(raw)
        if value < MYOPIA_MIN and value <= -100:
            fixed = value / 100.0
            if MYOPIA_MIN <= fixed <= MYOPIA_MAX:
                txt = f'{value:g}'
                return fixed, 'fixed_div100', f'{txt} -> {fixed:.2f} D (allowed typo fix)'
        return value, 'numeric_cell', ''
    s = str(raw).strip()
    if s == '':
        return None, 'blank', 'cell is empty'
    if s.lower().rstrip('.') in ZERO_TEXT or s.lower() in ZERO_TEXT:
        return 0.0, 'zero_text', f'"{s}" -> 0.00 D'
    s = s.translate(BENGALI_DIGITS)
    for ch in MINUS_CHARS:
        s = s.replace(ch, '-')
    s = re.sub(r'\s*[dD][sS]?\s*$', '', s.strip())
    s = s.replace(' ', '')
    if re.search(r'[^0-9.\-+]', s):
        return None, 'unparseable_text', f'non-numeric content in "{raw}"'
    if s.count('.') > 1 or s.count('-') > 1 or s in ('', '-', '+', '.'):
        return None, 'unparseable_pattern', f'ambiguous content "{raw}"'
    if not re.fullmatch(r'[+-]?(?:\d+\.?\d*|\.\d+)', s):
        return None, 'unparseable_pattern', f'ambiguous content "{raw}"'
    try:
        value = float(s)
    except ValueError:
        return None, 'unparseable_pattern', f'ambiguous content "{raw}"'
    if value < MYOPIA_MIN and value <= -100:
        fixed = value / 100.0
        if MYOPIA_MIN <= fixed <= MYOPIA_MAX:
            return fixed, 'fixed_div100', f'{s} -> {fixed:.2f} D (allowed typo fix)'
    return value, 'parsed', ''


def validate_eye_power(diagnosis: str, power, action: str):
    """Return (status, label, reason) - status 'valid' or 'excluded'."""
    if power is None:
        return 'excluded', '', f'unparseable power cell ({action})'
    if diagnosis == 'myopia':
        if MYOPIA_MIN <= power <= MYOPIA_MAX:
            return 'valid', 'myopia', ''
        if power == 0.0:
            return 'valid', 'normal', 'power 0.0 D -> normal eye'
        if power > 0:
            return 'excluded', '', f'positive power ({power:+.2f} D) is invalid'
        if power > MYOPIA_MIN:
            return 'excluded', '', (f'power {power:.2f} D between 0 and -0.25 '
                                    f'(invalid range)')
        return 'excluded', '', f'power {power:.2f} D below {MYOPIA_MIN:.2f} D'
    if diagnosis == 'normal':
        if power == 0.0:
            return 'valid', 'normal', ''
        if power < 0:
            return 'excluded', '', (f'dx "No Eye Problem" but eye power '
                                     f'{power:+.2f} D (conflict)')
        return 'excluded', '', f'positive power ({power:+.2f} D) is invalid'
    return 'excluded', '', f'diagnosis {diagnosis} out of scope'


def detect_failed_all(row: pd.Series, prefix: str, correct_cols) -> int | None:
    """1 = failed every font size (keep), None = measurement truly missing."""
    vals = [row[c] for c in correct_cols]
    if any(pd.isna(v) for v in vals):
        return None
    if not all(float(v) == 0 for v in vals):
        return None
    if pd.isna(row[f'{prefix}_accuracy']) or pd.isna(row[f'{prefix}_response_time_ms']):
        return None
    return 1


# --------------------------------------------------------------------------- #
# file scan
# --------------------------------------------------------------------------- #
def file_hash(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def measurement_hash(row: pd.Series) -> str:
    """Hash of 46 measurement columns only; ignores filename/metadata/ID."""
    vals = []
    for c in CSV_FEATURE_COLS:
        v = row[c]
        if pd.isna(v):
            vals.append('<NA>')
        else:
            try:
                fv = float(v)
                vals.append(f"{fv:.6g}")
            except Exception:
                vals.append(str(v).strip())
    return hashlib.md5('|'.join(vals).encode('utf-8')).hexdigest()


def scan_files():
    entries = []
    for folder in FOLDERS:
        fdir = PARTICIPANT_DIR / folder
        if not fdir.is_dir():
            continue
        for path in sorted(fdir.glob('*.csv')):
            fh = file_hash(path)
            row, err = read_one_row(path)
            mh = measurement_hash(row) if row is not None else None
            m = FILE_RE.match(path.name)
            if not m:
                entries.append({'folder': folder, 'path': path, 'pid': None,
                                'eye': None, 'suffix': '', 'hash': fh,
                                'meas_hash': mh, 'read_error': err})
                continue
            entries.append({
                'folder': folder, 'path': path,
                'pid': m.group('pid'), 'eye': m.group('eye').lower(),
                'suffix': (m.group('suffix') or '').lower(),
                'hash': fh, 'meas_hash': mh, 'read_error': err,
            })
    return entries


def pick_canonical(entries, diagnosis: str):
    expected = ('myopia' if diagnosis == 'myopia'
                else 'Normal' if diagnosis == 'normal' else None)

    def score(e):
        s = 0
        if expected and e['folder'] == expected:
            s += 100
        exact = ((diagnosis == 'myopia' and e['suffix'] == 'myopia') or
                 (diagnosis == 'normal' and e['suffix'] == 'normal'))
        if exact:
            s += 10
        if 'copy' not in e['suffix']:
            s += 1
        return s

    return sorted(entries, key=lambda e: (-score(e), e['path'].name))[0]


def read_one_row(path: Path):
    try:
        df = pd.read_csv(path)
    except Exception as exc:                                    # noqa: BLE001
        return None, f'read_error: {exc}'
    if list(df.columns) != EXPECTED_CSV_COLS:
        return None, f'wrong columns ({len(df.columns)} cols, expected {len(EXPECTED_CSV_COLS)})'
    if len(df) != 1:
        return None, f'row count {len(df)} (expected exactly 1)'
    return df.iloc[0], ''




def compare_label_xlsx(xl_main: pd.DataFrame, c_pid, c_od, c_os, c_dx) -> list[dict]:
    """Compare label.xlsx against Blank Quiz (Responses).xlsx; audit only."""
    diffs = []
    if not LABEL_XLSX_PATH.exists():
        diffs.append({'participant_id': '', 'field': 'file', 'blank_quiz': str(EXCEL_PATH.name),
                      'label_xlsx': 'MISSING', 'note': 'label.xlsx not found'})
        return diffs
    lx = pd.read_excel(LABEL_XLSX_PATH, engine='openpyxl')
    col_lookup = {str(c).strip().lower(): c for c in lx.columns}
    def fc(*needles):
        for k, orig in col_lookup.items():
            if all(n in k for n in needles):
                return orig
        return None
    l_pid, l_od, l_os, l_dx = fc('participant','id'), fc('sphere','od'), fc('sphere','os'), fc('vision','problem')
    if not all([l_pid, l_od, l_os, l_dx]):
        diffs.append({'participant_id': '', 'field': 'columns', 'blank_quiz': '', 'label_xlsx': str(lx.columns.tolist()),
                      'note': 'label.xlsx missing expected columns'})
        return diffs
    lx = lx.copy(); lx['_pid'] = lx[l_pid].map(norm_pid); lx['_dx'] = lx[l_dx].map(map_diagnosis)
    main = xl_main.copy(); main['_pid'] = main[c_pid].map(norm_pid); main['_dx'] = main[c_dx].map(map_diagnosis)
    main_by = {}
    for _, r in main.iterrows():
        pid = r['_pid']
        if pid is None: continue
        main_by.setdefault(pid, []).append(r)
    lx_by = {}
    for _, r in lx.iterrows():
        pid = r['_pid']
        if pid is None: continue
        lx_by.setdefault(pid, []).append(r)
    def _pid_sort(x):
        s=str(x)
        return (0,int(s)) if s.lstrip("-").isdigit() else (1,s)
    all_pids = sorted(set(main_by) | set(lx_by), key=_pid_sort)
    for pid in all_pids:
        mrows, lrows = main_by.get(pid, []), lx_by.get(pid, [])
        if not mrows:
            for lr in lrows:
                diffs.append({'participant_id': pid, 'field': 'row_presence', 'blank_quiz': 'absent',
                              'label_xlsx': f"present dx={lr['_dx']} OD={lr[l_od]!r} OS={lr[l_os]!r}",
                              'note': 'ID only in label.xlsx'})
            continue
        if not lrows:
            for mr in mrows:
                diffs.append({'participant_id': pid, 'field': 'row_presence', 'blank_quiz': f"present dx={mr['_dx']} OD={mr[c_od]!r} OS={mr[c_os]!r}",
                              'label_xlsx': 'absent', 'note': 'ID only in Blank Quiz'})
            continue
        # compare first rows and note duplicates
        mr, lr = mrows[0], lrows[0]
        if len(mrows) != len(lrows):
            diffs.append({'participant_id': pid, 'field': 'row_count', 'blank_quiz': len(mrows), 'label_xlsx': len(lrows), 'note': 'duplicate row count differs'})
        for field, mv, lv in [('diagnosis', mr['_dx'], lr['_dx']),
                             ('sphere_od_raw', str(mr[c_od]), str(lr[l_od])),
                             ('sphere_os_raw', str(mr[c_os]), str(lr[l_os]))]:
            if str(mv).strip() != str(lv).strip():
                diffs.append({'participant_id': pid, 'field': field, 'blank_quiz': mv, 'label_xlsx': lv, 'note': 'value differs'})
        mp = {'od': parse_power(mr[c_od])[0], 'os': parse_power(mr[c_os])[0]}
        lp = {'od': parse_power(lr[l_od])[0], 'os': parse_power(lr[l_os])[0]}
        for eye in ('od','os'):
            if mp[eye] != lp[eye]:
                diffs.append({'participant_id': pid, 'field': f'sphere_{eye}_parsed', 'blank_quiz': mp[eye], 'label_xlsx': lp[eye], 'note': 'parsed power differs'})
    return diffs


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # ---------- Excel ----------
    xl = pd.read_excel(EXCEL_PATH, engine='openpyxl')
    col_lookup = {str(c).strip().lower(): c for c in xl.columns}

    def find_col(*needles):
        for key, orig in col_lookup.items():
            if all(n in key for n in needles):
                return orig
        raise KeyError(f'column not found: {needles}')

    c_pid = find_col('participant', 'id')
    c_od = find_col('sphere', 'od')
    c_os = find_col('sphere', 'os')
    c_dx = find_col('vision', 'problem')
    c_age = find_col('age')
    c_gender = find_col('gender')

    xl = xl.copy()
    xl['_pid'] = xl[c_pid].map(norm_pid)
    xl['_dx'] = xl[c_dx].map(map_diagnosis)
    pid_counts = xl['_pid'].value_counts(dropna=True)
    dup_pids = set(pid_counts[pid_counts > 1].index)

    # ---------- files ----------
    entries = scan_files()
    hash_locs: dict[str, list[str]] = {}
    for e in entries:
        if e['pid'] is not None:
            hash_locs.setdefault(e['hash'], []).append(
                f"{e['folder']}/{e['pid']}/{e['eye']}")
    for e in entries:
        self_loc = f"{e['folder']}/{e['pid']}/{e['eye']}"
        peers = [loc for loc in hash_locs.get(e['hash'], [])
                 if loc != self_loc]
        peer_pids = sorted({p.split('/')[1] for p in peers
                            if p.split('/')[1] != e['pid']},
                           key=lambda x: int(x) if x.isdigit() else x)
        e['peer_pids'] = peer_pids

    # Cross-ID measurement-hash clusters (46 measurement columns; ignore filename).
    # Same hash under >1 participant ID => exclude ALL those eye files in PRIMARY.
    meas_locs: dict[str, list[dict]] = {}
    for e in entries:
        if e.get('pid') and e.get('meas_hash'):
            meas_locs.setdefault(e['meas_hash'], []).append(e)
    dup_meas_clusters = {}  # meas_hash -> sorted unique pids
    entry_dup_cluster = {}  # id(entry) -> meas_hash
    for mh, es in meas_locs.items():
        pids = sorted({x['pid'] for x in es}, key=lambda x: int(x) if x.isdigit() else x)
        if len(pids) > 1:
            dup_meas_clusters[mh] = pids
            for x in es:
                entry_dup_cluster[id(x)] = mh

    for e in entries:
        mh = e.get('meas_hash')
        cluster_pids = dup_meas_clusters.get(mh, []) if mh else []
        file_rows.append({
            'folder': e['folder'],
            'filename': e['path'].name,
            'participant_id': e['pid'],
            'eye': e['eye'],
            'suffix': e['suffix'],
            'content_md5': e['hash'],
            'measurement_md5': mh or '',
            'content_shared_across_ids': int(len(e['peer_pids']) > 0),
            'ids_sharing_content': ';'.join(e['peer_pids']),
            'n_ids_sharing_content': len(e['peer_pids']),
            'measurement_shared_across_ids': int(len(cluster_pids) > 1),
            'measurement_cluster_pids': ';'.join(cluster_pids),
            'measurement_cluster_size': len(cluster_pids),
            'read_error': e.get('read_error', ''),
        })
    by_key: dict[tuple, list] = {}
    by_pid: dict[str, list] = {}
    for e in entries:
        if e['pid'] is None:
            add_audit('file_unparsed_name', location=f"{e['folder']}/{e['path'].name}",
                      reason='filename does not match p(N)_(left|right)_suffix.csv',
                      action='excluded')
            continue
        by_key.setdefault((e['pid'], e['eye']), []).append(e)
        by_pid.setdefault(e['pid'], []).append(e)

    pid_folders = {pid: {e['folder'] for e in es} for pid, es in by_pid.items()}
    both_folder_pids = {pid for pid, fs in pid_folders.items() if len(fs) > 1}

    # ---------- pass 1: participant-level Excel checks ----------
    valid_meta = {}      # pid -> dict(dx, age, gender, powers, ...)
    eye_power = {}       # (pid, eye) -> dict(raw, parsed, action, status, label, reason)

    # label.xlsx audit-only diff (never merged/used)
    label_diffs = compare_label_xlsx(xl, c_pid, c_od, c_os, c_dx)
    for d in label_diffs:
        add_audit('label_xlsx_diff', pid=d.get('participant_id',''), location='label.xlsx vs Blank Quiz (Responses).xlsx',
                  detail=str(d.get('note','')), raw_value=str(d.get('label_xlsx','')),
                  reason=f"{d.get('field','')}: blank={d.get('blank_quiz','')!r} label={d.get('label_xlsx','')!r}",
                  action='audit_only')

    for idx, row in xl.iterrows():
        pid = row['_pid']
        loc = f'Excel row {idx + 2}'          # +2 = 1-based + header
        if pid is None:
            add_audit('excel_missing_id', location=loc, reason='Participant ID blank',
                      action='excluded', raw_value='')
            continue
        if pid in dup_pids:
            add_audit('excel_duplicate_id', pid=pid, diagnosis=row['_dx'],
                      location=loc, action='excluded',
                      raw_value=f"OD={row[c_od]!r}, OS={row[c_os]!r}",
                      reason='Participant ID appears more than once with conflicting data',
                      detail=f"age={row[c_age]!r}, gender={row[c_gender]!r}")
            continue
        diagnosis = row['_dx']
        if diagnosis not in ('myopia', 'normal'):
            add_audit('diagnosis_out_of_scope', pid=pid, diagnosis=diagnosis,
                      location=loc, action='excluded',
                      reason=f'diagnosis "{diagnosis}" outside myopia/normal scope')
            continue
        if not pid.isdigit():
            digits = re.sub(r'\D', '', pid)
            hint = ''
            if digits and digits in by_pid:
                hint = (f' -- looks like ID {digits}, which HAS CSV files '
                        f'({len(by_pid[digits])} files); confirm the ID before use')
            add_audit('excel_id_not_numeric', pid=pid, diagnosis=diagnosis,
                      location=loc, action='excluded', raw_value=str(pid),
                      detail=hint,
                      reason='Participant ID is not numeric; cannot match CSV filenames')
            continue
        age, age_action = parse_age(row[c_age])
        if age is None:
            add_audit('excel_age_missing', pid=pid, diagnosis=diagnosis,
                      location=loc, action='excluded', raw_value=str(row[c_age]),
                      reason='age is a model feature and is missing/unparseable')
            continue
        gender_raw = row[c_gender]
        if pd.isna(gender_raw):
            gender = 'Unknown'
        else:
            g = str(gender_raw).strip().lower()
            gender = {'male': 'Male', 'm': 'Male', 'female': 'Female',
                      'f': 'Female'}.get(g, str(gender_raw).strip())
        valid_meta[pid] = {
            'excel_row': loc, 'dx': diagnosis, 'age': age, 'age_action': age_action,
            'gender': gender,
            'od_raw': row[c_od], 'os_raw': row[c_os],
        }
        if age_action != 'ok':
            add_audit('excel_age_parsed', pid=pid, diagnosis=diagnosis,
                      location=loc, action='kept', raw_value=str(row[c_age]),
                      detail=f'age={age:g}', reason=age_action)

    # ---------- pass 2: file availability / conflicts (participant level) ----
    selected: dict[tuple, dict] = {}        # (pid, eye) -> chosen entry (+ignored)
    skipped_pids: dict[str, tuple] = {}     # pid -> (category, reason)

    for pid, meta in valid_meta.items():
        dx = meta['dx']
        if pid not in by_pid:
            add_audit('excel_no_csv', pid=pid, diagnosis=dx,
                      location=meta['excel_row'],
                      reason='no CSV file for this ID in myopia/ or Normal/',
                      action='excluded')
            skipped_pids[pid] = ('excel_no_csv', 'no CSV files')
            continue
        folders = pid_folders[pid]
        if pid in both_folder_pids:
            ok = True
            eye_hashes = {}
            for eye in ('left', 'right'):
                es = [e for e in by_pid[pid] if e['eye'] == eye]
                hs = {e['hash'] for e in es}
                eye_hashes[eye] = (es, hs)
                if len(hs) > 1:
                    ok = False
            if not ok:
                skipped_pids[pid] = ('id_both_folders_conflict',
                                     'ID present in both folders with differing content')
                add_audit('id_both_folders_conflict', pid=pid, diagnosis=dx,
                          location='myopia/ + Normal/',
                          reason='same ID in myopia/ and Normal/ with different content',
                          action='excluded',
                          detail='per-file detail in id_collision_detail.csv')
                for eye in ('left', 'right'):
                    add_audit('id_both_folders_conflict_eye', pid=pid, eye=eye,
                              diagnosis=dx, location='myopia/ + Normal/',
                              reason='excluded with the whole ID (content differs)',
                              action='excluded')
                continue
            # identical across both folders -> keep folder matching diagnosis
            for eye in ('left', 'right'):
                es, _ = eye_hashes[eye]
                chosen = pick_canonical(es, dx)
                selected[(pid, eye)] = chosen
                for e in es:
                    if e is not chosen:
                        add_audit('file_identical_ignored', pid=pid, eye=eye,
                                  diagnosis=dx,
                                  location=f"{e['folder']}/{e['path'].name}",
                                  reason='byte-identical duplicate; canonical file kept',
                                  action='ignored',
                                  detail=f"kept: {chosen['folder']}/{chosen['path'].name}")
            continue
        if len(folders) > 1:
            # unreachable (both_folder covers it), kept for safety
            skipped_pids[pid] = ('diagnosis_folder_mismatch', 'files span both folders')
            continue
        folder = next(iter(folders))
        expected = 'myopia' if dx == 'myopia' else 'Normal'
        if folder != expected:
            skipped_pids[pid] = ('diagnosis_folder_mismatch',
                                 f'diagnosis {dx} but files in {folder}/')
            add_audit('diagnosis_folder_mismatch', pid=pid, diagnosis=dx,
                      location=f'{folder}/', action='excluded',
                      reason=f'diagnosis "{dx}" contradicts folder "{folder}"')
            continue
        for eye in ('left', 'right'):
            es = by_key.get((pid, eye), [])
            if not es:
                add_audit('eye_missing_file', pid=pid, eye=eye, diagnosis=dx,
                          location=f'{folder}/',
                          reason=f'no {eye}-eye CSV for this ID', action='excluded')
                continue
            hashes = {e['hash'] for e in es}
            if len(hashes) > 1:
                add_audit('file_conflict_different', pid=pid, eye=eye, diagnosis=dx,
                          location='; '.join(f"{e['folder']}/{e['path'].name}"
                                             for e in es),
                          reason='variants of the same (id, eye) have DIFFERENT content',
                          action='excluded',
                          detail='excluded for re-collection; not guessed')
                continue
            chosen = pick_canonical(es, dx)
            selected[(pid, eye)] = chosen
            for e in es:
                if e is chosen:
                    continue
                reason = ('typo-suffix variant (_mayo) byte-identical to canonical'
                          if 'mayo' in e['suffix'] else
                          'copy (_copy1) byte-identical to canonical'
                          if 'copy' in e['suffix'] else
                          'byte-identical duplicate; canonical file kept')
                add_audit('file_identical_ignored', pid=pid, eye=eye, diagnosis=dx,
                          location=f"{e['folder']}/{e['path'].name}",
                          reason=reason, action='ignored',
                          detail=f"kept: {chosen['folder']}/{chosen['path'].name}")

    # ---------- pass 2b: disposition of files whose Excel row was excluded ---
    excel_pids = {p for p in xl['_pid'].dropna().unique()}
    pid_cat: dict[str, str] = {}
    for r in audit_rows:
        if r['action'] == 'excluded' and r['participant_id']:
            pid_cat.setdefault(str(r['participant_id']), r['category'])
    for e in entries:
        if e['pid'] is None:
            continue                                    # audited above
        pid = e['pid']
        if pid in valid_meta:
            continue        # Excel-side fate already audited (pass 1/2)
        loc = f"{e['folder']}/{e['path'].name}"
        cat = pid_cat.get(pid, 'excel_row_excluded')
        add_audit('csv_no_excel' if pid not in excel_pids
                  else 'csv_participant_excluded',
                  pid=pid, diagnosis='', location=loc, action='excluded',
                  reason=(f'no Excel row for this ID'
                          if pid not in excel_pids
                          else f'Excel row excluded before file matching ({cat})'))

    # ---------- pass 3: power parsing/validation (both eyes up front) -------
    for pid, meta in valid_meta.items():
        if pid in skipped_pids:
            continue
        for eye, key in (('right', 'od_raw'), ('left', 'os_raw')):
            raw = meta[key]
            value, action, detail = parse_power(raw)
            status, label, reason = validate_eye_power(meta['dx'], value, action)
            eye_power[(pid, eye)] = {
                'raw': raw, 'parsed': value, 'action': action, 'detail': detail,
                'status': status, 'label': label, 'reason': reason,
                'has_file': (pid, eye) in selected,
            }

    # ---------- pass 4: eye-level processing --------------------------------
    for pid, meta in sorted(valid_meta.items(), key=lambda kv: int(kv[0])):
        if pid in skipped_pids:
            continue
        dx = meta['dx']
        powers = {}
        for eye in ('left', 'right'):
            powers[eye] = eye_power.get((pid, eye), {}).get('parsed')

        for eye in ('right', 'left'):
            pinfo = eye_power.get((pid, eye))
            other = 'left' if eye == 'right' else 'right'
            other_info = eye_power.get((pid, other), {})
            other_kw = dict(
                other_power='' if other_info.get('raw') is None else str(other_info.get('raw')),
                other_diagnosis=dx,
                other_status=(f"{other_info.get('status', 'n/a')}"
                              f" ({'valid ' + other_info['label'] if other_info.get('status') == 'valid' else other_info.get('reason', '')})"
                              if other_info else 'n/a'),
            )
            if pinfo is None:
                continue
            loc = f"{selected[(pid, eye)]['folder']}/{selected[(pid, eye)]['path'].name}" \
                if (pid, eye) in selected else f'no file for {eye} eye'

            if pinfo['action'] == 'fixed_div100':
                add_audit('power_fixed', pid=pid, eye=eye, diagnosis=dx,
                          location=loc, action='kept', raw_value=str(pinfo['raw']),
                          detail=pinfo['detail'],
                          reason='allowed typo fix (-450/-350 pattern)', **other_kw)
            elif pinfo['action'] in ('blank', 'unparseable_text', 'unparseable_pattern',
                                     'implausible'):
                add_audit('power_unparseable', pid=pid, eye=eye, diagnosis=dx,
                          location=loc, action='excluded',
                          raw_value=str(pinfo['raw']), detail=pinfo['detail'],
                          reason=pinfo['reason'], **other_kw)
                continue
            elif pinfo['status'] == 'excluded':
                add_audit('eye_excluded_power', pid=pid, eye=eye, diagnosis=dx,
                          location=loc, action='excluded',
                          raw_value=str(pinfo['raw']), reason=pinfo['reason'],
                          **other_kw)
                continue

            if (pid, eye) not in selected:
                continue            # eye_missing_file already audited
            entry = selected[(pid, eye)]
            row, err = read_one_row(entry['path'])
            if row is None:
                add_audit('csv_invalid', pid=pid, eye=eye, diagnosis=dx,
                          location=f"{entry['folder']}/{entry['path'].name}",
                          action='excluded', reason=err, **other_kw)
                continue

            feature_missing = [c for c in REQUIRED_MEASURE_COLS if pd.isna(row[c])]
            for rt_cols in (NEAR_RT_COLS, FAR_RT_COLS):
                n_valid = sum(1 for c in rt_cols
                              if pd.notna(row[c]) and float(row[c]) > 0)
                if n_valid < 2:
                    feature_missing.append(f'<2 valid RT points ({rt_cols[0]}..)')
            if feature_missing:
                add_audit('feature_truly_missing', pid=pid, eye=eye, diagnosis=dx,
                          location=f"{entry['folder']}/{entry['path'].name}",
                          action='excluded',
                          reason='missing model measurement: ' +
                                 ', '.join(feature_missing), **other_kw)
                continue

            near_failed = far_failed = 0
            rec = {'near_failed_all': 0, 'far_failed_all': 0}
            failed_ok = True
            for prefix, correct_cols, key in (('near', NEAR_CORRECT_COLS, 'near_failed_all'),
                                              ('far', FAR_CORRECT_COLS, 'far_failed_all')):
                if pd.isna(row[f'{prefix}_min_font_mm']):
                    flag = detect_failed_all(row, prefix, correct_cols)
                    if flag is None:
                        add_audit('feature_truly_missing', pid=pid, eye=eye,
                                  diagnosis=dx,
                                  location=f"{entry['folder']}/{entry['path'].name}",
                                  action='excluded',
                                  reason=f'{prefix}_min_font_mm blank but not a '
                                         f'"failed all sizes" result '
                                         f'(other measurements also empty/inconsistent)',
                                  **other_kw)
                        failed_ok = False
                        break
                    rec[key] = 1
                    row[f'{prefix}_min_font_mm'] = SENTINEL[f'{prefix}_min_font_mm']
            if not failed_ok:
                continue
            if rec['near_failed_all'] or rec['far_failed_all']:
                add_audit('feature_failed_all_sizes', pid=pid, eye=eye,
                          diagnosis=dx,
                          location=f"{entry['folder']}/{entry['path'].name}",
                          action='kept',
                          detail=f"near_failed_all={rec['near_failed_all']}, "
                                 f"far_failed_all={rec['far_failed_all']}, "
                                 f"sentinel near=10 mm / far=20 mm",
                          reason='all font sizes failed at that distance; kept with sentinel',
                          **other_kw)

            out = {
                'sample_id': f'p{pid}_{eye}',
                'participant_id': pid,
                'eye': eye,
                'age': meta['age'],
                'gender': meta['gender'],
                'group_folder': 'myopia' if entry['folder'] == 'myopia' else 'normal',
                'diagnosis': 'myopia' if dx == 'myopia' else 'normal',
                'sphere': pinfo['parsed'],
                'abs_power': abs(pinfo['parsed']),
                'label_class': pinfo['label'],
                'label_bin': 1 if pinfo['label'] == 'myopia' else 0,
                'label': pinfo['label'],
                'power_raw_value': '' if pinfo['raw'] is None else str(pinfo['raw']),
                'power_parse_action': pinfo['action'],
                'source_file': f"{entry['folder']}/{entry['path'].name}",
                'measurement_md5': entry.get('meas_hash',''),
                'content_cluster_id': entry.get('meas_hash',''),
                'is_duplicate_content': int(id(entry) in entry_dup_cluster),
                **rec,
            }
            for col in CSV_FEATURE_COLS:
                out[col] = row[col]
            for col in META_COLS:
                out[col] = row[col]

            # Sensitivity includes all otherwise-valid eye rows, with cluster id.
            sens_eye_rows.append(dict(out))

            # PRIMARY: exclude all files whose 46-col measurement hash appears under >1 participant ID.
            mh = entry.get('meas_hash')
            if mh and mh in dup_meas_clusters:
                cluster_pids = dup_meas_clusters[mh]
                cluster_meta = []
                for cp in cluster_pids:
                    cm = valid_meta.get(cp, {})
                    cp_info = eye_power.get((cp, eye), {})
                    cluster_meta.append(f"{cp}(dx={cm.get('dx','?')},OD={cm.get('od_raw','?')!r},OS={cm.get('os_raw','?')!r})")
                add_audit('duplicate_content_cross_id_excluded', pid=pid, eye=eye, diagnosis=dx,
                          location=f"{entry['folder']}/{entry['path'].name}",
                          action='excluded_primary',
                          raw_value=str(pinfo['raw']),
                          detail=f'measurement_md5={mh}; cluster_pids={";".join(cluster_pids)}',
                          reason='46-column measurement content identical across different participant IDs; ownership unknown, excluded from PRIMARY for re-collection; included in sensitivity with cluster grouping',
                          **other_kw)
                dup_cluster_rows.append({
                    'measurement_md5': mh,
                    'participant_id': pid,
                    'eye': eye,
                    'diagnosis': dx,
                    'sphere_od_raw': meta.get('od_raw'),
                    'sphere_os_raw': meta.get('os_raw'),
                    'power_this_eye_raw': pinfo['raw'],
                    'power_this_eye_parsed': pinfo['parsed'],
                    'source_file': f"{entry['folder']}/{entry['path'].name}",
                    'cluster_participant_ids': ';'.join(cluster_pids),
                    'cluster_size_participants': len(cluster_pids),
                    'cluster_members': ' | '.join(cluster_meta),
                })
                continue
            eye_rows.append(out)

        # participant-level reference row
        inc = [e for e in ('right', 'left')
               if any(r['participant_id'] == pid and r['eye'] == e for r in eye_rows)]
        all_e = [e for e in ('right', 'left') if (pid, e) in eye_power]
        if inc:
            status = 'included' if len(inc) == 2 else 'included_partial'
            detail = ''
        else:
            status = 'excluded'
            reasons = [eye_power[(pid, e)]['reason'] for e in all_e
                       if (pid, e) in eye_power and eye_power[(pid, e)]['status'] == 'excluded']
            reasons += [f'no {e}-eye file' for e in ('right', 'left')
                        if (pid, e) not in eye_power]
            detail = '; '.join(dict.fromkeys(reasons))
        pr = {
            'participant_id': pid,
            'age': meta['age'],
            'gender': meta['gender'],
            'group_folder': 'myopia' if dx == 'myopia' else 'normal',
            'diagnosis': dx,
            'power_right': eye_power.get((pid, 'right'), {}).get('parsed'),
            'power_left': eye_power.get((pid, 'left'), {}).get('parsed'),
            'label_right': eye_power.get((pid, 'right'), {}).get('label'),
            'label_left': eye_power.get((pid, 'left'), {}).get('label'),
            'eyes_included': len(inc),
            'status': status,
            'exclusion_detail': detail,
        }
        for eye in ('right', 'left'):
            key = (pid, eye)
            src = selected.get(key)
            if src is None:
                for c in ('near_accuracy', 'far_accuracy', 'near_min_font_mm',
                          'far_min_font_mm', 'near_response_time_ms',
                          'far_response_time_ms'):
                    pr[f'{c}_{eye}'] = np.nan
                continue
            r, _ = read_one_row(src['path'])
            if r is None:
                continue
            for c in ('near_accuracy', 'far_accuracy', 'near_min_font_mm',
                      'far_min_font_mm', 'near_response_time_ms',
                      'far_response_time_ms'):
                v = r[c]
                if pd.isna(v) and c.endswith('min_font_mm'):
                    v = SENTINEL[c]
                pr[f'{c}_{eye}'] = v
        participant_rows.append(pr)

    # ---------- id-collision detail block -----------------------------------
    for pid in sorted(both_folder_pids, key=lambda p: int(p)):
        meta = next((m for p, m in valid_meta.items() if p == pid), None)
        dx = meta['dx'] if meta else 'n/a'
        od = meta['od_raw'] if meta else 'n/a'
        os_ = meta['os_raw'] if meta else 'n/a'
        for e in sorted(by_pid[pid], key=lambda x: (x['folder'], x['eye'])):
            r, err = read_one_row(e['path'])
            if r is None:
                collision_rows.append({
                    'participant_id': pid, 'excel_diagnosis': dx,
                    'excel_power_od': od, 'excel_power_os': os_,
                    'folder': e['folder'], 'eye': e['eye'],
                    'filename': e['path'].name, 'content_md5': e['hash'],
                    'near_accuracy': '', 'far_accuracy': '',
                    'near_failed_all': '', 'far_failed_all': '',
                    'read_error': err,
                    'content_shared_with_ids': ';'.join(e.get('peer_pids', [])),
                })
                continue
            near_failed = 0 if pd.notna(r['near_min_font_mm']) else \
                int(detect_failed_all(r, 'near', NEAR_CORRECT_COLS) == 1)
            far_failed = 0 if pd.notna(r['far_min_font_mm']) else \
                int(detect_failed_all(r, 'far', FAR_CORRECT_COLS) == 1)
            collision_rows.append({
                'participant_id': pid, 'excel_diagnosis': dx,
                'excel_power_od': od, 'excel_power_os': os_,
                'folder': e['folder'], 'eye': e['eye'],
                'filename': e['path'].name, 'content_md5': e['hash'],
                'near_accuracy': r['near_accuracy'],
                'far_accuracy': r['far_accuracy'],
                'near_failed_all': near_failed,
                'far_failed_all': far_failed,
                'read_error': '',
                'content_shared_with_ids': ';'.join(e.get('peer_pids', [])),
            })

    # ---------- fill "other eye" columns now that outcomes are known --------
    def outcome_of(pid, eye):
        for r in eye_rows:
            if r['participant_id'] == pid and r['eye'] == eye:
                return f"included (label={r['label_class']}, power={r['sphere']:.2f} D)"
        info = eye_power.get((pid, eye))
        if info is None:
            return 'no power record'
        if info['status'] == 'excluded':
            return f"excluded ({info['reason']})"
        return f"valid ({info.get('label', '?')})"

    for r in audit_rows:
        pid, eye = r['participant_id'], r['eye']
        if not pid or r['other_eye_status'] in ('', 'n/a'):
            continue
        other = 'left' if eye == 'right' else 'right' if eye == 'left' else None
        if other is None:
            continue
        r['other_eye_status'] = outcome_of(pid, other)

    # ---------- write outputs ------------------------------------------------
    audit_df = pd.DataFrame(audit_rows)
    audit_df.to_csv(OUT_DIR / 'missing_data_report.csv', index=False)

    def _write_eye(df_rows, path):
        df = pd.DataFrame(df_rows)
        cols = (['sample_id', 'participant_id', 'eye', 'age', 'gender', 'group_folder',
                 'diagnosis', 'sphere', 'abs_power', 'label_class', 'label_bin', 'label',
                 'power_raw_value', 'power_parse_action', 'source_file',
                 'measurement_md5', 'content_cluster_id', 'is_duplicate_content',
                 'near_failed_all', 'far_failed_all']
                + CSV_FEATURE_COLS
                + [c for c in META_COLS])
        for c in cols:
            if c not in df.columns:
                df[c] = np.nan
        df = df[cols]
        df.to_csv(path, index=False)
        return df

    eye_df = _write_eye(eye_rows, OUT_DIR / 'eye_level_dataset.csv')
    sens_eye_df = _write_eye(sens_eye_rows, OUT_DIR / 'eye_level_dataset_sensitivity.csv')

    def _build_participant_rows(source_eye_rows):
        prows = []
        for pid, meta in sorted(valid_meta.items(), key=lambda kv: int(kv[0]) if str(kv[0]).isdigit() else kv[0]):
            dx = meta['dx']
            inc = [e for e in ('right', 'left')
                   if any(r['participant_id'] == pid and r['eye'] == e for r in source_eye_rows)]
            status = 'included' if len(inc) == 2 else 'included_partial' if inc else 'excluded'
            pr = {
                'participant_id': pid, 'age': meta['age'], 'gender': meta['gender'],
                'group_folder': 'myopia' if dx == 'myopia' else 'normal', 'diagnosis': dx,
                'power_right': eye_power.get((pid, 'right'), {}).get('parsed'),
                'power_left': eye_power.get((pid, 'left'), {}).get('parsed'),
                'label_right': eye_power.get((pid, 'right'), {}).get('label'),
                'label_left': eye_power.get((pid, 'left'), {}).get('label'),
                'eyes_included': len(inc), 'status': status,
            }
            prows.append(pr)
        return pd.DataFrame(prows)

    part_df = _build_participant_rows(eye_rows)
    sens_part_df = _build_participant_rows(sens_eye_rows)
    part_df.to_csv(OUT_DIR / 'participant_level_dataset.csv', index=False)
    sens_part_df.to_csv(OUT_DIR / 'participant_level_dataset_sensitivity.csv', index=False)

    pd.DataFrame(collision_rows).to_csv(OUT_DIR / 'id_collision_detail.csv', index=False)
    pd.DataFrame(file_rows).to_csv(OUT_DIR / 'file_inventory.csv', index=False)
    pd.DataFrame(dup_cluster_rows).drop_duplicates().to_csv(OUT_DIR / 'duplication_clusters.csv', index=False)
    pd.DataFrame(label_diffs).to_csv(OUT_DIR / 'label_xlsx_diff.csv', index=False)

    write_reports(audit_df, eye_df, part_df, sens_eye_df, sens_part_df, entries, label_diffs, dup_meas_clusters)
    print_funnel(audit_df, eye_df, part_df, sens_eye_df, sens_part_df, entries, dup_meas_clusters)


def category_counts(audit_df: pd.DataFrame) -> pd.Series:
    if audit_df.empty:
        return pd.Series(dtype=int)
    return audit_df['category'].value_counts()


def _dup_stats(dup_meas_clusters, entries):
    dup_files = [e for e in entries if e.get('meas_hash') and e.get('meas_hash') in dup_meas_clusters]
    affected_pids = sorted({e['pid'] for e in dup_files if e.get('pid')}, key=lambda x: int(x) if str(x).isdigit() else str(x))
    clusters = list(dup_meas_clusters.values())
    return {
        'n_dup_files': len(dup_files),
        'n_clusters': len(clusters),
        'max_cluster_size': max((len(c) for c in clusters), default=0),
        'n_affected_participants': len(affected_pids),
        'affected_pids': affected_pids,
    }


def write_reports(audit_df, eye_df, part_df, sens_eye_df, sens_part_df, entries, label_diffs, dup_meas_clusters) -> None:
    counts = category_counts(audit_df)
    n_my = int((eye_df['label_class'] == 'myopia').sum()) if len(eye_df) else 0
    n_no = int((eye_df['label_class'] == 'normal').sum()) if len(eye_df) else 0
    n_inc_part = int((part_df['status'] != 'excluded').sum()) if len(part_df) else 0
    s_my = int((sens_eye_df['label_class'] == 'myopia').sum()) if len(sens_eye_df) else 0
    s_no = int((sens_eye_df['label_class'] == 'normal').sum()) if len(sens_eye_df) else 0
    s_inc_part = int((sens_part_df['status'] != 'excluded').sum()) if len(sens_part_df) else 0
    ds = _dup_stats(dup_meas_clusters, entries)

    failed_split = audit_df[audit_df['category'] == 'feature_failed_all_sizes']
    failed_my = int((failed_split['diagnosis'] == 'myopia').sum())
    failed_no = int((failed_split['diagnosis'] == 'normal').sum())

    md = []
    md.append('# Missing-data audit - VisionScreen Pro real data\n')
    md.append(f'Excel source (authoritative): `{EXCEL_PATH.name}` | label.xlsx compared audit-only: `{LABEL_XLSX_PATH.name}`')
    md.append(f'CSV files scanned: {len(entries)}')
    md.append('')
    md.append('## Disposition counts (each item has exactly one outcome)\n')
    md.append('| category | count |')
    md.append('|---|---:|')
    for cat, n in counts.items():
        md.append(f'| {cat} | {n} |')
    md.append('')

    md.append('## PRIMARY vs SENSITIVITY (dup-content handling)\n')
    md.append('- PRIMARY: 46-col measurement hash appearing under >1 participant ID => exclude ALL those eye files (none kept); list for re-collection.')
    md.append('- SENSITIVITY: include those files but group-split by content-hash cluster (all participants sharing hash stay in same fold). Label clearly as sensitivity.')
    md.append('')
    md.append('| metric | PRIMARY | SENSITIVITY (includes dup-content, cluster-grouped) |')
    md.append('|---|---:|---:|')
    md.append(f'| participants included | {n_inc_part} | {s_inc_part} |')
    md.append(f'| eye rows | {len(eye_df)} | {len(sens_eye_df)} |')
    md.append(f'| myopia eyes | {n_my} | {s_my} |')
    md.append(f'| normal eyes | {n_no} | {s_no} |')
    md.append(f'| duplicate-content files | {ds["n_dup_files"]} | {ds["n_dup_files"]} (included) |')
    md.append(f'| duplicate-content clusters | {ds["n_clusters"]} | {ds["n_clusters"]} |')
    md.append(f'| largest cluster size (participants) | {ds["max_cluster_size"]} | {ds["max_cluster_size"]} |')
    md.append(f'| participants affected by dup-content | {ds["n_affected_participants"]} | {ds["n_affected_participants"]} |')
    md.append('')
    if n_inc_part < 150:
        md.append(f'**WARNING: PRIMARY has <150 participants ({n_inc_part}).** Still run; report CV std plainly; do not hide.\n')
    if n_inc_part < 100:
        md.append(f'**WARNING: PRIMARY has <100 participants ({n_inc_part}) - training requires confirmation before running.**\n')
    min_class = min(n_my, n_no)
    if min_class < 30:
        md.append(f'**WARNING: PRIMARY minority class has <30 eyes ({min_class}) - training requires confirmation before running.**\n')

    md.append('## Kept dataset (PRIMARY)\n')
    md.append(f'- participants included: **{n_inc_part}** (partial: {int((part_df["status"] == "included_partial").sum()) if len(part_df) else 0})')
    md.append(f'- eye rows: **{len(eye_df)}** (myopia {n_my} / normal {n_no})')
    md.append(f'- blank min_font kept as "failed all sizes": **{len(failed_split)}** (myopia {failed_my} / normal {failed_no}); truly missing excluded: **{int(counts.get("feature_truly_missing", 0))}**')
    md.append('')

    md.append('## label.xlsx comparison (audit only; never merged/used)\n')
    md.append(f'Total differences: **{len(label_diffs)}**. See `label_xlsx_diff.csv`.\n')
    if label_diffs:
        md.append('| participant_id | field | Blank Quiz | label.xlsx | note |')
        md.append('|---|---|---|---|---|')
        for d in label_diffs[:300]:
            md.append(f"| {d.get('participant_id','')} | {d.get('field','')} | {str(d.get('blank_quiz','')).replace('|','/')} | {str(d.get('label_xlsx','')).replace('|','/')} | {str(d.get('note','')).replace('|','/')} |")
        if len(label_diffs) > 300:
            md.append(f'| ... | ... | ... | ... | {len(label_diffs)-300} more rows in CSV |')
    md.append('')

    md.append('## Duplicate-content clusters excluded from PRIMARY (re-collection needed)\n')
    md.append('Same 46-column measurement hash under different participant IDs: excluded from PRIMARY, included in sensitivity cluster-grouped. See `duplication_clusters.csv`.\n')
    if dup_meas_clusters:
        md.append('| measurement_md5 | participant IDs | cluster size |')
        md.append('|---|---|---:|')
        for mh, pids in sorted(dup_meas_clusters.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            md.append(f"| {mh[:12]}... | {', '.join(pids)} | {len(pids)} |")
    else:
        md.append('_none_')
    md.append('')

    md.append('## Power typo fixes applied (only allowed pattern)\n')
    fixes = audit_df[audit_df['category'] == 'power_fixed']
    if len(fixes):
        md.append('| pid | eye | raw | detail |')
        md.append('|---|---|---|---|')
        for _, r in fixes.iterrows():
            md.append(f"| {r['participant_id']} | {r['eye']} | {r['raw_value']} | {r['detail']} |")
    else:
        md.append('_none_')
    md.append('')

    md.append('## Exact exclusion list (PRIMARY)\n')
    excl = audit_df[audit_df['action'].astype(str).str.contains('excluded', na=False)]
    md.append('| category | pid | eye | diagnosis | raw power | reason | other eye | other-eye status |')
    md.append('|---|---|---|---|---|---|---|---|')
    for _, r in excl.iterrows():
        md.append('| ' + ' | '.join(str(x).replace('|', '/') for x in [r['category'], r['participant_id'], r['eye'], r['diagnosis'], r['raw_value'], r['reason'], r['other_eye_power'], r['other_eye_status']]) + ' |')
    md.append('')

    md.append('## Ignored duplicate files (kept canonical, nothing dropped silently)\n')
    ign = audit_df[audit_df['action'] == 'ignored']
    md.append('| pid | eye | ignored file | reason |')
    md.append('|---|---|---|---|')
    for _, r in ign.iterrows():
        md.append(f"| {r['participant_id']} | {r['eye']} | {r['location']} | {r['reason']} |")
    md.append('')

    md.append('## IDs present in BOTH myopia/ and Normal/ folders\n')
    md.append('See `id_collision_detail.csv`.\n')

    md.append('## Recollection list\n')
    recollect = audit_df[audit_df['category'].isin([
        'duplicate_content_cross_id_excluded','id_both_folders_conflict','id_both_folders_conflict_eye',
        'file_conflict_different','csv_invalid','feature_truly_missing','excel_no_csv','power_unparseable',
        'eye_excluded_power','excel_id_not_numeric','csv_no_excel','csv_participant_excluded'
    ]) & audit_df['action'].astype(str).str.contains('excluded', na=False)]
    if len(recollect):
        md.append('| participant_id | eye | category | location | reason | detail |')
        md.append('|---|---|---|---|---|---|')
        for _, r in recollect.iterrows():
            md.append('| ' + ' | '.join(str(x).replace('|','/') for x in [r['participant_id'],r['eye'],r['category'],r['location'],r['reason'],r['detail']]) + ' |')
    else:
        md.append('_none_')
    md.append('')
    (OUT_DIR / 'missing_data_report.md').write_text('\n'.join(md), encoding='utf-8')

    coll = pd.read_csv(OUT_DIR / 'id_collision_detail.csv') if (OUT_DIR / 'id_collision_detail.csv').exists() else pd.DataFrame()
    lines = ['# ID collision detail (IDs present in both folders)\n']
    if len(coll):
        col_headers = list(coll.columns)
        lines += ['| ' + ' | '.join(col_headers) + ' |', '|' + '|'.join(['---'] * len(col_headers)) + '|']
        for _, rr in coll.iterrows():
            lines.append('| ' + ' | '.join('' if pd.isna(v) else str(v).replace('|', '/') for v in rr) + ' |')
    else:
        lines.append('_none_')
    (OUT_DIR / 'id_collision_detail.md').write_text('\n'.join(lines), encoding='utf-8')

    s = eye_df['sphere'] if len(eye_df) else pd.Series(dtype=float)
    ss = sens_eye_df['sphere'] if len(sens_eye_df) else pd.Series(dtype=float)
    summ = [
        '# Data summary - eye-level dataset\n',
        '## Primary vs sensitivity\n',
        f'- duplicate-content files: {ds["n_dup_files"]}, clusters: {ds["n_clusters"]}, largest cluster: {ds["max_cluster_size"]}, affected participants: {ds["n_affected_participants"]}',
        f'- PRIMARY included participants: {n_inc_part}, eyes: {len(eye_df)} (myopia {n_my} / normal {n_no})',
        f'- SENSITIVITY included participants: {s_inc_part}, eyes: {len(sens_eye_df)} (myopia {s_my} / normal {s_no})',
        '',
        '## PRIMARY sphere power (D)\n',
        f'- min: {s.min():.2f} | max: {s.max():.2f} | mean: {s.mean():.3f} | std: {s.std():.3f} | median: {s.median():.2f}' if len(s) else '- no rows',
        '',
        '## SENSITIVITY sphere power (D)\n',
        f'- min: {ss.min():.2f} | max: {ss.max():.2f} | mean: {ss.mean():.3f} | std: {ss.std():.3f} | median: {ss.median():.2f}' if len(ss) else '- no rows',
        '',
        '## Notes\n',
        '- One row per EYE (`p<id>_right`, `p<id>_left`); each row carries that eye\'s own near_*/far_* test features.',
        '- `group_folder` and `diagnosis` are metadata; never model features.',
        '- Blank min_font + all correct = 0 encoded as failed-all-sizes: sentinel 10 mm near / 20 mm far and near_failed_all/far_failed_all = 1.',
        '- PRIMARY excludes all cross-ID duplicate 46-col measurement-content files (copy/unknown ownership); sensitivity includes them but cluster-grouped splits.',
        '- No imputation/invention at build time; diagnosis from Blank Quiz (Responses).xlsx only; label.xlsx audit-only.',
    ]
    (OUT_DIR / 'data_summary.md').write_text('\n'.join(summ), encoding='utf-8')


def print_funnel(audit_df, eye_df, part_df, sens_eye_df, sens_part_df, entries, dup_meas_clusters) -> None:
    counts = category_counts(audit_df)
    ds = _dup_stats(dup_meas_clusters, entries)
    print('=' * 70)
    print('BUILD DATASET - exclusion funnel')
    print('=' * 70)
    order = ['excel_missing_id','excel_duplicate_id','diagnosis_out_of_scope','excel_id_not_numeric','excel_age_missing','excel_no_csv','diagnosis_folder_mismatch','id_both_folders_conflict','id_both_folders_conflict_eye','eye_missing_file','file_conflict_different','file_unparsed_name','csv_invalid','csv_no_excel','csv_participant_excluded','power_fixed','power_unparseable','eye_excluded_power','feature_truly_missing','feature_failed_all_sizes','duplicate_content_cross_id_excluded','file_identical_ignored','excel_age_parsed','label_xlsx_diff']
    for cat in order:
        if cat in counts.index:
            print(f'  {cat:36s} {int(counts[cat]):5d}')
    for cat in counts.index:
        if cat not in order:
            print(f'  {cat:36s} {int(counts[cat]):5d}')
    print('-' * 70)
    n_my = int((eye_df['label_class'] == 'myopia').sum()) if len(eye_df) else 0
    n_no = int((eye_df['label_class'] == 'normal').sum()) if len(eye_df) else 0
    inc = int((part_df['status'] != 'excluded').sum()) if len(part_df) else 0
    s_my = int((sens_eye_df['label_class'] == 'myopia').sum()) if len(sens_eye_df) else 0
    s_no = int((sens_eye_df['label_class'] == 'normal').sum()) if len(sens_eye_df) else 0
    s_inc = int((sens_part_df['status'] != 'excluded').sum()) if len(sens_part_df) else 0
    print(f'  {"file inventory (scanned)":36s} {len(entries):5d}')
    print(f'  {"dup-content files":36s} {ds["n_dup_files"]:5d}')
    print(f'  {"dup-content clusters":36s} {ds["n_clusters"]:5d}')
    print(f'  {"largest cluster (participants)":36s} {ds["max_cluster_size"]:5d}')
    print(f'  {"affected participants":36s} {ds["n_affected_participants"]:5d}')
    print('-' * 70)
    print(f'  {"PRIMARY participants included":36s} {inc:5d}')
    print(f'  {"PRIMARY eye rows":36s} {len(eye_df):5d}')
    print(f'  {"PRIMARY myopia eyes":36s} {n_my:5d}')
    print(f'  {"PRIMARY normal eyes":36s} {n_no:5d}')
    if len(eye_df):
        s = eye_df['sphere']
        print(f'  PRIMARY power: min={s.min():.2f} max={s.max():.2f} mean={s.mean():.3f} D')
    print('-' * 70)
    print(f'  {"SENSITIVITY participants included":36s} {s_inc:5d}')
    print(f'  {"SENSITIVITY eye rows":36s} {len(sens_eye_df):5d}')
    print(f'  {"SENSITIVITY myopia eyes":36s} {s_my:5d}')
    print(f'  {"SENSITIVITY normal eyes":36s} {s_no:5d}')
    if len(sens_eye_df):
        ss = sens_eye_df['sphere']
        print(f'  SENSITIVITY power: min={ss.min():.2f} max={ss.max():.2f} mean={ss.mean():.3f} D')
    print('=' * 70)
    for name in ['missing_data_report.csv','missing_data_report.md','label_xlsx_diff.csv','id_collision_detail.csv','id_collision_detail.md','duplication_clusters.csv','file_inventory.csv','eye_level_dataset.csv','eye_level_dataset_sensitivity.csv','participant_level_dataset.csv','participant_level_dataset_sensitivity.csv','data_summary.md']:
        print(f'Wrote: {OUT_DIR / name}')


if __name__ == '__main__':
    main()
