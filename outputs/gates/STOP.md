# Pipeline stopped at G2

## What happened

With the teacher form removed, at least one frozen G2 criterion failed (G2a <= 10% confident rule-outs among full-data referrals; G2b >= 90% agreement among confident decisions; G2c >= 50% confident).

## Numbers

```json
{
 "n_test": 2331,
 "n_full_refer": 259,
 "G2a_confident_ruleout_among_full_refer": 0.019305019305019305,
 "G2b_agreement_among_confident": 0.9781659388646288,
 "G2c_confident_fraction": 0.09824109824109824,
 "parent_only_decisions": {
  "collect_more": 2102,
  "rule_out": 229
 },
 "D2_extension_corr": {
  "X2TCHAPP": 0.4210855201440575,
  "X2ATTNFS": 0.3879318756361833,
  "X2TCHCON": 0.32744151418897655,
  "X2INBCNT": 0.36654257452405764,
  "X2TCHPER": 0.31850034347853273,
  "X2TCHEXT": 0.32170627455100487,
  "X2TCHINT": 0.22312161209219925
 },
 "pass": false
}
```

## What is needed

Do not ship parent-only rule-outs: require a teacher (second-setting) input before any rule-out, or revisit the frozen rule-out threshold (P <= 0.02) in a new pre-registered version.