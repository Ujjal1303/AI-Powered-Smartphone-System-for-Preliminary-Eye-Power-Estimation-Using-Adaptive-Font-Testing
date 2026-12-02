"""
Build combined real participant dataset from individual CSVs + label.xlsx.

Reads:
  - data/raw/label.xlsx          -> participant demographics (age, gender, sphere)
  - data/raw/real_participant/   -> individual eye measurement CSVs

Labels are matched by participant ID *and* eye: right eye uses Sphere OD,
left eye uses Sphere OS. No cross-eye fallback. An eye whose sphere value is
missing is routed to the unlabeled dataset (age/gender retained when known).

Outputs:
  - data/raw/real_participants.csv            -> labeled rows (per-eye sphere present)
  - data/raw/real_participants_unlabeled.csv  -> rows missing per-eye sphere
  - results/build_qc_report.csv               -> one outcome per scanned file

`condition` (source folder) is kept as metadata only; it is not a predictor.

Usage:
    python src/build_real_dataset.py
"""

import os
import re
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import REAL_DATA_RAW_PATH, REAL_DATA_PROCESSED_PATH


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, 'data', 'raw')
LABEL_PATH = os.path.join(RAW_DIR, 'label.xlsx')
REAL_PARTICIPANT_DIR = os.path.join(RAW_DIR, 'real_participant')
OUTPUT_PATH = os.path.join(ROOT, REAL_DATA_RAW_PATH)
UNLABELED_OUTPUT_PATH = os.path.join(RAW_DIR, 'real_participants_unlabeled.csv')
QC_OUTPUT_PATH = os.path.join(ROOT, 'results', 'build_qc_report.csv')


def clean_sphere(val):
    """Convert sphere value to float. Handle 'Normal', encoding issues, NaN."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return np.nan

    s = str(val).strip().lower()

    # Normal variants
    if s in ('normal', 'n', ''):
        return 0.0

    # Fix encoding issues: replace various dash/minus characters with ASCII minus
    s = s.replace('\ufffd', '-')  # replacement char
    s = s.replace('\u2013', '-')  # EN DASH –
    s = s.replace('\u2014', '-')  # EM DASH —
    s = s.replace('\u2212', '-')  # MINUS SIGN −
    s = s.replace('�', '-')

    # Try parsing as float
    try:
        return float(s)
    except ValueError:
        print(f"  WARNING: Could not parse sphere value: '{val}'")
        return np.nan


def clean_gender(val):
    """Normalize gender to Male/Female/Other."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return 'Unknown'
    s = str(val).strip().lower()
    if s in ('male', 'm'):
        return 'Male'
    elif s in ('female', 'f'):
        return 'Female'
    else:
        return 'Other'


def parse_label_xlsx():
    """Parse label.xlsx into a clean participant lookup table."""
    print(f"Reading labels from {LABEL_PATH}")
    df = pd.read_excel(LABEL_PATH)

    # Drop fully empty rows
    df = df.dropna(subset=['Participant ID'])

    # Build lookup
    lookup = {}
    for _, row in df.iterrows():
        pid = int(row['Participant ID'])
        sphere_od = clean_sphere(row.get('Sphere OD (Right Eye)'))
        sphere_os = clean_sphere(row.get('Sphere OS (Left Eye)'))
        age = row.get('Age')
        if isinstance(age, float) and np.isnan(age):
            age = np.nan
        else:
            age = float(age) if age is not None else np.nan

        gender = clean_gender(row.get('Gender'))

        lookup[pid] = {
            'age': age,
            'gender': gender,
            'sphere_od': sphere_od,
            'sphere_os': sphere_os,
        }

    print(f"  Found {len(lookup)} participants in label.xlsx")

    def _is_num(v):
        return isinstance(v, (int, float, np.integer, np.floating)) and not np.isnan(v)

    n_myopia = sum(1 for v in lookup.values()
                   if _is_num(v['sphere_od']) and v['sphere_od'] <= -0.50)
    n_normal = sum(1 for v in lookup.values()
                   if _is_num(v['sphere_od']) and -0.25 <= v['sphere_od'] <= 0.25)
    n_hyperopia = sum(1 for v in lookup.values()
                      if _is_num(v['sphere_od']) and v['sphere_od'] >= 0.50)
    n_other = len(lookup) - n_myopia - n_normal - n_hyperopia
    print(f"  Based on sphere OD: ~{n_myopia} myopia, ~{n_normal} normal, "
          f"~{n_hyperopia} hyperopia, {n_other} borderline/unclear")

    return lookup


def parse_csv_filename(filename):
    """Extract patient number and eye from standardized filename.

    Expected format: p(N)_left/right_condition.csv
    Returns: (patient_num, eye) or (None, None) if it can't parse.
    """
    name = os.path.splitext(filename)[0]  # remove .csv

    # Pattern: p(N)_left or p(N)_right
    m = re.match(r'p\((\d+)\)_(left|right)', name, re.IGNORECASE)
    if m:
        return int(m.group(1)), m.group(2).lower()

    # Fallback: just try to find p(N) and left/right
    m_pid = re.search(r'p\((\d+)\)', name)
    m_eye = re.search(r'(left|right)', name, re.IGNORECASE)
    if m_pid and m_eye:
        return int(m_pid.group(1)), m_eye.group(1).lower()

    return None, None


def eye_sphere(info, eye):
    """Strict per-eye sphere lookup. No OD<->OS fallback.

    Returns np.nan when the participant is unknown or that eye's
    sphere value is missing.
    """
    if info is None:
        return np.nan
    val = info['sphere_od'] if eye == 'right' else info['sphere_os']
    if val is None:
        return np.nan
    return val


def scan_files(lookup, processed_mtime):
    """First pass: recount files before rebuilding (no CSV reads).

    Returns (csv_files, recount) where csv_files is a list of
    (folder, filename, path, is_newer) and recount is a stats dict.
    """
    csv_files = []
    for folder in ['myopia', 'Normal', 'Hyperopia']:
        folder_path = os.path.join(REAL_PARTICIPANT_DIR, folder)
        if not os.path.isdir(folder_path):
            continue
        for f in sorted(os.listdir(folder_path)):
            if f.endswith('.csv'):
                csv_files.append((folder, f, os.path.join(folder_path, f)))

    newer = 0
    unlabeled = 0
    labeled = 0
    for folder, filename, path in csv_files:
        is_newer = os.path.getmtime(path) > processed_mtime
        newer += int(is_newer)
        pid, eye = parse_csv_filename(filename)
        sphere = eye_sphere(lookup.get(pid), eye) if pid is not None else np.nan
        if pid is None or eye is None or np.isnan(sphere):
            unlabeled += 1
        else:
            labeled += 1

    recount = {
        'total': len(csv_files),
        'newer_than_processed': newer,
        'unlabeled': unlabeled,
        'labeled_candidates': labeled,
        'newer_and_unlabeled': 0,
    }
    # overlap: newer AND unlabeled
    for folder, filename, path in csv_files:
        if os.path.getmtime(path) <= processed_mtime:
            continue
        pid, eye = parse_csv_filename(filename)
        sphere = eye_sphere(lookup.get(pid), eye) if pid is not None else np.nan
        if pid is None or eye is None or np.isnan(sphere):
            recount['newer_and_unlabeled'] += 1

    return csv_files, recount


def build_dataset():
    """Main function: combine CSVs with labels into one dataset."""
    # Step 1: Parse label.xlsx
    lookup = parse_label_xlsx()

    processed_mtime = (os.path.getmtime(os.path.join(ROOT, REAL_DATA_PROCESSED_PATH))
                       if os.path.exists(os.path.join(ROOT, REAL_DATA_PROCESSED_PATH))
                       else 0.0)

    # Step 2: Recount files BEFORE rebuilding
    csv_files, recount = scan_files(lookup, processed_mtime)
    print(f"\nFound {recount['total']} CSV files in real_participant/")
    print("\n── Recount (before rebuild) " + "─" * 35)
    print(f"  Total raw files:                          {recount['total']}")
    print(f"  Newer than {REAL_DATA_PROCESSED_PATH}:"
          f" {recount['newer_than_processed']}")
    print(f"  Unlabeled files (no per-eye sphere):      {recount['unlabeled']}")
    print(f"  Overlap (newer AND unlabeled):            {recount['newer_and_unlabeled']}")
    print(f"  Candidate labeled files (estimate 342):    {recount['labeled_candidates']}")
    print("─" * 60)

    # Step 3: Process each CSV — every file gets exactly one QC outcome
    qc_rows = []
    labeled_rows = []
    unlabeled_rows = []

    for folder, filename, path in csv_files:
        is_newer = os.path.getmtime(path) > processed_mtime
        pid, eye = parse_csv_filename(filename)
        base = {
            'folder': folder,
            'filename': filename,
            'participant_id': pid,
            'eye': eye,
            'condition': folder,
            'newer_than_processed': is_newer,
        }

        # ── Quality check: filename ───────────────────────────────────────
        if pid is None or eye is None:
            qc_rows.append({**base, 'outcome': 'failed',
                            'reason': 'unparsable_filename',
                            'age_present': False, 'sphere_present': False})
            continue

        # ── Quality check: read CSV ───────────────────────────────────────
        try:
            df = pd.read_csv(path)
        except Exception as e:
            qc_rows.append({**base, 'outcome': 'failed',
                            'reason': f'read_error: {e}',
                            'age_present': False, 'sphere_present': False})
            continue

        # ── Quality check: row count ──────────────────────────────────────
        if len(df) != 1:
            qc_rows.append({**base, 'outcome': 'failed',
                            'reason': f'row_count={len(df)} (expected 1)',
                            'age_present': False, 'sphere_present': False})
            continue

        info = lookup.get(pid)
        sphere = eye_sphere(info, eye)
        age = info['age'] if info is not None else np.nan
        gender = info['gender'] if info is not None else np.nan

        row = df.iloc[0].to_dict()
        row['participant_id'] = pid          # original ID preserved
        row['eye'] = eye
        row['source_file'] = f'{folder}/{filename}'
        row['age'] = age                     # blank when unknown
        row['gender'] = gender               # blank when unknown
        row['sphere_od'] = info['sphere_od'] if info is not None else np.nan
        row['sphere_os'] = info['sphere_os'] if info is not None else np.nan
        row['condition'] = folder            # metadata only, not a predictor
        row['sphere'] = sphere               # blank when this eye's value missing

        age_present = not (age is None or (isinstance(age, float) and np.isnan(age)))
        sphere_present = not np.isnan(sphere)

        if sphere_present:
            labeled_rows.append(row)
            qc_rows.append({**base, 'outcome': 'labeled', 'reason': '',
                            'age_present': age_present, 'sphere_present': True})
        else:
            # One eye missing its sphere -> this eye goes to the unlabeled
            # dataset; known age/gender/measurements are retained on the row.
            reason = 'eye_sphere_missing' if info is not None else 'no_label_row'
            unlabeled_rows.append(row)
            qc_rows.append({**base, 'outcome': 'unlabeled', 'reason': reason,
                            'age_present': age_present, 'sphere_present': False})

    # Step 4: Reconcile — every scanned file has exactly one outcome
    assert len(qc_rows) == len(csv_files), (
        f"QC reconciliation failed: {len(qc_rows)} outcomes for "
        f"{len(csv_files)} scanned files"
    )
    outcome_counts = pd.Series([r['outcome'] for r in qc_rows]).value_counts().to_dict()
    n_labeled = outcome_counts.get('labeled', 0)
    n_unlabeled = outcome_counts.get('unlabeled', 0)
    n_failed = outcome_counts.get('failed', 0)
    assert n_labeled + n_unlabeled + n_failed == len(csv_files)

    # Step 5: Assemble outputs
    expected_cols = [
        'participant_id', 'eye', 'source_file', 'age', 'gender',
        'sphere_od', 'sphere_os', 'sphere',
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
        'condition',
    ]

    def assemble(rows):
        if not rows:
            return pd.DataFrame(columns=expected_cols)
        out = pd.DataFrame(rows)
        for col in expected_cols:
            if col not in out.columns:
                out[col] = np.nan
        return out[expected_cols]

    labeled_df = assemble(labeled_rows)
    unlabeled_df = assemble(unlabeled_rows)

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    labeled_df.to_csv(OUTPUT_PATH, index=False)
    unlabeled_df.to_csv(UNLABELED_OUTPUT_PATH, index=False)

    os.makedirs(os.path.dirname(QC_OUTPUT_PATH), exist_ok=True)
    qc_df = pd.DataFrame(qc_rows)
    qc_df.to_csv(QC_OUTPUT_PATH, index=False)

    # Summary
    print(f"\n{'='*60}")
    print(f"BUILD COMPLETE")
    print(f"{'='*60}")
    print(f"  Labeled output:   {OUTPUT_PATH} ({len(labeled_df)} rows)")
    print(f"  Unlabeled output: {UNLABELED_OUTPUT_PATH} ({len(unlabeled_df)} rows)")
    print(f"  QC report:        {QC_OUTPUT_PATH} ({len(qc_df)} rows)")

    print(f"\n  QC reconciliation (every scanned file -> one outcome):")
    print(f"    scanned:  {len(csv_files)}")
    print(f"    labeled:  {n_labeled}")
    print(f"    unlabeled:{n_unlabeled}")
    print(f"    failed:   {n_failed}")
    print(f"    check:    {n_labeled + n_unlabeled + n_failed} == {len(csv_files)}  OK")

    if n_failed:
        print(f"\n  Failed files:")
        for r in qc_rows:
            if r['outcome'] == 'failed':
                print(f"    {r['folder']}/{r['filename']}: {r['reason']}")

    if len(labeled_df):
        myopia = labeled_df[labeled_df['sphere'] <= -0.50]
        normal = labeled_df[(labeled_df['sphere'] > -0.50) & (labeled_df['sphere'] < 0.50)]
        hyperopia = labeled_df[labeled_df['sphere'] >= 0.50]
        print(f"\n  Classification of labeled rows (by per-eye sphere):")
        print(f"    Myopia:    {len(myopia)} rows (sphere <= -0.50 D)")
        print(f"    Normal:    {len(normal)} rows (-0.50 to +0.50 D)")
        print(f"    Hyperopia: {len(hyperopia)} rows (sphere >= +0.50 D)")

        ages = labeled_df['age'].dropna()
        if len(ages):
            print(f"\n  Age: {ages.min():.0f} - {ages.max():.0f} years "
                  f"(mean={ages.mean():.1f})")
        spheres = labeled_df['sphere'].dropna()
        print(f"  Sphere: {spheres.min():.2f} to {spheres.max():.2f} D "
              f"(mean={spheres.mean():.2f})")

        print(f"\n  Gender (labeled rows):")
        for g, count in labeled_df['gender'].value_counts().items():
            print(f"    {g}: {count}")

        print(f"\n  Unique participants (labeled): "
              f"{labeled_df['participant_id'].nunique()}")
        print(f"  Unique participants (unlabeled): "
              f"{unlabeled_df['participant_id'].nunique() if len(unlabeled_df) else 0}")

    # Sanity: condition must not have leaked into any predictor column list
    # (FEATURE_COLS is defined in config.py and never includes 'condition').


if __name__ == '__main__':
    build_dataset()
