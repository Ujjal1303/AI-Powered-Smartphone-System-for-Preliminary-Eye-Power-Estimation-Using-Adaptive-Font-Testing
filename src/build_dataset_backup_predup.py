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
  id_collision_detail.csv         per-ID block for IDs present in BOTH folders
  eye_level_dataset.csv           1 row per valid eye
  participant_level_dataset.csv   1 row per participant (reference)
  data_summary.md                 counts, power stats, class balance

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
PARTICIPANT_DIR = RAW_DIR / 'real_participant'
OUT_DIR = ROOT / 'data' / 'processed'

FOLDERS = ('myopia', 'Normal', 'Hyperopia')
FILE_RE = re.compile(r'^p\((?P<pid>\d+)\)_(?P<eye>left|right)_(?P<suffix>[a-z0-9_]+)\.csv$',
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
eye_rows: list[dict] = []
participant_rows: list[dict] = []
file_rows: list[dict] = []          # every scanned file, one line each
collision_rows: list[dict] = []     # detail block for IDs in both folders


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


def scan_files():
    entries = []
    for folder in FOLDERS:
        fdir = PARTICIPANT_DIR / folder
        if not fdir.is_dir():
            continue
        for path in sorted(fdir.glob('*.csv')):
            m = FILE_RE.match(path.name)
            if not m:
                entries.append({'folder': folder, 'path': path, 'pid': None,
                                'eye': None, 'suffix': '', 'hash': file_hash(path)})
                continue
            entries.append({
                'folder': folder, 'path': path,
                'pid': m.group('pid'), 'eye': m.group('eye').lower(),
                'suffix': m.group('suffix').lower(),
                'hash': file_hash(path),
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
        file_rows.append({
            'folder': e['folder'],
            'filename': e['path'].name,
            'participant_id': e['pid'],
            'eye': e['eye'],
            'suffix': e['suffix'],
            'content_md5': e['hash'],
            'content_shared_across_ids': int(len(peer_pids) > 0),
            'ids_sharing_content': ';'.join(peer_pids),
            'n_ids_sharing_content': len(peer_pids),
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
                **rec,
            }
            for col in CSV_FEATURE_COLS:
                out[col] = row[col]
            for col in META_COLS:
                out[col] = row[col]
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

    eye_df = pd.DataFrame(eye_rows)
    cols = (['sample_id', 'participant_id', 'eye', 'age', 'gender', 'group_folder',
             'diagnosis', 'sphere', 'abs_power', 'label_class', 'label_bin', 'label',
             'power_raw_value', 'power_parse_action', 'source_file',
             'near_failed_all', 'far_failed_all']
            + CSV_FEATURE_COLS
            + [c for c in META_COLS])
    for c in cols:
        if c not in eye_df.columns:
            eye_df[c] = np.nan
    eye_df = eye_df[cols]
    eye_df.to_csv(OUT_DIR / 'eye_level_dataset.csv', index=False)

    part_df = pd.DataFrame(participant_rows)
    part_df.to_csv(OUT_DIR / 'participant_level_dataset.csv', index=False)

    pd.DataFrame(collision_rows).to_csv(OUT_DIR / 'id_collision_detail.csv',
                                        index=False)
    pd.DataFrame(file_rows).to_csv(OUT_DIR / 'file_inventory.csv', index=False)

    write_reports(audit_df, eye_df, part_df, entries)

    # ---------- console summary --------------------------------------------
    print_funnel(audit_df, eye_df, part_df, entries)


def category_counts(audit_df: pd.DataFrame) -> pd.Series:
    if audit_df.empty:
        return pd.Series(dtype=int)
    return audit_df['category'].value_counts()


def write_reports(audit_df, eye_df, part_df, entries) -> None:
    counts = category_counts(audit_df)
    n_my = int((eye_df['label_class'] == 'myopia').sum())
    n_no = int((eye_df['label_class'] == 'normal').sum())
    n_inc_part = int((part_df['status'] != 'excluded').sum()) if len(part_df) else 0

    failed_split = audit_df[audit_df['category'] == 'feature_failed_all_sizes']
    failed_my = int((failed_split['diagnosis'] == 'myopia').sum())
    failed_no = int((failed_split['diagnosis'] == 'normal').sum())

    md = []
    md.append('# Missing-data audit - VisionScreen Pro real data\n')
    md.append(f'Excel: `{EXCEL_PATH.name}` | CSV files scanned: {len(entries)}')
    md.append('')
    md.append('## Disposition counts (each item has exactly one outcome)\n')
    md.append('| category | count |')
    md.append('|---|---:|')
    for cat, n in counts.items():
        md.append(f'| {cat} | {n} |')
    md.append('')
    md.append('## Kept dataset\n')
    md.append(f'- participants included: **{n_inc_part}** '
              f'(partial: {int((part_df["status"] == "included_partial").sum())})')
    md.append(f'- eye rows: **{len(eye_df)}** '
              f'(myopia {n_my} / normal {n_no})')
    md.append(f'- blank min_font kept as "failed all sizes": **{len(failed_split)}** '
              f'(myopia {failed_my} / normal {failed_no}); truly missing excluded: '
              f'**{int(counts.get("feature_truly_missing", 0))}**')
    md.append('')
    md.append('## Power typo fixes applied (only allowed pattern)\n')
    fixes = audit_df[audit_df['category'] == 'power_fixed']
    if len(fixes):
        md.append('| pid | eye | raw | detail |')
        md.append('|---|---|---|---|')
        for _, r in fixes.iterrows():
            md.append(f"| {r['participant_id']} | {r['eye']} | {r['raw_value']} | "
                      f"{r['detail']} |")
    else:
        md.append('_none_')
    md.append('')
    md.append('## Exact exclusion list\n')
    excl = audit_df[audit_df['action'] == 'excluded']
    md.append('| category | pid | eye | diagnosis | raw power | reason | '
              'other eye | other-eye status |')
    md.append('|---|---|---|---|---|---|---|---|')
    for _, r in excl.iterrows():
        md.append('| ' + ' | '.join(
            str(x).replace('|', '/') for x in
            [r['category'], r['participant_id'], r['eye'], r['diagnosis'],
             r['raw_value'], r['reason'], r['other_eye_power'],
             r['other_eye_status']]) + ' |')
    md.append('')
    md.append('## Ignored duplicate files (kept canonical, nothing dropped silently)\n')
    ign = audit_df[audit_df['action'] == 'ignored']
    md.append('| pid | eye | ignored file | reason |')
    md.append('|---|---|---|---|')
    for _, r in ign.iterrows():
        md.append(f"| {r['participant_id']} | {r['eye']} | {r['location']} | "
                  f"{r['reason']} |")
    md.append('')
    md.append('## IDs present in BOTH myopia/ and Normal/ folders\n')
    md.append('Per-file feature block (near/far accuracy + failed-all flags) is in '
              '`id_collision_detail.csv` (also mirrored below); the '
              '`content_shared_with_ids` column shows which other IDs hold a '
              'byte-identical file.\n')

    # ---- cross-ID content duplication (leakage warning) ----
    h2p: dict[str, set] = {}
    for e in entries:
        if e['pid'] is not None:
            h2p.setdefault(e['hash'], set()).add(e['pid'])
    dup = {h: sorted(p, key=int) for h, p in h2p.items() if len(p) > 1}
    dup_pids = sorted({p for ps in dup.values() for p in ps}, key=int)
    dup_files = sum(1 for e in entries if len(h2p.get(e['hash'], set())) > 1)
    md.append('## Content duplication across participant IDs (leakage risk)\n')
    md.append(f'- **{len(dup)}** distinct file contents are byte-identical under '
              f'**{len(dup_pids)}** different participant IDs '
              f'({dup_files} of {len(entries)} scanned files).')
    md.append('- Identical bytes under different IDs can leak across '
              'participant-grouped CV/holdout folds, so held-out metrics may be '
              '**optimistic**; treat results accordingly.')
    md.append('- Per-file detail: `file_inventory.csv` columns '
              '`content_shared_across_ids`, `ids_sharing_content`, '
              '`n_ids_sharing_content`.')
    if dup:
        md.append('')
        md.append('| content_md5 | ids sharing this content |')
        md.append('|---|---|')
        for h, pids in sorted(dup.items(), key=lambda kv: -len(kv[1])):
            md.append(f"| {h[:12]}... | {', '.join(pids)} |")
    md.append('')
    (OUT_DIR / 'missing_data_report.md').write_text('\n'.join(md), encoding='utf-8')

    # id collision section appended as separate md for convenience
    coll = pd.read_csv(OUT_DIR / 'id_collision_detail.csv')
    col_headers = list(coll.columns)
    lines = ['# ID collision detail (IDs present in both folders)\n',
             'Compare `near_accuracy`/`far_accuracy`/failed flags between the '
             '`myopia` and `Normal` copies: near-identical values suggest a wrongly '
             'copied file; clearly different values suggest two different people '
             're-using an ID.\n',
             '| ' + ' | '.join(col_headers) + ' |',
             '|' + '|'.join(['---'] * len(col_headers)) + '|']
    for _, rr in coll.iterrows():
        lines.append('| ' + ' | '.join(
            '' if pd.isna(v) else str(v).replace('|', '/') for v in rr) + ' |')
    lines.append('')
    (OUT_DIR / 'id_collision_detail.md').write_text('\n'.join(lines), encoding='utf-8')

    # ---- data summary ----
    s = eye_df['sphere']
    summ = [
        '# Data summary - eye-level dataset\n',
        '## Counts\n',
        f'- participants in Excel (rows): reviewed in missing_data_report.csv',
        f'- participants included in dataset: **{n_inc_part}** '
        f'(of {len(part_df)} participant records written)',
        f'- eye rows: **{len(eye_df)}** = myopia {n_my} + normal {n_no}',
        f'- class balance (eye rows): myopia {n_my / max(len(eye_df), 1):.1%} / '
        f'normal {n_no / max(len(eye_df), 1):.1%}',
        '',
        '## Sphere power (D)\n',
        f'- min: {s.min():.2f} | max: {s.max():.2f} | mean: {s.mean():.3f} | '
        f'std: {s.std():.3f} | median: {s.median():.2f}',
        f'- eyes with power 0.0 D: {int((s == 0).sum())}; '
        f'power < 0: {int((s < 0).sum())}',
        f'- myopia range observed: {s[s < 0].min():.2f} to {s[s < 0].max():.2f} D',
        '',
        '## Notes\n',
        '- One row per EYE (`p<id>_right`, `p<id>_left`); each row carries that '
        "eye's own near_*/far_* test features (test was run per eye).",
        '- `group_folder` and `diagnosis` are metadata; never model features.',
        '- Blank min_font + all correct = 0 was encoded as failed-all-sizes: '
        'sentinel 10 mm (near) / 20 mm (far) and near_failed_all/far_failed_all = 1.',
        '- No values were imputed or invented at build time.',
        '- Both eyes of a participant share label source (power) rules but differ '
        'in power; group splits by participant_id are mandatory.',
        '- WARNING: many CSV files are byte-identical under different participant '
        'IDs (see missing_data_report.md, "Content duplication"); identical '
        'content across IDs can leak between group-split folds.',
        '',
    ]
    (OUT_DIR / 'data_summary.md').write_text('\n'.join(summ), encoding='utf-8')


def print_funnel(audit_df, eye_df, part_df, entries) -> None:
    counts = category_counts(audit_df)
    print('=' * 70)
    print('BUILD DATASET - exclusion funnel')
    print('=' * 70)
    order = [
        'excel_missing_id', 'excel_duplicate_id', 'diagnosis_out_of_scope',
        'excel_id_not_numeric', 'excel_age_missing', 'excel_no_csv',
        'diagnosis_folder_mismatch', 'id_both_folders_conflict',
        'id_both_folders_conflict_eye', 'eye_missing_file',
        'file_conflict_different', 'file_unparsed_name', 'csv_invalid',
        'csv_no_excel', 'csv_participant_excluded',
        'power_fixed', 'power_unparseable', 'eye_excluded_power',
        'feature_truly_missing', 'feature_failed_all_sizes',
        'file_identical_ignored', 'excel_age_parsed',
    ]
    for cat in order:
        if cat in counts.index:
            print(f'  {cat:32s} {int(counts[cat]):5d}')
    for cat in counts.index:
        if cat not in order:
            print(f'  {cat:32s} {int(counts[cat]):5d}')
    print('-' * 70)
    print(f'  {"file inventory (scanned)":32s} {len(entries):5d}')
    print(f'  {"participant records written":32s} {len(part_df):5d}')
    print(f'  {"eye rows (dataset)":32s} {len(eye_df):5d}')
    n_my = int((eye_df['label_class'] == 'myopia').sum())
    n_no = int((eye_df['label_class'] == 'normal').sum())
    inc = int((part_df['status'] != 'excluded').sum()) if len(part_df) else 0
    print(f'  {"participants included":32s} {inc:5d}')
    print(f'  {"eye rows myopia":32s} {n_my:5d}')
    print(f'  {"eye rows normal":32s} {n_no:5d}')
    if len(eye_df):
        s = eye_df['sphere']
        print(f'  power: min={s.min():.2f} max={s.max():.2f} mean={s.mean():.3f} D')
    print('=' * 70)
    print(f'Wrote: {OUT_DIR / "missing_data_report.csv"}')
    print(f'Wrote: {OUT_DIR / "missing_data_report.md"}')
    print(f'Wrote: {OUT_DIR / "id_collision_detail.csv"}')
    print(f'Wrote: {OUT_DIR / "eye_level_dataset.csv"} ({len(eye_df)} rows)')
    print(f'Wrote: {OUT_DIR / "participant_level_dataset.csv"}')
    print(f'Wrote: {OUT_DIR / "data_summary.md"}')


if __name__ == '__main__':
    main()
