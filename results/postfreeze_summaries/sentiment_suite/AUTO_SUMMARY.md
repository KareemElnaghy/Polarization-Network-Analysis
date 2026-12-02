# AUTO_SUMMARY (machine-written by chain.py; REPORT.md is the human-readable report)

## Spearman with ground-truth series (51 full weeks)

Empty DataFrame
Columns: []
Index: []

## Event tests, tier-1 weeks, p values (all weeks)

test                       1_mean_diff  2_jump_t  3_jump_t+1
series                                                      
level: rob_neg                   0.721     0.538       0.092
level: rob_signed                0.279     0.015       0.092
level: tox_high                  0.714     0.282       0.464
level: tox_mean                  0.680     0.224       0.333
level: vader_mean                0.585     0.030       0.279
level: vader_neg                 0.253     0.008       0.382
rob_neg abs gap excess           0.543     0.207       0.314
rob_neg_polarization             0.976     0.669       0.890
rob_signed abs gap excess        0.688     0.238       0.938
roberta_polarization             0.986     0.820       0.781
tox_high abs gap excess          0.068     0.148       0.226
tox_high_polarization            0.459     0.281       0.593
tox_mean abs gap excess          0.067     0.144       0.210
toxicity_polarization            0.297     0.240       0.980
vader_mean abs gap excess        0.039     0.018       0.678
vader_neg abs gap excess         0.108     0.271       0.803
vader_neg_polarization           0.403     0.477       0.180
vader_polarization               0.329     0.581       0.872

## Split-half reliability (Spearman-Brown, unsmoothed)

kind                       change  level
series                                  
level: rob_neg              0.607  0.925
level: rob_signed           0.710  0.937
level: tox_high             0.478  0.901
level: tox_mean             0.626  0.944
level: vader_mean           0.898  0.982
level: vader_neg            0.917  0.976
rob_neg abs gap excess     -0.607 -0.142
rob_neg_polarization       -0.089 -0.111
rob_signed abs gap excess  -0.124 -0.134
roberta_polarization       -0.024 -0.023
tox_high abs gap excess     0.088 -0.234
tox_high_polarization       0.402  0.270
tox_mean abs gap excess     0.156  0.090
toxicity_polarization       0.411  0.177
vader_mean abs gap excess   0.142  0.251
vader_neg abs gap excess    0.267  0.145
vader_neg_polarization      0.633  0.491
vader_polarization          0.753  0.684

