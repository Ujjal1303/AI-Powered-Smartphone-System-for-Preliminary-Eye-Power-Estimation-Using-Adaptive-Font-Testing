# Validation and Leakage Report

- prediction rows: 4074 (expected 4074)
- duplicates: 0
- fold assignment mismatches: 0
- participant overlap across train/test by fold: none
- preprocessing: train-only impute/clip/scaler inside training partitions (frozen implementation)
- UV2 fellow-eye: same-split permitted df only; no fellow label/sphere/diagnosis
- outer-test used for tuning/selection: no
- artifact verification: 70 artifacts, all exist=True, fresh reload ok=True, pred equiv<=1e-8=True

## Artifact verification summary
task,fold,model,exists,fresh_exit,max_abs_diff,equivalent_1e8
reg,1,Baseline_mean,True,0,4.440892098500626e-16,True
reg,1,Linear_Regression,True,0,4.440892098500626e-16,True
reg,1,Random_Forest,True,0,4.440892098500626e-16,True
reg,1,XGBoost,True,0,4.440892098500626e-16,True
reg,1,MLP,True,0,4.440892098500626e-16,True
reg,1,UV1,True,0,4.440892098500626e-16,True
reg,1,UV2,True,0,8.881784197001252e-16,True
reg,2,Baseline_mean,True,0,0.0,True
reg,2,Linear_Regression,True,0,9.714451465470121e-17,True
reg,2,Random_Forest,True,0,4.440892098500626e-16,True
reg,2,XGBoost,True,0,4.440892098500626e-16,True
reg,2,MLP,True,0,4.440892098500626e-16,True
reg,2,UV1,True,0,4.440892098500626e-16,True
reg,2,UV2,True,0,4.440892098500626e-16,True
reg,3,Baseline_mean,True,0,0.0,True
reg,3,Linear_Regression,True,0,4.440892098500626e-16,True
reg,3,Random_Forest,True,0,4.440892098500626e-16,True
reg,3,XGBoost,True,0,4.440892098500626e-16,True
reg,3,MLP,True,0,8.881784197001252e-16,True
reg,3,UV1,True,0,4.440892098500626e-16,True
reg,3,UV2,True,0,8.881784197001252e-16,True
reg,4,Baseline_mean,True,0,2.220446049250313e-16,True
reg,4,Linear_Regression,True,0,4.440892098500626e-16,True
reg,4,Random_Forest,True,0,4.440892098500626e-16,True
reg,4,XGBoost,True,0,2.220446049250313e-16,True
reg,4,MLP,True,0,4.440892098500626e-16,True
reg,4,UV1,True,0,8.881784197001252e-16,True
reg,4,UV2,True,0,4.440892098500626e-16,True
reg,5,Baseline_mean,True,0,2.220446049250313e-16,True
reg,5,Linear_Regression,True,0,2.220446049250313e-16,True
reg,5,Random_Forest,True,0,8.881784197001252e-16,True
reg,5,XGBoost,True,0,4.440892098500626e-16,True
reg,5,MLP,True,0,8.881784197001252e-16,True
reg,5,UV1,True,0,8.881784197001252e-16,True
reg,5,UV2,True,0,4.440892098500626e-16,True
cls,1,Baseline_majority,True,0,0.0,True
cls,1,Logistic_Regression,True,0,1.1102230246251563e-16,True
cls,1,Random_Forest,True,0,0.0,True
cls,1,XGBoost,True,0,1.1102230246251563e-16,True
cls,1,MLP,True,0,1.1102230246251563e-16,True
cls,1,UV1,True,0,1.1102230246251563e-16,True
cls,1,UV2,True,0,1.1102230246251563e-16,True
cls,2,Baseline_majority,True,0,0.0,True
cls,2,Logistic_Regression,True,0,1.1102230246251563e-16,True
cls,2,Random_Forest,True,0,0.0,True
cls,2,XGBoost,True,0,1.1102230246251563e-16,True
cls,2,MLP,True,0,1.1102230246251563e-16,True
cls,2,UV1,True,0,1.1102230246251563e-16,True
cls,2,UV2,True,0,3.3306690738754696e-16,True
cls,3,Baseline_majority,True,0,0.0,True
cls,3,Logistic_Regression,True,0,1.1102230246251563e-16,True
cls,3,Random_Forest,True,0,0.0,True
cls,3,XGBoost,True,0,1.1102230246251563e-16,True
cls,3,MLP,True,0,1.1102230246251563e-16,True
cls,3,UV1,True,0,1.1102230246251563e-16,True
cls,3,UV2,True,0,2.220446049250313e-16,True
cls,4,Baseline_majority,True,0,0.0,True
cls,4,Logistic_Regression,True,0,1.1102230246251563e-16,True
cls,4,Random_Forest,True,0,0.0,True
cls,4,XGBoost,True,0,1.1102230246251563e-16,True
cls,4,MLP,True,0,1.1102230246251563e-16,True
cls,4,UV1,True,0,1.1102230246251563e-16,True
cls,4,UV2,True,0,1.1102230246251563e-16,True
cls,5,Baseline_majority,True,0,0.0,True
cls,5,Logistic_Regression,True,0,1.1102230246251563e-16,True
cls,5,Random_Forest,True,0,0.0,True
cls,5,XGBoost,True,0,1.1102230246251563e-16,True
cls,5,MLP,True,0,1.1102230246251563e-16,True
cls,5,UV1,True,0,1.1102230246251563e-16,True
cls,5,UV2,True,0,1.1102230246251563e-16,True
