# Ground truth #2 v3: pilot report

Generated 2026-11-24T21:29:04. Pilot weeks: 2016-04-25 (venue edge count 240,627, nearest the median 240,627 of the 51 full weeks), 2016-09-26 (first general-election debate), 2016-11-07 (election week).

## 1. Inputs
- Dictionary loaded: data\external\simchon_osf\final_dict.csv (205 entries, 0 wildcard entries; 7 entries can never match the letters-and-apostrophes tokeniser: gun-control, anti-gun, anti-abortion, pro-gun, man-made, global-warming, 2a)
- 2016-04-25: raw ids matched for 100.00% of 240,627 venue edges; controversiality=1 share among all venue replies 0.1086; active authors politics 38,226, PoliticalDiscussion 5,189
- 2016-09-26: raw ids matched for 100.00% of 340,509 venue edges; controversiality=1 share among all venue replies 0.0528; active authors politics 59,608, PoliticalDiscussion 6,534
- 2016-11-07: raw ids matched for 100.00% of 623,219 venue edges; controversiality=1 share among all venue replies 0.0331; active authors politics 112,466, PoliticalDiscussion 9,596
- extraction 2016-04: 3,929,664 raw lines, 1,559,765 venue comments kept, 2.7 min
- extraction 2016-05: 3,618,207 raw lines, 1,483,867 venue comments kept, 2.5 min
- extraction 2016-09: 4,229,159 raw lines, 1,944,520 venue comments kept, 2.9 min
- extraction 2016-10: 5,566,298 raw lines, 2,404,560 venue comments kept, 3.4 min
- extraction 2016-11: 6,861,497 raw lines, 2,832,841 venue comments kept, 3.8 min
- controversiality field present and non-zero: yes
- Tokenisation examples (5, from the pilot weeks):
  - [politics] "Why is this even an issue? If this is the case, so what? Upvote shit you want people to see, thats how it works. Its not Bernie supports faults that there are many of them here." -> 36 tokens, matched ['shit', 'people'] (rate 0.056)
  - [politics] "I think we're kind of in agreement here. There are ton of polls about party affiliation and most put the parties at less than 30% each with democrats being a few percentage points higher than republicans.  And there absolutely are a lot of independents. Many are more inclined to regularly vote repub" -> 106 tokens, matched ['democrats', 'republicans', 'absolutely', 'republican', 'democrat', 'democrats'] (rate 0.057)
  - [politics] "Well, it's a private company, so we actually don't have any "right", but the hypocricy is what gets me.  Facebook only bans the sale and trade of "prohibited items" (firearms, muzzle loaders, BB guns, paint ball guns, replica firearm), by **individuals**.  But businesses can still sell to their hear" -> 74 tokens, matched ['firearms', 'guns', 'guns'] (rate 0.041)
  - [politics] "You're also swearing on the bits that say you can amend the constitution. " -> 13 tokens, matched ['amend', 'constitution'] (rate 0.154)
  - [politics] "I agree with u to an extent. Currently if he went third party, it'd be handing the election over to the Republican party, Bernie wouldn't want to risk that. However, I think it would be great if him and trump both ran third party and duked it out against Hillary and cruz. Would really shake up both " -> 60 tokens, matched ['republican', 'political'] (rate 0.033)

## 2. Counts per direction type (author side -> target side)

| week | L->L | L->R | R->L | R->R | flag |
|---|---|---|---|---|---|
| 2016-04-25 | 38,532 | 14,738 | 14,871 | 5,917 | ok |
| 2016-09-26 | 24,259 | 14,136 | 12,619 | 5,009 | ok |
| 2016-11-07 | 34,191 | 20,145 | 20,154 | 9,314 | ok |

## 3. Shuffled-label gaps (should be near zero)

| week | measure | null mean | null sd | null mean / (sd/sqrt(100)) | check |
|---|---|---|---|---|---|
| 2016-04-25 | dict | -3.160e-05 | 4.489e-04 | -0.70 | ok |
| 2016-04-25 | contro | 3.433e-04 | 0.0033 | 1.03 | ok |
| 2016-04-25 | vote | 1.294e-07 | 1.102e-05 | 0.12 | ok |
| 2016-09-26 | dict | 2.568e-05 | 4.638e-04 | 0.55 | ok |
| 2016-09-26 | contro | -9.503e-05 | 0.0027 | -0.35 | ok |
| 2016-09-26 | vote | -4.687e-08 | 1.404e-05 | -0.03 | ok |
| 2016-11-07 | dict | 1.233e-05 | 4.965e-04 | 0.25 | ok |
| 2016-11-07 | contro | 5.465e-05 | 0.0014 | 0.40 | ok |
| 2016-11-07 | vote | -7.086e-07 | 5.831e-06 | -1.22 | ok |

## 4. Real gap vs the null

| week | measure | real gap | null mean | excess | null sd | outside (2 sd) | outside 2.5-97.5% | bootstrap 95% |
|---|---|---|---|---|---|---|---|---|
| 2016-04-25 | dict | 0.0018 | -3.160e-05 | 0.0018 | 4.489e-04 | True | True | [7.418e-04, 0.0028] |
| 2016-04-25 | contro | 0.0157 | 3.433e-04 | 0.0154 | 0.0033 | True | True | [0.0097, 0.0220] |
| 2016-04-25 | vote | -9.012e-05 | 1.294e-07 | -9.025e-05 | 1.102e-05 | True | True | [-1.141e-04, -6.430e-05] |
| 2016-09-26 | dict | 3.463e-05 | 2.568e-05 | 8.948e-06 | 4.638e-04 | False | False | [-9.746e-04, 0.0011] |
| 2016-09-26 | contro | -0.0067 | -9.503e-05 | -0.0066 | 0.0027 | True | True | [-0.0127, 9.018e-05] |
| 2016-09-26 | vote | -9.784e-05 | -4.687e-08 | -9.779e-05 | 1.404e-05 | True | True | [-1.167e-04, -8.049e-05] |
| 2016-11-07 | dict | 0.0011 | 1.233e-05 | 0.0011 | 4.965e-04 | True | True | [6.259e-05, 0.0019] |
| 2016-11-07 | contro | 0.0075 | 5.465e-05 | 0.0074 | 0.0014 | True | True | [0.0045, 0.0103] |
| 2016-11-07 | vote | -4.425e-05 | -7.086e-07 | -4.355e-05 | 5.831e-06 | True | True | [-5.693e-05, -3.437e-05] |

## 5. Dictionary rate: shared venue vs r/NeutralPolitics (edges)

| week | venue (all replies) | same-side mean | cross-side mean | r/NeutralPolitics | NP replies |
|---|---|---|---|---|---|
| 2016-04-25 | 0.0258 | 0.0256 | 0.0274 | 0.0271 | 681 |
| 2016-09-26 | 0.0247 | 0.0252 | 0.0252 | 0.0154 | 2,115 |
| 2016-11-07 | 0.0285 | 0.0282 | 0.0293 | 0.0189 | 2,085 |

## 6. Time

- analysis time per week: 2016-04-25 11 s, 2016-09-26 10 s, 2016-11-07 17 s; peak worker memory 1.62 GB
- extraction: 0.32 s per MB of bz2 per worker
- full-run estimate: extraction of 8 remaining months about 3 min (up to 12 workers), analysis of 53 weeks about 3 min (5 weeks at a time); total about 6 min -> ETA Tue 21:34

## Check summary
- null near zero in all pilot cells: True
- pilot weeks outside the null per measure: {'dict': 2, 'contro': 3, 'vote': 3}
- any direction count under 200: False

Failed checks are flagged only; the full run continues automatically.
