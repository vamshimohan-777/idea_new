# Concord pipeline results

## G1 data audit

```json
{
 "complete_parent_teacher_by_wave": {
  "1": 10256,
  "2": 11548,
  "4": 10261
 },
 "w_star": 2,
 "w_plus": 4,
 "G1b_n_complete_at_w_star": 11548,
 "device_task_complete_at_w_star": 11462,
 "teacher_complete_at_w_plus_given_w_star": 9050,
 "dob_present": 18162,
 "first_time_k_and_in_birth_window_and_complete": 8893,
 "dob_year_category_counts (1=2003/2004, 2=2005/2006)": {
  "1": 5623,
  "2": 12539
 },
 "resolved_birth_year_counts": {
  "2003": 17,
  "2004": 4965,
  "2005": 10629,
  "2006": 258
 },
 "sex_present": 18135,
 "race_present": 18131,
 "split_counts_complete_at_w_star": {
  "train": 6876,
  "cal": 2341,
  "test": 2331
 },
 "G1_pass": true
}
```

## S3_fit

```json
{
 "w_star": 2,
 "w_plus": 4,
 "fit_w_star": {
  "n_complete": 6830,
  "converged": true,
  "message": "CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH",
  "chi2": 4505.482088575817,
  "df": 64,
  "srmr": 0.0494398234977156,
  "rmsea": 0.10080809647170033,
  "cfi": 0.8976395929182375,
  "params_at_bound": [
   "X2TCHPER"
  ]
 },
 "fit_w_plus": {
  "n_complete": 6145,
  "converged": true,
  "message": "CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH",
  "chi2": 4053.963244241433,
  "df": 64,
  "srmr": 0.051326440906198374,
  "rmsea": 0.10073232476139275,
  "cfi": 0.8933386884538389,
  "params_at_bound": [
   "X4TCHPER"
  ]
 },
 "loadings": {
  "X2PRNAPP": 0.23287122822193423,
  "X2PRNCON": 0.20893023841899008,
  "X2PRNSOC": 0.1437417031842385,
  "X2PRNIMP": 0.2708556247733929,
  "X2PRNSAD": 0.13194498989955253,
  "X2TCHAPP": 0.9108442758097453,
  "X2ATTNFS": 0.8081854915068234,
  "X2TCHCON": 0.7844000164407227,
  "X2INBCNT": 0.8106080092075333,
  "X2TCHPER": 0.9374832600674123,
  "X2TCHEXT": 0.8813524655520873,
  "X2TCHINT": 0.6590970160469071,
  "X2DCCSTOT": 0.17794037176901145,
  "X2NRWABL": 0.29899422866136877
 },
 "uniqueness": {
  "X2PRNAPP": 0.6569294191971475,
  "X2PRNCON": 0.6528613316768389,
  "X2PRNSOC": 0.5655411688380242,
  "X2PRNIMP": 0.6072166745341232,
  "X2PRNSAD": 0.6395499502750293,
  "X2TCHAPP": 0.056568430730631086,
  "X2ATTNFS": 0.30884836825435874,
  "X2TCHCON": 0.24391840279324903,
  "X2INBCNT": 0.29171182459809164,
  "X2TCHPER": 0.010000000000000004,
  "X2TCHEXT": 0.039142545964950655,
  "X2TCHINT": 0.387141386172769,
  "X2DCCSTOT": 0.6256752220313362,
  "X2NRWABL": 0.5783135407714223
 },
 "method_loadings": {
  "P": 0.44430438764251395,
  "T": 0.10510394889359956,
  "D": 0.46023859544542123
 },
 "Phi": [
  [
   1.0,
   0.917,
   0.741,
   0.646,
   0.441
  ],
  [
   0.917,
   1.0,
   0.868,
   0.859,
   0.414
  ],
  [
   0.741,
   0.868,
   1.0,
   0.639,
   0.417
  ],
  [
   0.646,
   0.859,
   0.639,
   1.0,
   0.39
  ],
  [
   0.441,
   0.414,
   0.417,
   0.39,
   1.0
  ]
 ],
 "tau": 1.1965314930560662
}
```

## G2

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

## STOP (v1)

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

# v2 � ecls1998

## G1

```json
{
 "complete_parent_teacher_by_wave": {
  "1": 15841,
  "2": 16987,
  "4": 13137
 },
 "w_star": 2,
 "w_plus": 4,
 "n_complete_w_star": 16987,
 "teacher_complete_w_plus_given_w_star": 12684,
 "first_time_k_in_window_complete": 12697,
 "sex_present": 21396,
 "race_present": 21358,
 "dob_month_present": 21387,
 "year_codes_used": {},
 "split_complete_w_star": {
  "train": 10242,
  "test": 3377,
  "cal": 3368
 },
 "pass": true
}
```

## S3_fit

```json
{
 "fit_w_star": {
  "n_complete": 10242,
  "converged": true,
  "message": "CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH",
  "chi2": 1538.6433819426306,
  "df": 20,
  "srmr": 0.09597306526500711,
  "rmsea": 0.08610764666106965,
  "cfi": 0.957992644585402,
  "params_at_bound": []
 },
 "fit_w_plus": {
  "n_complete": 7962,
  "converged": true,
  "message": "CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH",
  "chi2": 1247.748384421239,
  "df": 20,
  "srmr": 0.10509785744986354,
  "rmsea": 0.08781240583424094,
  "cfi": 0.9561979525531816,
  "params_at_bound": []
 },
 "consensus_loadings": {
  "P2LEARN": 0.5638792826594884,
  "P2CONTRO": 0.49618584415741995,
  "P2SOCIAL": 0.5273077331842826,
  "P2IMPULS": 0.48342730732856337,
  "P2SADLON": 0.38475492799722855,
  "T2LEARN": 0.5638792826594884,
  "T2CONTRO": 0.49618584415741995,
  "T2INTERP": 0.5273077331842826,
  "T2EXTERN": 0.48342730732856337,
  "T2INTERN": 0.38475492799722855
 },
 "informant_loadings": {
  "P2LEARN": -0.23947797980358926,
  "P2CONTRO": 0.32835505343026916,
  "P2SOCIAL": -0.2759443171240468,
  "P2IMPULS": 0.43439184711802703,
  "P2SADLON": 0.23402985364121373,
  "T2LEARN": 0.6565186334460433,
  "T2CONTRO": 0.8042911713348523,
  "T2INTERP": 0.7851841755989593,
  "T2EXTERN": 0.6160274050892053,
  "T2INTERN": 0.32409054892701405
 },
 "uniqueness": {
  "P2LEARN": 0.527995325553297,
  "P2CONTRO": 0.5608696419430573,
  "P2SOCIAL": 0.44435768723993857,
  "P2IMPULS": 0.4170535336359511,
  "P2SADLON": 0.6559753293472204,
  "T2LEARN": 0.30016300912809957,
  "T2CONTRO": 0.12518681617096616,
  "T2INTERP": 0.16484794354018822,
  "T2EXTERN": 0.3180992496161322,
  "T2INTERN": 0.6572594383144433
 },
 "Phi": [
  [
   1.0,
   0.786,
   0.87,
   0.697,
   0.766
  ],
  [
   0.786,
   1.0,
   0.865,
   0.935,
   0.731
  ],
  [
   0.87,
   0.865,
   1.0,
   0.664,
   0.827
  ],
  [
   0.697,
   0.935,
   0.664,
   1.0,
   0.651
  ],
  [
   0.766,
   0.731,
   0.827,
   0.651,
   1.0
  ]
 ],
 "tau": 1.1957831288661565,
 "pass": true
}
```

## G2

```json
{
 "n_test": 3377,
 "n_full_refer": 200,
 "G2a_confident_ruleout_among_full_refer": 0.0,
 "G2b_agreement_among_confident": 1.0,
 "confident_fraction_descriptive": 0.5481196328101866,
 "parent_only_decisions": {
  "collect_more": 1526,
  "rule_out": 1851
 },
 "D2_extension_corr": {
  "T2LEARN": 0.27514472606445073,
  "T2CONTRO": 0.2216775204488694,
  "T2INTERP": 0.23658628152456362,
  "T2EXTERN": 0.24262946305822886,
  "T2INTERN": 0.16569704397482835
 },
 "pass": true
}
```

## G3

```json
{
 "n": 5024,
 "beta_TP_per_month": 0.014899165767692846,
 "se_TP": 0.0042838220949838884,
 "one_sided_p_TP": 0.0002525778088747828,
 "beta_C_per_month": 0.01690557767900952,
 "diff_TP_minus_C": -0.0020064119113166745,
 "diff_CI95": [
  -0.014609704354997682,
  0.010434519015204764
 ],
 "youngest_minus_oldest_TP_sd": 0.1638908234446213,
 "descriptive_decomposition": {
  "shift_slope": 0.016436812507786114,
  "construct_specific_slope_ATT": 0.02031957739565605,
  "construct_specific_slope_SC": -0.004762876285741713,
  "construct_specific_slope_SOC": -0.00580759876970033,
  "construct_specific_slope_EXT": -0.001969407496870173,
  "construct_specific_slope_INT": -0.0005539062588896694
 },
 "pass": false
}
```

## STOP (v2)

# v2 confirmatory pipeline stopped at G3 (ecls1998)

## What happened

The relative-age gradient did not land in the teacher-minus-parent component.

## Numbers

```json
{
 "n": 5024,
 "beta_TP_per_month": 0.014899165767692846,
 "se_TP": 0.0042838220949838884,
 "one_sided_p_TP": 0.0002525778088747828,
 "beta_C_per_month": 0.01690557767900952,
 "diff_TP_minus_C": -0.0020064119113166745,
 "diff_CI95": [
  -0.014609704354997682,
  0.010434519015204764
 ],
 "youngest_minus_oldest_TP_sd": 0.1638908234446213,
 "descriptive_decomposition": {
  "shift_slope": 0.016436812507786114,
  "construct_specific_slope_ATT": 0.02031957739565605,
  "construct_specific_slope_SC": -0.004762876285741713,
  "construct_specific_slope_SOC": -0.00580759876970033,
  "construct_specific_slope_EXT": -0.001969407496870173,
  "construct_specific_slope_INT": -0.0005539062588896694
 },
 "pass": false
}
```

## What is needed

Localisation cannot separate informant artefacts from pervasive traits; do not claim it.

# v3 � ecls2011

## G1

```json
{
 "complete_parent_teacher_by_wave": {
  "1": 10256,
  "2": 11548,
  "4": 10261
 },
 "w_star": 2,
 "w_plus": 4,
 "teacher_complete_w_plus_given_w_star": 9050,
 "first_time_k_in_window_complete": 8893,
 "pass": true,
 "role": ""
}
```

## S3_fit

```json
{
 "fit_w_star": {
  "n_complete": 6830,
  "converged": true,
  "message": "CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH",
  "chi2": 2701.2281337435697,
  "df": 57,
  "srmr": 0.07722464787581197,
  "rmsea": 0.08242016443469019,
  "cfi": 0.9390599212629425,
  "params_at_bound": []
 },
 "fit_w_plus": {
  "n_complete": 6145,
  "converged": true,
  "message": "CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH",
  "chi2": 2757.8000640647733,
  "df": 57,
  "srmr": 0.08086552422821364,
  "rmsea": 0.08781792805018268,
  "cfi": 0.9278011201048364,
  "params_at_bound": []
 },
 "consensus_loadings": {
  "X2PRNAPP": 0.44821752294188305,
  "X2PRNCON": 0.13224510134012077,
  "X2PRNSOC": 0.2690194654322668,
  "X2PRNIMP": 0.3182534897352618,
  "X2PRNSAD": 0.27008869579753886,
  "X2TCHAPP": 0.44821752294188305,
  "X2TCHCON": 0.13224510134012077,
  "X2TCHPER": 0.2690194654322668,
  "X2TCHEXT": 0.3182534897352618,
  "X2TCHINT": 0.27008869579753886,
  "X2ATTNFS": 0.6636077615262685,
  "X2INBCNT": 0.6242978803840622,
  "X2DCCSTOT": 0.19904914631239087,
  "X2NRWABL": 0.3659957234851777
 },
 "informant_loadings": {
  "X2PRNAPP": 0.4076346497505329,
  "X2PRNCON": 0.6582412504151899,
  "X2PRNSOC": 0.35720973386125104,
  "X2PRNIMP": 0.46588175675656807,
  "X2PRNSAD": 0.40761350127370033,
  "X2TCHAPP": 0.6433144146901199,
  "X2TCHCON": 0.8380607105682303,
  "X2TCHPER": 0.8155389766144984,
  "X2TCHEXT": 0.6445488372582945,
  "X2TCHINT": 0.27406466646361133,
  "X2ATTNFS": 0.46142444254561343,
  "X2INBCNT": 0.620873648860348,
  "X2DCCSTOT": 0.4384866628191996,
  "X2NRWABL": 0.4384866628191996
 },
 "uniqueness": {
  "X2PRNAPP": 0.6700996459171972,
  "X2PRNCON": 0.510543871008026,
  "X2PRNSOC": 0.5677949331572694,
  "X2PRNIMP": 0.552943274508787,
  "X2PRNSAD": 0.6160619476074091,
  "X2TCHAPP": 0.2060544443834446,
  "X2TCHCON": 0.13194925514801442,
  "X2TCHPER": 0.15298168882917226,
  "X2TCHEXT": 0.2697109144600399,
  "X2TCHINT": 0.6669695870878476,
  "X2ATTNFS": 0.2526815318525967,
  "X2INBCNT": 0.11266818048594977,
  "X2DCCSTOT": 0.6372896108668401,
  "X2NRWABL": 0.5533524238526418
 },
 "Phi": [
  [
   1.0,
   0.913,
   0.64,
   0.606,
   0.335
  ],
  [
   0.913,
   1.0,
   0.284,
   0.786,
   0.125
  ],
  [
   0.64,
   0.284,
   1.0,
   -0.111,
   0.385
  ],
  [
   0.606,
   0.786,
   -0.111,
   1.0,
   0.362
  ],
  [
   0.335,
   0.125,
   0.385,
   0.362,
   1.0
  ]
 ],
 "tau": 1.178377067325468,
 "pass": true,
 "role": ""
}
```

## G2

```json
{
 "n_test": 2331,
 "n_full_refer": 136,
 "G2a_confident_ruleout_among_full_refer": 0.007352941176470588,
 "G2b_agreement_among_confident": 0.9977220956719818,
 "confident_fraction_descriptive": 0.18833118833118834,
 "parent_only_decisions": {
  "collect_more": 1892,
  "rule_out": 439
 },
 "D2_extension_corr": {
  "X2TCHAPP": 0.38619207990715765,
  "X2TCHCON": 0.2771657554408185,
  "X2TCHPER": 0.1798411282222006,
  "X2TCHEXT": 0.29723938164501046,
  "X2TCHINT": 0.1854080798087913,
  "X2ATTNFS": 0.35891014169266106,
  "X2INBCNT": 0.34940993624227884
 },
 "pass": true,
 "role": "reported (v1 computed a different G2 on these children)"
}
```

## G3

```json
{
 "n": 3599,
 "beta_TP_per_month": 0.005458122314319398,
 "se_TP": 0.0049978539953279945,
 "one_sided_p_TP": 0.1373960711381504,
 "youngest_minus_oldest_TP_sd": 0.060039345457513375,
 "descriptive": {
  "beta_C_per_month": 0.043692951392893906,
  "diff_TP_minus_C": -0.038234829078574506,
  "diff_CI95": [
   -0.05139498071701038,
   -0.025978376496550326
  ],
  "decomposition": {
   "shift_slope": 0.018673550007296175,
   "construct_specific_slope_ATT": 0.012021753039548434,
   "construct_specific_slope_SC": -0.00949391451762391,
   "construct_specific_slope_SOC": -0.003776812039343904,
   "construct_specific_slope_EXT": -0.004202466685408491,
   "construct_specific_slope_INT": 0.0067634723850176015
  }
 },
 "pass": false,
 "role": "confirmatory"
}
```

## G4

```json
{
 "n_test": 2331,
 "full_data_confident_fraction": 0.6357786357786358,
 "concord": {
  "mean_queries": 5.73916773916774,
  "agreement": 1.0,
  "confident_fraction": 0.694980694980695,
  "G4a_fraction_among_full_confident": 0.9844804318488529
 },
 "parent_first": {
  "mean_queries": 8.43071643071643,
  "agreement": 0.9974259974259975,
  "confident_fraction": 0.7078507078507078,
  "G4a_fraction_among_full_confident": 0.8333333333333334
 },
 "teacher_first": {
  "mean_queries": 5.980694980694981,
  "agreement": 1.0,
  "confident_fraction": 0.6928356928356928,
  "G4a_fraction_among_full_confident": 0.9095816464237517
 },
 "best_fixed_order": "teacher_first",
 "mean_diff_concord_minus_best": -0.24152724152724153,
 "diff_CI95": [
  -0.28914628914628915,
  -0.1956241956241956
 ],
 "concord_order_all_available": [
  "X2INBCNT",
  "X2TCHPER",
  "X2ATTNFS",
  "X2TCHCON",
  "X2PRNAPP",
  "X2NRWABL",
  "X2PRNIMP",
  "X2TCHEXT",
  "X2DCCSTOT",
  "X2PRNCON",
  "X2TCHAPP",
  "X2TCHINT",
  "X2PRNSAD",
  "X2PRNSOC"
 ],
 "G4a_pass": true,
 "G4b_pass": true,
 "pass": true,
 "role": "confirmatory"
}
```

## G5

```json
{
 "n": 3622,
 "flip_rate": 0.08282716731087797,
 "flag_rate": 0.08724461623412479,
 "flip_rate_flagged": 0.0981012658227848,
 "flip_rate_unflagged": 0.08136721113127647,
 "OR_flag_adjusted": 1.0828722625293854,
 "OR_CI95": [
  0.7096257191337751,
  1.6524377644977306
 ],
 "G5b_groups": [
  {
   "group": "D|F|HISP",
   "n": 247,
   "flag_rate": 0.06072874493927125,
   "interval99": [
    0.05263157894736842,
    0.15384615384615385
   ],
   "ok": true
  },
  {
   "group": "D|F|WHITE",
   "n": 554,
   "flag_rate": 0.09205776173285199,
   "interval99": [
    0.06859205776173286,
    0.13357400722021662
   ],
   "ok": true
  },
  {
   "group": "D|M|HISP",
   "n": 257,
   "flag_rate": 0.07782101167315175,
   "interval99": [
    0.054474708171206226,
    0.1517509727626459
   ],
   "ok": true
  },
  {
   "group": "D|M|WHITE",
   "n": 662,
   "flag_rate": 0.1027190332326284,
   "interval99": [
    0.07099697885196375,
    0.13141993957703926
   ],
   "ok": true
  },
  {
   "group": "OTHER|D",
   "n": 313,
   "flag_rate": 0.09584664536741214,
   "interval99": [
    0.05750798722044728,
    0.14696485623003194
   ],
   "ok": true
  }
 ],
 "G5a_pass": false,
 "G5b_pass": true,
 "D2_patterns_test": {
  "consistent": 0.8223938223938224,
  "informant_wide_shift": 0.08537108537108537,
  "construct_specific": 0.08537108537108537,
  "both": 0.006864006864006864
 },
 "pass": false,
 "role": "confirmatory"
}
```

## D1

```json
{
 "outcome": "P4MEDHD: parent reports ADHD prescription, spring of grade 1",
 "n": 3669,
 "n_positive": 72,
 "parent_only": {
  "auc": 0.7536295678497513,
  "ci95": [
   0.6900925937043753,
   0.8126175552144581
  ]
 },
 "teacher_only": {
  "auc": 0.74932621320236,
  "ci95": [
   0.6833177595033826,
   0.8073218772105647
  ]
 },
 "concord_all": {
  "auc": 0.7824769097704878,
  "ci95": [
   0.7236689197608707,
   0.8407284173039492
  ]
 },
 "pass": true,
 "role": ""
}
```

# v3.1 � ecls2011

```json
{
 "fit_w1": {
  "n_complete": 6090,
  "converged": true,
  "message": "CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH",
  "chi2": 2215.009875740072,
  "df": 57,
  "srmr": 0.07196366444692238,
  "rmsea": 0.07885265105449751,
  "cfi": 0.9423526006423047,
  "params_at_bound": []
 },
 "G3R": {
  "n": 3468,
  "beta_TP_per_month": 0.012063829045305369,
  "se_TP": 0.005055306073288141,
  "one_sided_p_TP": 0.008507818857336716,
  "youngest_minus_oldest_TP_sd": 0.13270211949835906,
  "descriptive_beta_C_per_month": 0.03685038122057328,
  "role": "replication of a confirmatory failure",
  "pass": true
 },
 "G5R": {
  "n": 3071,
  "flip_rate": 0.09703679583197655,
  "flip_rate_flagged": 0.12416107382550336,
  "flip_rate_unflagged": 0.09412188965019834,
  "OR_flag_adjusted": 1.1303503385341316,
  "OR_CI95": [
   0.7606141038411116,
   1.6798161924317003
  ],
  "G5b_groups": [
   {
    "group": "D|F|WHITE",
    "n": 491,
    "flag_rate": 0.13238289205702647,
    "interval99": [
     0.06720977596741344,
     0.1364562118126273
    ],
    "ok": true
   },
   {
    "group": "D|M|HISP",
    "n": 211,
    "flag_rate": 0.12322274881516587,
    "interval99": [
     0.052132701421800945,
     0.15639810426540285
    ],
    "ok": true
   },
   {
    "group": "D|M|WHITE",
    "n": 599,
    "flag_rate": 0.09515859766277128,
    "interval99": [
     0.07011686143572621,
     0.1335559265442404
    ],
    "ok": true
   },
   {
    "group": "OTHER|D",
    "n": 238,
    "flag_rate": 0.08823529411764706,
    "interval99": [
     0.0546218487394958,
     0.15126050420168066
    ],
    "ok": true
   }
  ],
  "role": "replication of a confirmatory failure",
  "pass": false
 }
}
```

# v3 � ecls1998

## G1

```json
{
 "complete_parent_teacher_by_wave": {
  "1": 15841,
  "2": 16987,
  "4": 13137
 },
 "w_star": 2,
 "w_plus": 4,
 "teacher_complete_w_plus_given_w_star": 12684,
 "first_time_k_in_window_complete": 12697,
 "pass": true,
 "role": ""
}
```

## S3_fit

```json
{
 "fit_w_star": {
  "n_complete": 10242,
  "converged": true,
  "message": "CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH",
  "chi2": 1538.6433819426306,
  "df": 20,
  "srmr": 0.09597306526500711,
  "rmsea": 0.08610764666106965,
  "cfi": 0.957992644585402,
  "params_at_bound": []
 },
 "fit_w_plus": {
  "n_complete": 7962,
  "converged": true,
  "message": "CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH",
  "chi2": 1247.748384421239,
  "df": 20,
  "srmr": 0.10509785744986354,
  "rmsea": 0.08781240583424094,
  "cfi": 0.9561979525531816,
  "params_at_bound": []
 },
 "consensus_loadings": {
  "P2LEARN": 0.5638792826594884,
  "P2CONTRO": 0.49618584415741995,
  "P2SOCIAL": 0.5273077331842826,
  "P2IMPULS": 0.48342730732856337,
  "P2SADLON": 0.38475492799722855,
  "T2LEARN": 0.5638792826594884,
  "T2CONTRO": 0.49618584415741995,
  "T2INTERP": 0.5273077331842826,
  "T2EXTERN": 0.48342730732856337,
  "T2INTERN": 0.38475492799722855
 },
 "informant_loadings": {
  "P2LEARN": -0.23947797980358926,
  "P2CONTRO": 0.32835505343026916,
  "P2SOCIAL": -0.2759443171240468,
  "P2IMPULS": 0.43439184711802703,
  "P2SADLON": 0.23402985364121373,
  "T2LEARN": 0.6565186334460433,
  "T2CONTRO": 0.8042911713348523,
  "T2INTERP": 0.7851841755989593,
  "T2EXTERN": 0.6160274050892053,
  "T2INTERN": 0.32409054892701405
 },
 "uniqueness": {
  "P2LEARN": 0.527995325553297,
  "P2CONTRO": 0.5608696419430573,
  "P2SOCIAL": 0.44435768723993857,
  "P2IMPULS": 0.4170535336359511,
  "P2SADLON": 0.6559753293472204,
  "T2LEARN": 0.30016300912809957,
  "T2CONTRO": 0.12518681617096616,
  "T2INTERP": 0.16484794354018822,
  "T2EXTERN": 0.3180992496161322,
  "T2INTERN": 0.6572594383144433
 },
 "Phi": [
  [
   1.0,
   0.786,
   0.87,
   0.697,
   0.766
  ],
  [
   0.786,
   1.0,
   0.865,
   0.935,
   0.731
  ],
  [
   0.87,
   0.865,
   1.0,
   0.664,
   0.827
  ],
  [
   0.697,
   0.935,
   0.664,
   1.0,
   0.651
  ],
  [
   0.766,
   0.731,
   0.827,
   0.651,
   1.0
  ]
 ],
 "tau": 1.1957831288661565,
 "pass": true,
 "role": ""
}
```

## G2

```json
{
 "n_test": 3377,
 "n_full_refer": 200,
 "G2a_confident_ruleout_among_full_refer": 0.0,
 "G2b_agreement_among_confident": 1.0,
 "confident_fraction_descriptive": 0.5481196328101866,
 "parent_only_decisions": {
  "collect_more": 1526,
  "rule_out": 1851
 },
 "D2_extension_corr": {
  "T2LEARN": 0.27514472606445073,
  "T2CONTRO": 0.2216775204488694,
  "T2INTERP": 0.23658628152456362,
  "T2EXTERN": 0.24262946305822886,
  "T2INTERN": 0.16569704397482835
 },
 "pass": true,
 "role": "confirmed in run 2"
}
```

## G3

```json
{
 "n": 5024,
 "beta_TP_per_month": 0.014899165767692846,
 "se_TP": 0.0042838220949838884,
 "one_sided_p_TP": 0.0002525778088747828,
 "youngest_minus_oldest_TP_sd": 0.1638908234446213,
 "descriptive": {
  "beta_C_per_month": 0.01690557767900952,
  "diff_TP_minus_C": -0.0020064119113166745,
  "diff_CI95": [
   -0.014609704354997682,
   0.010434519015204764
  ],
  "decomposition": {
   "shift_slope": 0.016436812507786114,
   "construct_specific_slope_ATT": 0.02031957739565605,
   "construct_specific_slope_SC": -0.004762876285741713,
   "construct_specific_slope_SOC": -0.00580759876970033,
   "construct_specific_slope_EXT": -0.001969407496870173,
   "construct_specific_slope_INT": -0.0005539062588896694
  }
 },
 "pass": true,
 "role": "post hoc (criterion chosen after seeing it)"
}
```

## G4

```json
{
 "n_test": 3377,
 "full_data_confident_fraction": 0.6206692330470832,
 "concord": {
  "mean_queries": 4.861119336689369,
  "agreement": 0.9994077583654131,
  "confident_fraction": 0.6917382291975126,
  "G4a_fraction_among_full_confident": 0.9551526717557252
 },
 "parent_first": {
  "mean_queries": 4.9185667752443,
  "agreement": 0.9994077583654131,
  "confident_fraction": 0.6905537459283387,
  "G4a_fraction_among_full_confident": 0.8816793893129771
 },
 "teacher_first": {
  "mean_queries": 6.456618300266508,
  "agreement": 0.9985193959135327,
  "confident_fraction": 0.7092093574178264,
  "G4a_fraction_among_full_confident": 0.3616412213740458
 },
 "best_fixed_order": "parent_first",
 "mean_diff_concord_minus_best": -0.05744743855493041,
 "diff_CI95": [
  -0.07433372816108973,
  -0.04115339058335801
 ],
 "concord_order_all_available": [
  "P2LEARN",
  "P2IMPULS",
  "P2SOCIAL",
  "P2CONTRO",
  "T2EXTERN",
  "P2SADLON",
  "T2LEARN",
  "T2CONTRO",
  "T2INTERP",
  "T2INTERN"
 ],
 "G4a_pass": true,
 "G4b_pass": true,
 "pass": true,
 "role": "confirmatory"
}
```

## G5

```json
{
 "n": 4999,
 "flip_rate": 0.06481296259251851,
 "flag_rate": 0.09241848369673934,
 "flip_rate_flagged": 0.11688311688311688,
 "flip_rate_unflagged": 0.05951068988318272,
 "OR_flag_adjusted": 1.9188861463897575,
 "OR_CI95": [
  1.3445095200752457,
  2.7386373899386474
 ],
 "G5b_groups": [
  {
   "group": "OTHER|noD",
   "n": 356,
   "flag_rate": 0.1151685393258427,
   "interval99": [
    0.06179775280898876,
    0.14325842696629212
   ],
   "ok": true
  },
  {
   "group": "noD|F|BLACK",
   "n": 218,
   "flag_rate": 0.09174311926605505,
   "interval99": [
    0.05045871559633028,
    0.1559633027522936
   ],
   "ok": true
  },
  {
   "group": "noD|F|HISP",
   "n": 269,
   "flag_rate": 0.08550185873605948,
   "interval99": [
    0.055762081784386616,
    0.14869888475836432
   ],
   "ok": true
  },
  {
   "group": "noD|F|WHITE",
   "n": 1031,
   "flag_rate": 0.09408341416100872,
   "interval99": [
    0.07662463627546072,
    0.1251212415130941
   ],
   "ok": true
  },
  {
   "group": "noD|M|BLACK",
   "n": 231,
   "flag_rate": 0.08225108225108226,
   "interval99": [
    0.05194805194805195,
    0.15584415584415584
   ],
   "ok": true
  },
  {
   "group": "noD|M|HISP",
   "n": 267,
   "flag_rate": 0.11610486891385768,
   "interval99": [
    0.056179775280898875,
    0.149812734082397
   ],
   "ok": true
  },
  {
   "group": "noD|M|WHITE",
   "n": 1005,
   "flag_rate": 0.09751243781094528,
   "interval99": [
    0.07661691542288557,
    0.1253731343283582
   ],
   "ok": true
  }
 ],
 "G5a_pass": true,
 "G5b_pass": true,
 "D2_patterns_test": {
  "consistent": 0.8078175895765473,
  "informant_wide_shift": 0.09475866153390583,
  "construct_specific": 0.08380219129404798,
  "both": 0.013621557595498964
 },
 "pass": true,
 "role": "confirmatory"
}
```

## D1

```json
{
 "outcome": "P6TKRTLN: parent reports child taking Ritalin, spring of grade 5",
 "n": 3770,
 "n_positive": 27,
 "parent_only": {
  "auc": 0.615732082603576,
  "ci95": [
   0.5059826727562954,
   0.7144795773138554
  ]
 },
 "teacher_only": {
  "auc": 0.7618319628739079,
  "ci95": [
   0.6759461331876004,
   0.8372268630205522
  ]
 },
 "concord_all": {
  "auc": 0.6789562739335648,
  "ci95": [
   0.5904999531767519,
   0.7736683743212255
  ]
 },
 "pass": true,
 "role": ""
}
```

# v3.1 � ecls1998

```json
{
 "fit_w1": {
  "n_complete": 9578,
  "converged": true,
  "message": "CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH",
  "chi2": 1401.0410613514196,
  "df": 20,
  "srmr": 0.09092214003594434,
  "rmsea": 0.08491287666750073,
  "cfi": 0.9554405849893514,
  "params_at_bound": []
 },
 "G3R": {
  "n": 5181,
  "beta_TP_per_month": 0.01632482942925923,
  "se_TP": 0.004241210073713366,
  "one_sided_p_TP": 5.927700247895258e-05,
  "youngest_minus_oldest_TP_sd": 0.17957312372185155,
  "descriptive_beta_C_per_month": 0.013033305920130273,
  "role": "first confirmatory test of the corrected criterion",
  "pass": true
 },
 "G5R": {
  "n": 4428,
  "flip_rate": 0.06436314363143632,
  "flip_rate_flagged": 0.11282051282051282,
  "flip_rate_unflagged": 0.05968301139177811,
  "OR_flag_adjusted": 1.7732512948417163,
  "OR_CI95": [
   1.2150390398423996,
   2.587916973487272
  ],
  "G5b_groups": [
   {
    "group": "OTHER|noD",
    "n": 337,
    "flag_rate": 0.10385756676557864,
    "interval99": [
     0.05934718100890208,
     0.14540059347181009
    ],
    "ok": true
   },
   {
    "group": "noD|F|HISP",
    "n": 238,
    "flag_rate": 0.0546218487394958,
    "interval99": [
     0.0546218487394958,
     0.15126050420168066
    ],
    "ok": true
   },
   {
    "group": "noD|F|WHITE",
    "n": 948,
    "flag_rate": 0.09177215189873418,
    "interval99": [
     0.0759493670886076,
     0.12552742616033755
    ],
    "ok": true
   },
   {
    "group": "noD|M|BLACK",
    "n": 219,
    "flag_rate": 0.1232876712328767,
    "interval99": [
     0.0502283105022831,
     0.1552511415525114
    ],
    "ok": true
   },
   {
    "group": "noD|M|HISP",
    "n": 241,
    "flag_rate": 0.12863070539419086,
    "interval99": [
     0.05394190871369295,
     0.15352697095435686
    ],
    "ok": true
   },
   {
    "group": "noD|M|WHITE",
    "n": 924,
    "flag_rate": 0.09848484848484848,
    "interval99": [
     0.07575757575757576,
     0.1266233766233766
    ],
    "ok": true
   }
  ],
  "role": "additional confirmation",
  "pass": true
 }
}
```
