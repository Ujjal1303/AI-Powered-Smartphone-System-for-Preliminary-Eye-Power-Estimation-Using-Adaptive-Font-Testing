# Model Results (consolidated)

Model,Protocol,MAE_D,R2,CV_MAE,Accuracy,F1_macro,F1_weighted,AUC,AUC_myopia,AUC_normal,Coverage90,ReferralRate,MAE_pooled,R2_mean,Good_>=90%
Linear Regression,fixed test split,0.6884,0.5855,,,,,,,,,,,,
Random Forest,fixed test split,0.3587,0.7651,,0.971,0.9674,0.9707,0.9954,,,,,,,Accuracy=0.971; F1_macro=0.967; F1_weighted=0.971; AUC=0.995
XGBoost,fixed test split,0.4167,0.6609,,0.971,0.9674,0.9707,0.9944,,,,,,,Accuracy=0.971; F1_macro=0.967; F1_weighted=0.971; AUC=0.994
Neural Network,fixed test split,0.4565,0.741,,,,,,,,,,,,
Best XGB (calibrated),"fixed test split (9 feat, isotonic)",,,,0.971,0.9674,0.9707,0.9731,0.9731,0.9731,,,,,Accuracy=0.971; F1_macro=0.967; F1_weighted=0.971; AUC=0.973; AUC_myopia=0.973; AUC_normal=0.973
UV Model v1,fixed test split (fresh train-only fit),0.3913,0.7576,,0.9565,0.9505,0.9558,0.9759,0.9759,,0.8986,0.3333,,,Accuracy=0.957; F1_macro=0.951; F1_weighted=0.956; AUC=0.976; AUC_myopia=0.976
HybridUV2,"fixed test split (fresh train-only fit, pseudo)",0.308,0.8054,,0.971,0.9674,0.9707,1.0,1.0,,0.913,0.1884,,,Accuracy=0.971; F1_macro=0.967; F1_weighted=0.971; AUC=1.000; AUC_myopia=1.000; Coverage90=0.913
RandomForest,UV v1 grouped held-out (5 repeats mean),0.3115,0.8031,,0.9483,,0.9475,0.9683,,,,,,,Accuracy=0.948; F1_weighted=0.948; AUC=0.968
Ridge,UV v1 grouped held-out (5 repeats mean),0.7555,0.5694,,0.8549,,0.8447,0.9214,,,,,,,AUC=0.921
UV Model,UV v1 grouped held-out (5 repeats mean),0.3783,0.7781,,0.9409,,0.9408,0.9644,,,,,,,Accuracy=0.941; F1_weighted=0.941; AUC=0.964
XGBoost,UV v1 grouped held-out (5 repeats mean),0.3431,0.7743,,0.9435,,0.9426,0.9609,,,,,,,Accuracy=0.944; F1_weighted=0.943; AUC=0.961
Linear Regression,fixed test split (recorded run),0.6884,0.5855,,,,,,,,,,,,
Random Forest,fixed test split (recorded run),0.3587,0.7651,,,,,,,,,,,,
XGBoost,fixed test split (recorded run),0.4167,0.6609,,,,,,,,,,,,
Neural Network,fixed test split (recorded run),0.4565,0.741,,,,,,,,,,,,
Best XGB (calibrated),fixed test split (recorded run),,,,0.971,,0.9707,,,,,,,,Accuracy=0.971; F1_weighted=0.971
CV: +hgb_learner,train-only 5x5 grouped CV,0.2964,0.8285,,,,,,,,,,,,
"CV: hybrid_v2 (raw+ff, et+rf+xgb)",train-only 5x5 grouped CV,0.2928,0.8267,,,,,,,,,,,,
CV: meta_OLS (ablation),train-only 5x5 grouped CV,0.3056,0.8153,,,,,,,,,,,,
CV: no_fellow_eye (ablation),train-only 5x5 grouped CV,0.3452,0.7883,,,,,,,,,,,,
CV: no_raw_features (base23),train-only 5x5 grouped CV,0.3125,0.8092,,,,,,,,,,,,
CV: pseudo_label (self-training),train-only 5x5 grouped CV,0.2904,0.8277,,,,,,,,,,,,
CV: single_rf_raw (no stack),train-only 5x5 grouped CV,0.3125,0.8195,,,,,,,,,,,,
CV: single_xgb_raw,train-only 5x5 grouped CV,0.2956,0.8286,,,,,,,,,,,,
CV: tail_weights (ablation),train-only 5x5 grouped CV,0.3063,0.807,,,,,,,,,,,,
UV Model v1 (re-run),fixed test split,0.3773,0.7655,,0.9565,,0.9563,0.9778,,,0.8986,0.0725,,,Accuracy=0.957; F1_weighted=0.956; AUC=0.978
"HybridUV2 (final, pseudo+calibrated)",fixed test split,0.3125,0.8096,,0.971,,0.9707,1.0,,,0.913,0.1739,,,Accuracy=0.971; F1_weighted=0.971; AUC=1.000; Coverage90=0.913
Random Forest (re-run),fixed test split,0.3692,0.762,,,,,,,,,,,,
bootstrap: HybridUV2 vs RF,"paired, 30 participants",0.0413,,,0.1094,,0.5667,,,,,,,,
HybridUV2 (pseudo),pooled OOF 5x5 grouped CV (validation),0.2923,0.8272,,,,,,,,,,0.2923,0.8256,
HybridUV2 (no pseudo),pooled OOF 5x5 grouped CV (validation),0.2926,0.8291,,,,,,,,,,0.2926,0.8276,
RandomForest,pooled OOF 5x5 grouped CV (validation),0.3397,0.7919,,,,,,,,,,0.3398,0.791,
XGBoost,pooled OOF 5x5 grouped CV (validation),0.352,0.7809,,,,,,,,,,0.3521,0.7795,
UV v1,pooled OOF 5x5 grouped CV (validation),0.365,0.7851,,,,,,,,,,0.365,0.783,


## >90% metrics (good)

Model,Protocol,Good_>=90%
Random Forest,fixed test split,Accuracy=0.971; F1_macro=0.967; F1_weighted=0.971; AUC=0.995
XGBoost,fixed test split,Accuracy=0.971; F1_macro=0.967; F1_weighted=0.971; AUC=0.994
Best XGB (calibrated),"fixed test split (9 feat, isotonic)",Accuracy=0.971; F1_macro=0.967; F1_weighted=0.971; AUC=0.973; AUC_myopia=0.973; AUC_normal=0.973
UV Model v1,fixed test split (fresh train-only fit),Accuracy=0.957; F1_macro=0.951; F1_weighted=0.956; AUC=0.976; AUC_myopia=0.976
HybridUV2,"fixed test split (fresh train-only fit, pseudo)",Accuracy=0.971; F1_macro=0.967; F1_weighted=0.971; AUC=1.000; AUC_myopia=1.000; Coverage90=0.913
RandomForest,UV v1 grouped held-out (5 repeats mean),Accuracy=0.948; F1_weighted=0.948; AUC=0.968
Ridge,UV v1 grouped held-out (5 repeats mean),AUC=0.921
UV Model,UV v1 grouped held-out (5 repeats mean),Accuracy=0.941; F1_weighted=0.941; AUC=0.964
XGBoost,UV v1 grouped held-out (5 repeats mean),Accuracy=0.944; F1_weighted=0.943; AUC=0.961
Best XGB (calibrated),fixed test split (recorded run),Accuracy=0.971; F1_weighted=0.971
UV Model v1 (re-run),fixed test split,Accuracy=0.957; F1_weighted=0.956; AUC=0.978
"HybridUV2 (final, pseudo+calibrated)",fixed test split,Accuracy=0.971; F1_weighted=0.971; AUC=1.000; Coverage90=0.913
