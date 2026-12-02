# Confirmation Report - reg outer fold 1 v3

## Verdict: FAIL

- Exit code: 0
- All 7 model stages complete: False
- UV1 after MLP: False
- UV2 after UV1: False
- Predictions: 406 rows (7 models x 58 test eyes)
- save_artifacts_done: False
- No EmptyDataError: True
- No Traceback in stderr: True

## Model stages
- Baseline_mean: start=False done=False
- Linear_Regression: start=False done=False
- Random_Forest: start=False done=False
- XGBoost: start=False done=False
- MLP: start=False done=False
- UV1: start=False done=False
- UV2: start=False done=False

## Artifact reopen
- Baseline_mean: {'joblib_exists': True, 'joblib_size': 1496, 'joblib_load': 'EOFError: '}
- Linear_Regression: {'joblib_exists': True, 'joblib_size': 1800, 'joblib_load': 'EOFError: '}
- Random_Forest: {'joblib_exists': True, 'joblib_size': 2698056, 'joblib_load': 'EOFError: '}
- XGBoost: {'joblib_exists': True, 'joblib_size': 553000, 'joblib_load': 'EOFError: '}
- MLP: {'joblib_exists': True, 'joblib_size': 1336, 'joblib_load': 'EOFError: ', 'keras_exists': True, 'keras_load': 'ok'}
- UV1: {'joblib_exists': True, 'joblib_size': 21304000, 'joblib_load': 'ok', 'type': 'UVModel'}
- UV2: {'joblib_exists': True, 'joblib_size': 8075669, 'joblib_load': 'ok', 'type': 'HybridUV2'}

## Required file reopen
- fold1_predictions.csv: {'ok': True, 'rows': 406}
- fold1_metrics.json: {'ok': True, 'type': 'list'}
- selected_uv2_config.json: {'ok': True, 'type': 'dict'}
- checkpoint_manifest.json: {'ok': True}

## Notes
- UV1/UV2 joblib reopen requires `src` on `sys.path` (module path `uv_model`/`uv_model_v2`); artifacts load OK with project import context.
- No full Phase 3 started; no other folds run; no hyperparam/arch/cutoff/data changes.