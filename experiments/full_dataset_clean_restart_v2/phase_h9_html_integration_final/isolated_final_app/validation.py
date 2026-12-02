import math
from typing import Any, Dict, List

REQUIRED_EYE_FIELDS = [
    'near_rt_8mm','near_rt_5mm','near_rt_3mm','near_rt_2mm','near_rt_1pt5mm',
    'near_correct_8mm','near_correct_5mm','near_correct_3mm','near_correct_2mm','near_correct_1pt5mm',
    'far_rt_16mm','far_rt_10mm','far_rt_6mm','far_rt_4mm','far_rt_3mm',
    'far_correct_16mm','far_correct_10mm','far_correct_6mm','far_correct_4mm','far_correct_3mm'
]
OPTIONAL_BLUR_FIELDS = [
    'near_blur_8mm','near_blur_5mm','near_blur_3mm','near_blur_2mm','near_blur_1pt5mm',
    'far_blur_16mm','far_blur_10mm','far_blur_6mm','far_blur_4mm','far_blur_3mm'
]

class ValidationError(ValueError):
    pass


def _is_number(x):
    return isinstance(x, (int,float)) and not isinstance(x,bool) and math.isfinite(float(x))


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValidationError('Payload must be a JSON object.')
    participant_id = str(payload.get('participant_id','')).strip()
    if not participant_id:
        raise ValidationError('participant_id is required.')
    age = payload.get('age')
    if not _is_number(age):
        raise ValidationError('age must be a finite number.')
    age = float(age)
    if age < 5 or age > 120:
        raise ValidationError('age must be between 5 and 120.')
    eyes = payload.get('eyes')
    if not isinstance(eyes, dict) or not eyes:
        raise ValidationError('eyes object with at least one eye (OD/OS) is required.')
    clean_eyes={}
    for eye_key, eye_data in eyes.items():
        eye = str(eye_key).lower()
        if eye in ('od','right'): eye='right'
        elif eye in ('os','left'): eye='left'
        else: raise ValidationError(f'Unsupported eye key: {eye_key}')
        if not isinstance(eye_data, dict):
            raise ValidationError(f'Eye {eye} data must be an object.')
        clean={}
        for f in REQUIRED_EYE_FIELDS:
            if f not in eye_data:
                raise ValidationError(f'Missing field {f} for eye {eye}.')
            v = eye_data[f]
            if not _is_number(v):
                raise ValidationError(f'Field {f} for eye {eye} must be a finite number.')
            v=float(v)
            if f.startswith(('near_correct','far_correct')):
                # Accept integer 0-5. Semantic interpretation (letter count vs pass flag)
                # is resolved at feature-engineering layer using explicit format metadata.
                if v < 0 or v > 5:
                    raise ValidationError(f'{f} must be between 0 and 5 for eye {eye}.')
                if abs(v - round(v)) > 1e-9:
                    raise ValidationError(f'{f} must be an integer value for eye {eye}.')
            elif f.startswith(('near_rt','far_rt')):
                if v <= 0 or v > 60000: raise ValidationError(f'{f} must be in (0, 60000] ms for eye {eye}.')
            clean[f]=v
        for f in OPTIONAL_BLUR_FIELDS:
            if f in eye_data and eye_data[f] is not None and eye_data[f] != '':
                v=eye_data[f]
                if not _is_number(v): raise ValidationError(f'{f} must be numeric for eye {eye}.')
                v=float(v)
                if v not in (0.0,1.0): raise ValidationError(f'{f} must be 0 or 1 for eye {eye}.')
                clean[f]=v
        clean_eyes[eye]=clean
    correct_format = payload.get('correct_format')
    schema_version = payload.get('schema_version')
    if correct_format is not None:
        correct_format = str(correct_format).strip().lower()
        allowed_formats = {'letter_counts_0_5','binary_pass_flags_0_1'}
        if correct_format not in allowed_formats:
            raise ValidationError(f'correct_format must be one of {sorted(allowed_formats)}.')
    if schema_version is not None:
        schema_version = str(schema_version).strip()
    gender = payload.get('gender')
    if gender is not None:
        gender = str(gender).strip()
        allowed_genders = {'Male','Female'}
        if gender and gender not in allowed_genders:
            raise ValidationError(f'gender must be one of {sorted(allowed_genders)} when provided.')
    return {'participant_id':participant_id,'age':age,'gender':gender,'eyes':clean_eyes,'correct_format':correct_format,'schema_version':schema_version}
