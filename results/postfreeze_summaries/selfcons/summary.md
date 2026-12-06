# Self-consistency summary (post-freeze, exploratory; 2,000-pair sample, see RULES.md)

## Arm P: production settings (T=0, seed 0), 3 repeats, shuffled order/concurrency

| field | n used | all 3 reps identical [CI] | mean pairwise agree | Fleiss kappa [CI] | majority=stored | no majority | reps vs stored agree (r1/r2/r3) | kappa vs stored (r1/r2/r3) |
|---|---|---|---|---|---|---|---|---|
| A_stance_final | 2000 | 0.926 [0.914,0.938] | 0.949 | 0.876 [0.859,0.894] | 0.954 | 8 | 0.944/0.950/0.953 | 0.861/0.876/0.883 |
| A1_stance | 2000 | 0.997 [0.994,0.999] | 0.998 | 0.994 [0.990,0.998] | 0.999 | 0 | 0.997/0.999/0.998 | 0.992/0.998/0.995 |
| A2_stance | 553 | 0.743 [0.707,0.778] | 0.824 | 0.691 [0.646,0.731] | 0.843 | 8 | 0.805/0.826/0.839 | 0.659/0.696/0.718 |
| A_affect | 2000 | 0.996 [0.993,0.999] | 0.997 | 0.989 [0.980,0.996] | 0.999 | 0 | 0.998/0.998/0.998 | 0.992/0.992/0.992 |
| A3_agreement | 2000 | 0.996 [0.993,0.999] | 0.997 | 0.993 [0.989,0.998] | 0.999 | 0 | 0.997/0.998/0.997 | 0.993/0.994/0.993 |
| B_agreement | 2000 | 0.983 [0.977,0.988] | 0.988 | 0.980 [0.973,0.986] | 0.993 | 0 | 0.992/0.988/0.993 | 0.985/0.978/0.987 |
| B_emotional_charge | 2000 | 0.983 [0.977,0.988] | 0.988 | 0.982 [0.976,0.987] | 0.989 | 0 | 0.989/0.989/0.987 | 0.983/0.983/0.979 |
| B_hostility | 2000 | 0.973 [0.966,0.980] | 0.982 | 0.968 [0.959,0.976] | 0.989 | 0 | 0.985/0.980/0.989 | 0.972/0.964/0.979 |
| B_personal_attack | 2000 | 0.997 [0.994,0.999] | 0.998 | 0.983 [0.969,0.995] | 0.998 | 0 | 0.998/0.997/0.997 | 0.985/0.974/0.978 |

Per class (stored label): share of repeat labels equal to the stored label, and share of pairs whose 3 repeats are all identical

- A_stance_final: democratic (n=291) 0.860/0.797; dont_know (n=1498) 0.987/0.983; republican (n=211) 0.799/0.701
- A1_stance: democratic (n=494) 0.996/0.994; dont_know (n=1441) 0.999/0.999; republican (n=65) 0.990/0.969
- A2_stance: democratic (n=289) 0.865/0.799; dont_know (n=55) 0.679/0.582; republican (n=209) 0.804/0.708
- A_affect: no (n=1726) 0.999/0.997; yes (n=274) 0.993/0.989
- A3_agreement: dont_know (n=59) 0.977/0.983; no (n=1473) 0.999/0.998; yes (n=468) 0.993/0.991
- B_agreement: agree (n=658) 0.993/0.986; disagree (n=1110) 0.990/0.986; neutral (n=232) 0.983/0.957
- B_emotional_charge: high (n=365) 0.992/0.992; low (n=841) 0.992/0.988; medium (n=794) 0.982/0.972
- B_hostility: mild (n=467) 0.965/0.944; none (n=1204) 0.990/0.983; strong (n=329) 0.992/0.979
- B_personal_attack: False (n=1852) 0.999/0.998; True (n=148) 0.973/0.980

## Arm S: temperature 0.7, seeds 101-103

| field | n used | all 3 reps identical [CI] | mean pairwise agree | Fleiss kappa [CI] | majority=stored | no majority | reps vs stored agree (r1/r2/r3) | kappa vs stored (r1/r2/r3) |
|---|---|---|---|---|---|---|---|---|
| A_stance_final | 2000 | 0.621 [0.599,0.641] | 0.733 | 0.405 [0.379,0.432] | 0.820 | 82 | 0.783/0.789/0.797 | 0.507/0.511/0.510 |
| A1_stance | 2000 | 0.534 [0.513,0.556] | 0.672 | 0.355 [0.329,0.382] | 0.801 | 104 | 0.751/0.741/0.769 | 0.477/0.455/0.493 |
| A2_stance | 250 | 0.584 [0.520,0.640] | 0.707 | 0.494 [0.421,0.561] | 0.780 | 12 | 0.756/0.784/0.736 | 0.573/0.630/0.543 |
| A_affect | 2000 | 0.738 [0.718,0.757] | 0.821 | 0.423 [0.387,0.459] | 0.908 | 26 | 0.865/0.880/0.869 | 0.534/0.559/0.505 |
| A3_agreement | 2000 | 0.664 [0.644,0.684] | 0.768 | 0.527 [0.501,0.555] | 0.873 | 52 | 0.834/0.833/0.823 | 0.628/0.631/0.610 |
| B_agreement | 2000 | 0.598 [0.576,0.619] | 0.720 | 0.538 [0.513,0.563] | 0.847 | 70 | 0.786/0.802/0.805 | 0.639/0.667/0.668 |
| B_emotional_charge | 2000 | 0.606 [0.585,0.629] | 0.733 | 0.582 [0.558,0.605] | 0.863 | 27 | 0.809/0.807/0.812 | 0.699/0.698/0.703 |
| B_hostility | 2000 | 0.622 [0.602,0.643] | 0.734 | 0.525 [0.500,0.549] | 0.821 | 82 | 0.786/0.786/0.799 | 0.618/0.617/0.640 |
| B_personal_attack | 2000 | 0.931 [0.920,0.942] | 0.954 | 0.672 [0.621,0.719] | 0.974 | 0 | 0.967/0.964/0.966 | 0.755/0.742/0.753 |

Per class (stored label): share of repeat labels equal to the stored label, and share of pairs whose 3 repeats are all identical

- A_stance_final: democratic (n=291) 0.614/0.347; dont_know (n=1498) 0.858/0.721; republican (n=211) 0.551/0.284
- A1_stance: democratic (n=494) 0.641/0.322; dont_know (n=1441) 0.794/0.612; republican (n=65) 0.728/0.431
- A2_stance: democratic (n=127) 0.832/0.677; dont_know (n=23) 0.652/0.348; republican (n=100) 0.690/0.520
- A_affect: no (n=1726) 0.899/0.780; yes (n=274) 0.698/0.467
- A3_agreement: dont_know (n=59) 0.689/0.424; no (n=1473) 0.840/0.678; yes (n=468) 0.814/0.652
- B_agreement: agree (n=658) 0.809/0.612; disagree (n=1110) 0.801/0.608; neutral (n=232) 0.754/0.504
- B_emotional_charge: high (n=365) 0.815/0.603; low (n=841) 0.862/0.735; medium (n=794) 0.751/0.471
- B_hostility: mild (n=467) 0.552/0.283; none (n=1204) 0.890/0.770; strong (n=329) 0.765/0.562
- B_personal_attack: False (n=1852) 0.981/0.957; True (n=148) 0.775/0.615

## Arm Q: paraphrased prompts, T=0, 1 repeat

| field | n used | Q vs stored agree | kappa |
|---|---|---|---|
| A_stance_final | 2000 | 0.841 | 0.511 |
| A1_stance | 2000 | 0.833 | 0.516 |
| A2_stance | 250 | 0.836 | 0.681 |
| A_affect | 2000 | 0.928 | 0.714 |
| A3_agreement | 2000 | 0.875 | 0.638 |
| B_agreement | 2000 | 0.927 | 0.869 |
| B_emotional_charge | 2000 | 0.949 | 0.920 |
| B_hostility | 2000 | 0.903 | 0.823 |
| B_personal_attack | 2000 | 0.987 | 0.905 |

Per class (stored label): share of repeat labels equal to the stored label, and share of pairs whose 3 repeats are all identical

- A_stance_final: democratic (n=291) 0.464; dont_know (n=1498) 0.989; republican (n=211) 0.308
- A1_stance: democratic (n=494) 0.423; dont_know (n=1441) 0.992; republican (n=65) 0.431
- A2_stance: democratic (n=150) 0.900; dont_know (n=14) 0.643; republican (n=86) 0.756
- A_affect: no (n=1726) 0.948; yes (n=274) 0.807
- A3_agreement: dont_know (n=59) 0.237; no (n=1473) 0.992; yes (n=468) 0.590
- B_agreement: agree (n=658) 0.889; disagree (n=1110) 0.979; neutral (n=232) 0.784
- B_emotional_charge: high (n=365) 0.964; low (n=841) 0.958; medium (n=794) 0.932
- B_hostility: mild (n=467) 0.777; none (n=1204) 0.955; strong (n=329) 0.891
- B_personal_attack: False (n=1852) 0.990; True (n=148) 0.946

## A3 vs B (A3 yes/no/dont_know mapped to agree/disagree/neutral)

- Arm P: stored match 0.647, kappa 0.309; repeats (match/kappa): r1 0.646/0.308 (n=2000), r2 0.644/0.307 (n=2000), r3 0.646/0.310 (n=2000); of stored mismatches, share that match in the repeat: 0.013/0.016/0.013; of stored matches, share that no longer match: 0.009/0.012/0.008; match status not constant across stored+repeats: 0.022 (n=2000)
- Arm S: stored match 0.647, kappa 0.309; repeats (match/kappa): r1 0.571/0.243 (n=2000), r2 0.562/0.237 (n=2000), r3 0.579/0.252 (n=2000); of stored mismatches, share that match in the repeat: 0.271/0.232/0.271; of stored matches, share that no longer match: 0.265/0.258/0.253; match status not constant across stored+repeats: 0.525 (n=2000)
- Arm Q: stored match 0.647, kappa 0.309; repeats (match/kappa): r1 0.653/0.237 (n=2000); of stored mismatches, share that match in the repeat: 0.239; of stored matches, share that no longer match: 0.121; match status not constant across stored+repeats: 0.163 (n=2000)

## Invalid / too_long outputs and call counts


calls stored: A|P|A1 6000; A|P|A2 1674; A|P|A3 6000; A|Q|A1 2000; A|Q|A2 262; A|Q|A3 2000; A|S|A1 6000; A|S|A2 2168; A|S|A3 6000; B|P|B 6000; B|Q|B 2000; B|S|B 6000