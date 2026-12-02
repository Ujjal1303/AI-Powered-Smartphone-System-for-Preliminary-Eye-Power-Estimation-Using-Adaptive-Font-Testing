# Table 10. Validation and leakage audit summary

item,value,notes
Validation design,PRIMARY-anchored 5-fold common-test CV,Original Phase 3 fold identities preserved
Canonical OOF records per model-task,290/291,PID 320 OD unresolved
OOF prediction rows,2900,All model-task canonical rows
Leakage controls,PID + measurement group/hash exclusions from training,Frozen Phase C protocol
Undersampling,None in primary mode,"subsample=1.0, bootstrap=False where specified"

