SAIL — Preprocessed Cybersecurity Dataset
=========================================
Authors: Kissa Fatima Jafree (SP24-BSE-018) & Ghamama Khan (SP24-BSE-060)
Course : AIC354 Machine Learning — COMSATS University Islamabad (Fall 2026)

Files Included:
  1. train_preprocessed.csv      (8,400 rows — 70%)
  2. validation_preprocessed.csv (1,800 rows — 15%)
  3. test_preprocessed.csv       (1,800 rows — 15%)
  4. raw_splits/train.csv, validation.csv, test.csv (original synthetic telemetry)

Preprocessing Details:
  - Fixed random seed: 42 (stratified by threat_type across 6 classes)
  - 7 numerical features standardized with StandardScaler (fit on train ONLY)
  - device_id one-hot encoded across 5 virtual hosts (PC-01..PC-04, SRV-01)
  - Zero target leakage: event_id & labels excluded from features; 0 cross-split duplicates
