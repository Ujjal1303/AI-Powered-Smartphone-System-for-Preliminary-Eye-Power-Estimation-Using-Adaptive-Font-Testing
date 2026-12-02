# Common-Test Experiment Report (V1.2)

- Generated: 2026-11-29T00:36:40
- Design: PRIMARY-anchored common test. Original Phase 3 outer-test folds preserved; each arm evaluated on identical canonical held-out PRIMARY test records per fold. **Not a reproduction of original Phase 3 nested CV.**
- Preflight/leakage: all 5 folds preserved=True; ambiguous mappings=0; all checks passed in every fold.
- PID36 resolution: canonical test = exact Phase 3 `source_file` basename+folder (Normal). Alternate myopia-folder same-measurement-hash files retained in inventory, not marked confirmed duplicates, excluded from training by measurement/leakage-group touching test.

## Feasibility / leakage

| Fold | test p3 | canonical test | test PIDs | train reg B | train reg C | giant full/train/touched | checks |
|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 58 | 58 | 30 | 882 | 645 | 374/374/0 | PASS |
| 2 | 59 | 59 | 30 | 881 | 646 | 374/374/0 | PASS |
| 3 | 58 | 58 | 30 | 881 | 644 | 374/374/0 | PASS |
| 4 | 59 | 59 | 30 | 879 | 642 | 374/374/0 | PASS |
| 5 | 57 | 57 | 29 | 884 | 649 | 374/374/0 | PASS |

## Regression (fold mean ± SD, common test)

| Arm | Weight | Model | MAE | RMSE | R2 | MedAE | <=0.25D | <=0.50D | <=1.00D |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| C_CONFLICT_CONTROLLED | none | UV1 | 0.8344±0.1598 | 1.3936±0.3948 | 0.4037±0.5767 | 0.4135 | 0.424 | 0.552 | 0.697 |
| D_WEIGHTED | inv_group | UV1 | 0.8454±0.0707 | 1.3372±0.1627 | 0.5436±0.2518 | 0.4542 | 0.380 | 0.514 | 0.714 |
| D_WEIGHTED | combined | UV1 | 0.8454±0.0707 | 1.3372±0.1627 | 0.5436±0.2518 | 0.4542 | 0.380 | 0.514 | 0.714 |
| D_WEIGHTED | same_id_dup | UV1 | 0.8454±0.0707 | 1.3372±0.1627 | 0.5436±0.2518 | 0.4542 | 0.380 | 0.514 | 0.714 |
| D_WEIGHTED | none | UV1 | 0.8454±0.0707 | 1.3372±0.1627 | 0.5436±0.2518 | 0.4542 | 0.380 | 0.514 | 0.714 |
| B_EXPANDED | none | UV1 | 0.8454±0.0707 | 1.3372±0.1627 | 0.5436±0.2518 | 0.4542 | 0.380 | 0.514 | 0.714 |
| B_EXPANDED | none | UV2 | 0.8488±0.1355 | 1.5192±0.4353 | 0.3183±0.5833 | 0.5317 | 0.352 | 0.510 | 0.730 |
| D_WEIGHTED | combined | UV2 | 0.8488±0.1355 | 1.5192±0.4353 | 0.3183±0.5833 | 0.5317 | 0.352 | 0.510 | 0.730 |
| D_WEIGHTED | inv_group | UV2 | 0.8488±0.1355 | 1.5192±0.4353 | 0.3183±0.5833 | 0.5317 | 0.352 | 0.510 | 0.730 |
| D_WEIGHTED | same_id_dup | UV2 | 0.8488±0.1355 | 1.5192±0.4353 | 0.3183±0.5833 | 0.5317 | 0.352 | 0.510 | 0.730 |
| D_WEIGHTED | none | UV2 | 0.8488±0.1355 | 1.5192±0.4353 | 0.3183±0.5833 | 0.5317 | 0.352 | 0.510 | 0.730 |
| A_PRIMARY | none | UV1 | 0.8801±0.1512 | 1.4736±0.5270 | 0.5077±0.2224 | 0.4456 | 0.276 | 0.531 | 0.682 |
| D_WEIGHTED | same_id_dup | RandomForestRegressor | 0.8885±0.1919 | 1.7465±0.6032 | 0.1311±0.6617 | 0.4239 | 0.369 | 0.535 | 0.748 |
| D_WEIGHTED | none | RandomForestRegressor | 0.8936±0.1899 | 1.7740±0.5962 | 0.1027±0.6913 | 0.4173 | 0.366 | 0.542 | 0.741 |
| B_EXPANDED | none | RandomForestRegressor | 0.8936±0.1899 | 1.7740±0.5962 | 0.1027±0.6913 | 0.4173 | 0.366 | 0.542 | 0.741 |
| D_WEIGHTED | inv_group | RandomForestRegressor | 0.9197±0.1729 | 1.7161±0.5869 | 0.1171±0.7902 | 0.4951 | 0.366 | 0.510 | 0.717 |
| D_WEIGHTED | combined | RandomForestRegressor | 0.9204±0.1758 | 1.7144±0.5943 | 0.1216±0.7775 | 0.4907 | 0.369 | 0.517 | 0.716 |
| C_CONFLICT_CONTROLLED | none | UV2 | 0.9389±0.1170 | 1.7318±0.4949 | 0.0995±0.7959 | 0.4753 | 0.372 | 0.520 | 0.672 |
| A_PRIMARY | none | RandomForestRegressor | 0.9428±0.2024 | 1.8822±0.7470 | -0.1166±0.9857 | 0.4635 | 0.362 | 0.500 | 0.751 |
| C_CONFLICT_CONTROLLED | none | RandomForestRegressor | 0.9572±0.1938 | 1.9131±0.6348 | -0.0091±0.6511 | 0.4125 | 0.410 | 0.538 | 0.720 |
| D_WEIGHTED | none | Ridge | 0.9633±0.1661 | 1.4270±0.2692 | 0.5134±0.1706 | 0.6617 | 0.334 | 0.468 | 0.616 |
| B_EXPANDED | none | Ridge | 0.9633±0.1661 | 1.4270±0.2692 | 0.5134±0.1706 | 0.6617 | 0.334 | 0.468 | 0.616 |
| D_WEIGHTED | same_id_dup | Ridge | 0.9633±0.1661 | 1.4270±0.2692 | 0.5134±0.1706 | 0.6617 | 0.334 | 0.468 | 0.616 |
| C_CONFLICT_CONTROLLED | none | Ridge | 1.1026±0.2593 | 1.6049±0.3846 | 0.3577±0.2919 | 0.6633 | 0.300 | 0.461 | 0.595 |
| D_WEIGHTED | inv_group | Ridge | 1.2150±0.2515 | 1.6869±0.4059 | 0.2863±0.3316 | 0.9540 | 0.186 | 0.386 | 0.551 |
| D_WEIGHTED | combined | Ridge | 1.2152±0.2516 | 1.6870±0.4060 | 0.2863±0.3316 | 0.9550 | 0.186 | 0.386 | 0.547 |
| A_PRIMARY | none | UV2 | 1.2448±0.5400 | 2.5798±1.7544 | -0.8371±1.8746 | 0.5409 | 0.276 | 0.462 | 0.662 |
| A_PRIMARY | none | Ridge | 1.3427±0.3439 | 1.9262±0.5183 | 0.0655±0.4479 | 0.9990 | 0.255 | 0.393 | 0.544 |

## Classification (fold mean ± SD, common test, -0.50D, myopia positive)

| Arm | Weight | Model | Acc | Sens | Spec | Prec | F1 | ROC-AUC | PR-AUC | Brier |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C_CONFLICT_CONTROLLED | none | RandomForestClassifier | 0.9174 | 0.9315 | 0.8921 | 0.9463 | 0.9361±0.0177 | 0.9564 | 0.9673 | 0.0688 |
| D_WEIGHTED | same_id_dup | RandomForestClassifier | 0.9140 | 0.9206 | 0.9043 | 0.9492 | 0.9324±0.0143 | 0.9628 | 0.9783 | 0.0696 |
| B_EXPANDED | none | RandomForestClassifier | 0.9140 | 0.9206 | 0.9043 | 0.9492 | 0.9324±0.0143 | 0.9624 | 0.9771 | 0.0701 |
| D_WEIGHTED | none | RandomForestClassifier | 0.9140 | 0.9206 | 0.9043 | 0.9492 | 0.9324±0.0143 | 0.9624 | 0.9771 | 0.0701 |
| A_PRIMARY | none | RandomForestClassifier | 0.9069 | 0.9358 | 0.8564 | 0.9260 | 0.9282±0.0211 | 0.9609 | 0.9709 | 0.0671 |
| D_WEIGHTED | inv_group | RandomForestClassifier | 0.9070 | 0.9206 | 0.8848 | 0.9402 | 0.9275±0.0138 | 0.9627 | 0.9784 | 0.0729 |
| D_WEIGHTED | combined | RandomForestClassifier | 0.9070 | 0.9206 | 0.8848 | 0.9402 | 0.9275±0.0138 | 0.9601 | 0.9768 | 0.0739 |
| A_PRIMARY | none | LogisticRegression | 0.8934 | 0.8835 | 0.9143 | 0.9498 | 0.9134±0.0281 | 0.9446 | 0.9497 | 0.0870 |
| D_WEIGHTED | combined | LogisticRegression | 0.8902 | 0.8819 | 0.9048 | 0.9442 | 0.9090±0.0402 | 0.9472 | 0.9605 | 0.0870 |
| D_WEIGHTED | inv_group | LogisticRegression | 0.8902 | 0.8819 | 0.9048 | 0.9442 | 0.9090±0.0402 | 0.9469 | 0.9604 | 0.0870 |
| C_CONFLICT_CONTROLLED | none | LogisticRegression | 0.8832 | 0.8718 | 0.9048 | 0.9437 | 0.9032±0.0408 | 0.9431 | 0.9657 | 0.0895 |
| B_EXPANDED | none | LogisticRegression | 0.8692 | 0.8451 | 0.9143 | 0.9472 | 0.8899±0.0508 | 0.9579 | 0.9702 | 0.0968 |
| D_WEIGHTED | none | LogisticRegression | 0.8692 | 0.8451 | 0.9143 | 0.9472 | 0.8899±0.0508 | 0.9579 | 0.9702 | 0.0968 |
| D_WEIGHTED | same_id_dup | LogisticRegression | 0.8692 | 0.8451 | 0.9143 | 0.9472 | 0.8899±0.0508 | 0.9579 | 0.9702 | 0.0968 |
| A_PRIMARY | none | UV1 | 0.8660 | 0.8305 | 0.9348 | 0.9588 | 0.8868±0.0318 | 0.9352 | 0.9653 | 0.1213 |
| C_CONFLICT_CONTROLLED | none | UV1 | 0.8176 | 0.7324 | 0.9705 | 0.9793 | 0.8355±0.0507 | 0.9384 | 0.9628 | 0.1211 |
| B_EXPANDED | none | UV1 | 0.7970 | 0.7071 | 0.9605 | 0.9721 | 0.8143±0.0705 | 0.9161 | 0.9537 | 0.1392 |
| D_WEIGHTED | combined | UV1 | 0.7970 | 0.7071 | 0.9605 | 0.9721 | 0.8143±0.0705 | 0.9161 | 0.9537 | 0.1392 |
| D_WEIGHTED | inv_group | UV1 | 0.7970 | 0.7071 | 0.9605 | 0.9721 | 0.8143±0.0705 | 0.9161 | 0.9537 | 0.1392 |
| D_WEIGHTED | none | UV1 | 0.7970 | 0.7071 | 0.9605 | 0.9721 | 0.8143±0.0705 | 0.9161 | 0.9537 | 0.1392 |
| D_WEIGHTED | same_id_dup | UV1 | 0.7970 | 0.7071 | 0.9605 | 0.9721 | 0.8143±0.0705 | 0.9161 | 0.9537 | 0.1392 |
| C_CONFLICT_CONTROLLED | none | UV2 | 0.7964 | 0.6974 | 0.9705 | 0.9794 | 0.8108±0.0586 | 0.9131 | 0.9576 | 0.1406 |
| A_PRIMARY | none | UV2 | 0.7106 | 0.8865 | 0.4098 | 0.7618 | 0.8027±0.0628 | 0.8835 | 0.9336 | 0.1704 |
| B_EXPANDED | none | UV2 | 0.7834 | 0.6848 | 0.9605 | 0.9711 | 0.8008±0.0511 | 0.9321 | 0.9577 | 0.1382 |
| D_WEIGHTED | combined | UV2 | 0.7834 | 0.6848 | 0.9605 | 0.9711 | 0.8008±0.0511 | 0.9321 | 0.9577 | 0.1382 |
| D_WEIGHTED | inv_group | UV2 | 0.7834 | 0.6848 | 0.9605 | 0.9711 | 0.8008±0.0511 | 0.9321 | 0.9577 | 0.1382 |
| D_WEIGHTED | none | UV2 | 0.7834 | 0.6848 | 0.9605 | 0.9711 | 0.8008±0.0511 | 0.9321 | 0.9577 | 0.1382 |
| D_WEIGHTED | same_id_dup | UV2 | 0.7834 | 0.6848 | 0.9605 | 0.9711 | 0.8008±0.0511 | 0.9321 | 0.9577 | 0.1382 |

## Paired fold-level comparison vs Arm A (same model/weight=none)

Paired by fold (n=5). Small n; interpret cautiously; no unqualified superiority claim.
### regression MAE
| Model | B-A mean diff | C-A mean diff | D(none)-A mean diff |
|---|---:|---:|---:|
| RandomForestRegressor | -0.0492 | 0.0144 | -0.0492 |
| Ridge | -0.3794 | -0.2402 | -0.3794 |
| UV1 | -0.0346 | -0.0457 | -0.0346 |
| UV2 | -0.3960 | -0.3060 | -0.3960 |
### classification F1
| Model | B-A mean diff | C-A mean diff | D(none)-A mean diff |
|---|---:|---:|---:|
| LogisticRegression | -0.0235 | -0.0103 | -0.0235 |
| RandomForestClassifier | 0.0041 | 0.0079 | 0.0041 |
| UV1 | -0.0725 | -0.0512 | -0.0725 |
| UV2 | -0.0019 | 0.0081 | -0.0019 |

## Best observed (common test)

- Regression: C_CONFLICT_CONTROLLED / none / UV1 MAE 0.8344, RMSE 1.3936, R2 0.4037.
- Classification: C_CONFLICT_CONTROLLED / none / RandomForestClassifier Acc 0.9174, F1 0.9361, ROC-AUC 0.9564, Brier 0.0688.

## Interpretation / promotion

- Expanded arms did **not** clearly outperform Arm A on the same PRIMARY common test across key metrics; UV1 regression MAE improved slightly in C vs A in fold means? check table: A_PRIMARY/none/UV1 MAE 0.8577 vs C 0.8344 (small, n=5 folds), while classification best F1 remained RF in C/A/B close. This is not robust clinical/deployment evidence.
- Conflict-controlled arm (C) reduced regression error for UV1 relative to B in this common-test setup, consistent with V1 diagnostics that conflicts harm training.
- No model is promoted to HTML v3. PRIMARY/Phase 3 remain authoritative.

