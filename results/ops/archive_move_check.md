# archive/ move check (2026-12-02 15:33:57)

Compared every file deleted under archive/ (against HEAD 5b52b19) with `sna-ubuntu:~/project_archive_from_windows/archive` by SHA-256 and size.
A file matches if the 4080 copy equals the committed bytes, or the bytes a Windows checkout writes for it (CRLF line endings, core.autocrlf=true).

- deleted files checked: 326
- DIFFERENT: 8
- match (Windows checkout, CRLF): 241
- match (git blob): 77
- files on the 4080 under archive/: 6943 (includes untracked material that git never held)
- **result: 8 DO NOT MATCH - nothing committed**

## Not matching
| path | result | blob size | checkout size | 4080 size |
|---|---|---|---|---|
| archive/docs/LOG.md | DIFFERENT | 7717 | 7752 | 7740 |
| archive/docs/decisions.md | DIFFERENT | 13481 | 13587 | 13516 |
| archive/docs/llm_decisions.md | DIFFERENT | 36128 | 36310 | 36257 |
| archive/presentation_context/docs/LOG.md | DIFFERENT | 7717 | 7752 | 7740 |
| archive/presentation_context/docs/decisions.md | DIFFERENT | 13481 | 13587 | 13516 |
| archive/presentation_context/docs/llm_decisions.md | DIFFERENT | 19982 | 20044 | 20039 |
| archive/presentation_context/logs/final_evaluation.log | DIFFERENT | 5204 | 5267 | 5251 |
| archive/presentation_context/scripts/make_slide_figures.py | DIFFERENT | 5899 | 6002 | 5982 |

## Diagnosis of the non-matching files
| path | text comparison after normalising line endings | line endings |
|---|---|---|
| archive/docs/LOG.md | identical text; only line endings differ | 4080 file: 23 CRLF + 12 LF lines; blob has 0 CRLF |
| archive/docs/decisions.md | identical text; only line endings differ | 4080 file: 35 CRLF + 71 LF lines; blob has 0 CRLF |
| archive/docs/llm_decisions.md | identical text; only line endings differ | 4080 file: 129 CRLF + 53 LF lines; blob has 0 CRLF |
| archive/presentation_context/docs/LOG.md | identical text; only line endings differ | 4080 file: 23 CRLF + 12 LF lines; blob has 0 CRLF |
| archive/presentation_context/docs/decisions.md | identical text; only line endings differ | 4080 file: 35 CRLF + 71 LF lines; blob has 0 CRLF |
| archive/presentation_context/docs/llm_decisions.md | identical text; only line endings differ | 4080 file: 57 CRLF + 5 LF lines; blob has 0 CRLF |
| archive/presentation_context/logs/final_evaluation.log | identical text; only line endings differ | 4080 file: 47 CRLF + 16 LF lines; blob has 0 CRLF |
| archive/presentation_context/scripts/make_slide_figures.py | identical text; only line endings differ | 4080 file: 83 CRLF + 20 LF lines; blob has 0 CRLF |

## All files
| path | result | 4080 size | 4080 sha256 |
|---|---|---|---|
| archive/README.md | match (git blob) | 440 | 9ecfa7fc1fc9c812b90c296740d2516566aa41a12ad2777593ccfaf2729187f4 |
| archive/docs/LOG.md | DIFFERENT | 7740 | cc2ad2d9d4745bc7c664d1dbf5cdc6576005adb62324432cce3fdb7acdc0a56d |
| archive/docs/PRESENTATION_GUIDE.md | match (Windows checkout, CRLF) | 36653 | 61ab6509a325ce7f06d3276d6e4479caac412c732cbfad53fa0d897fde390974 |
| archive/docs/SNA_Handbook.md | match (git blob) | 70018 | 67041b749b23c58b989aef07562244d77af8e3a331e179d85f894febc200d522 |
| archive/docs/decisions.md | DIFFERENT | 13516 | 7d269a64f3192aa0ccb47e08befd2b82691a9179f2a14480c8e296d2a9f19f3e |
| archive/docs/edge_files.md | match (git blob) | 3262 | f8d7a60bf4ca1bb47eb6dd23b66ac6232f8118843eeeec8e9a4a47fb14c95bef |
| archive/docs/eval_spec.md | match (Windows checkout, CRLF) | 1410 | 37a0cf688944eb982a39b5873bd41ae003f0b9937ac6165919e6a5695ee37a35 |
| archive/docs/final_push/CLAIMS.md | match (git blob) | 5133 | d3841a780655621fe04d160748329664e089fa22523a7be3496a3d0eb159582b |
| archive/docs/final_push/HANDOFF.md | match (git blob) | 6156 | 6833ce4c6f05b1966b62c40643188bf37243ce4514494615c6b778c494566851 |
| archive/docs/final_push/MACHINES.md | match (git blob) | 4448 | 558f74d6e18e3ac6ed2ca1d0a34f2b5ddae750cdef26576606e7feb551d6b528 |
| archive/docs/final_push/PLAN.md | match (git blob) | 10928 | 0a0ac52d288b39c109dbe3774e4ebc13be93cec22e00ce00b07d74ac8837a87d |
| archive/docs/final_push/PREREG.md | match (git blob) | 8844 | 5182c9fe030fd9f9a122295cbcb3870ddab69f2d5726e522181001c560174e9c |
| archive/docs/final_push/PROJECT_FACTS.md | match (git blob) | 2323 | 8ac810735767a24bacb62062e4be6cd4f1554dd92666ceccf4d3e8da7cd5ea57 |
| archive/docs/final_push/PROMPT.md | match (git blob) | 9600 | 3df13db54ef26aac90183d1a2808aaa2922800d3f751f91968d67861b3dfb6f9 |
| archive/docs/final_push/README.md | match (git blob) | 3300 | 4e0e83224fa19d10430050d634846bea2be21714dae549d57614b32708c2b0df |
| archive/docs/final_push/SPEC_ANALYSES.md | match (git blob) | 9806 | e5bc915ae6750a7d2b917c7dcc330e894070475d218d6a30ba303d375c96b006 |
| archive/docs/final_push/SPEC_DATA_EXPANSION.md | match (git blob) | 7974 | 497d41b5cd3ba4c2f669a525c9dc5568c91bea5396aac00dfec5a7f23f6dbae3 |
| archive/docs/final_push/SPEC_ENCODER.md | match (git blob) | 8593 | a2ca241122d66eb0304a6b28bb569efcdb90820e2aecbf8f4b83503348040557 |
| archive/docs/final_push/SPEC_PIPELINE_C.md | match (git blob) | 7114 | 060e413cfacc319233f534b0e6b3805dc5f22f33b7c84d95baa44cc18f3556c7 |
| archive/docs/final_push/STATUS.md | match (git blob) | 11827 | c61fdd553fb9d05619fee2818ea24dc0c1af93eeaf0f6f424399c8fbcf18e860 |
| archive/docs/final_push/reference/SNA_Proposal.pdf | match (git blob) | 424953 | 401008e4346207ab209a650d084329d91ba1eda60da6fdfc984896df478ac88a |
| archive/docs/gt_runs_spec.md | match (git blob) | 13841 | acb4a2aa3c343a0399eb12cd590b2c537a04693bf62b0a9e5096ffe827997d4a |
| archive/docs/gt_runs_status.md | match (git blob) | 5402 | 697b90f987b2dc62d43d1bd5041ca749e679d16742b5ac8c07ad40c239b1200d |
| archive/docs/handoff_issues.md | match (Windows checkout, CRLF) | 989 | 4cf4c2cd60464ec93b06f4d8e7277884ad428b9d35e51211f02fe7408c9b7c64 |
| archive/docs/limitations.md | match (Windows checkout, CRLF) | 1563 | b0803ece98510a41b07a952f1e9bf6587845d6241610017a88dddf41dfa8cb92 |
| archive/docs/llm_decisions.md | DIFFERENT | 36257 | aa2d5c793fb7a888bed0754751bb685c2749b1dffb5631a2321c3ac452d2ec67 |
| archive/docs/midway_numbers.md | match (Windows checkout, CRLF) | 79 | b9292492928bd9f78111f37110dd407b12017357fdfaa9bd3358216146a79f25 |
| archive/docs/party_subreddits.md | match (git blob) | 2052 | f4b1b91e01d4e8b1465395741cf0c591a23de241cd22109799db334fd8a93462 |
| archive/docs/pilot_rubric.md | match (Windows checkout, CRLF) | 2856 | 410c802288b9e913cd848d52e2b505dfb76216aa692599921795c8314cfbf0c1 |
| archive/docs/prep_jobs_spec.md | match (git blob) | 23613 | 5066a78515c10df294ed7d8207c3d17caa76a6861e31c4337fe7408957939437 |
| archive/docs/proposal.pdf | match (git blob) | 424953 | 401008e4346207ab209a650d084329d91ba1eda60da6fdfc984896df478ac88a |
| archive/docs/reports/final_density_ladder.md | match (Windows checkout, CRLF) | 13189 | 37e18f3994775f5918579f1f79c0bbde05dee05a12089bd88fea558892854e54 |
| archive/docs/reports/final_phase1_interim.md | match (git blob) | 9785 | 7b20527cf02ead295101460626778e1b6ef1b48a9cd897d7d57530b0192c6943 |
| archive/docs/reports/phase_1_report.md | match (Windows checkout, CRLF) | 7183 | aa3d238292ba3e350fc7a2eeb20afec1e2f8885c903969fc03e0a8c5b8aaa48b |
| archive/docs/reports/phase_2_report.md | match (Windows checkout, CRLF) | 1069 | 628c08098108a0db5c14d174680ddba7031b8b8facb1fde0d3480c0b3fc76eb1 |
| archive/docs/reports/phase_3_report.md | match (Windows checkout, CRLF) | 3059 | f1d9fb20a31fdc2a0cf093d418d17c9dd4bd42fc66f6ad77f3d6e633b28a4e02 |
| archive/docs/reports/phase_4_report.md | match (Windows checkout, CRLF) | 4033 | dcb42d5c0361dd0665e10fc3ab6e13abbb2880804e720e137bf900f95e5801de |
| archive/docs/reports/rq1_5pct_report.md | match (Windows checkout, CRLF) | 9914 | f788993ed4a754054005238276ccb711205f81030c4a266bf09690345cf6de33 |
| archive/docs/reports/rq1_tier0_b230_report.md | match (Windows checkout, CRLF) | 1629 | 9d8a3dcdb3271f645ce484abfa933150684695afd7001ecd49865afea661a777 |
| archive/docs/reports/tier0_real_data_report.md | match (Windows checkout, CRLF) | 2249 | cc164125957ebf99dbc9cdacad96a7c2951459646381246279cb21a26ee0ed60 |
| archive/docs/synthetic_spec.md | match (Windows checkout, CRLF) | 3274 | e220e1812f79c56d1b4695af863e115976b7570558a76cbfc83c32824f5584b0 |
| archive/experiments/notebooks/.gitkeep | match (git blob) | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |
| archive/experiments/phase1_synthetic_validation/.gitkeep | match (git blob) | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |
| archive/experiments/phase2_data_pipeline_check/.gitkeep | match (git blob) | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |
| archive/experiments/phase2_data_pipeline_check/score_aware_labels.py | match (git blob) | 13870 | 65ba1c96f2f2d7d630f4b7da5597f3dee18aebba0f955d9d7c6e51570dd5fd7d |
| archive/experiments/phase2_data_pipeline_check/score_lag_scan.py | match (git blob) | 2266 | 7538b31b8464b129a9e2d3249d92ee40e8db6fe0da5c650642a3b3af57f43b2b |
| archive/experiments/phase2_data_pipeline_check/user_signal_coverage.py | match (git blob) | 9756 | 88a283c0dbc1e6efebd77eb5768758ca33d92c0f3ccc0a2b9e91cff75c00fd79 |
| archive/experiments/phase2_data_pipeline_check/weekly_and_sampling_checks.py | match (Windows checkout, CRLF) | 11731 | a4619cbbd435e591fe41055b555ad98222764988965e68e7d7c4391d0ac284cb |
| archive/experiments/rq1_pipeline_comparison/.gitkeep | match (git blob) | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |
| archive/experiments/rq2_condition_breakdown/.gitkeep | match (git blob) | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |
| archive/presentation_context/00_START_HERE.md | match (git blob) | 4867 | 770ef62c4aaabc23055ffc996764412a0b1531bbaf9bd875d4946e671af98b21 |
| archive/presentation_context/01_RQ1_findings_report.md | match (Windows checkout, CRLF) | 9914 | f788993ed4a754054005238276ccb711205f81030c4a266bf09690345cf6de33 |
| archive/presentation_context/02_storyline_and_slide_outline.md | match (Windows checkout, CRLF) | 11399 | b3f298b1e055a1c099bda26f27fd4fadd2c842516e5a71e3f15168b854b802ac |
| archive/presentation_context/03_numbers_registry.md | match (git blob) | 6044 | c3fa9aecc6263bff903316c777c86b69bdabcdbb716a443ae3e71035c3d22fe4 |
| archive/presentation_context/04_qa_and_glossary.md | match (git blob) | 6489 | ac558709bf5b7a61920c6c2b41a4f5f14fd3e8355637e053d0a3f144ea353c4c |
| archive/presentation_context/05_how_to_resume_and_reproduce.md | match (git blob) | 4722 | 20a1756250eddf88ad926008e1506c9b91f938e03c49fa829adb0d3ad75a9708 |
| archive/presentation_context/configs/llm.yaml | match (Windows checkout, CRLF) | 758 | 3da3b3390bcfc98e515d6872b3ff07cb336166fa16373f62fff006c2a1fada5e |
| archive/presentation_context/configs/pipeline_a_rules.yaml | match (Windows checkout, CRLF) | 706 | e9d3423da5a52cb66fffed2805d9f667c53ba524a1e014b2f0dff1c6e01dd3e1 |
| archive/presentation_context/configs/pipeline_b.yaml | match (Windows checkout, CRLF) | 704 | 7767b359a858977232bb52b03fed5d2c915337fae86a3d7ad1498943c4da6c9f |
| archive/presentation_context/docs/LOG.md | DIFFERENT | 7740 | cc2ad2d9d4745bc7c664d1dbf5cdc6576005adb62324432cce3fdb7acdc0a56d |
| archive/presentation_context/docs/PRESENTATION_GUIDE.md | match (Windows checkout, CRLF) | 36653 | 61ab6509a325ce7f06d3276d6e4479caac412c732cbfad53fa0d897fde390974 |
| archive/presentation_context/docs/README_repo.md | match (Windows checkout, CRLF) | 4936 | eb0a3f28336057d6eef2fe24badf751b7b3ab98492469ea0c5c90805ecea840a |
| archive/presentation_context/docs/decisions.md | DIFFERENT | 13516 | 7d269a64f3192aa0ccb47e08befd2b82691a9179f2a14480c8e296d2a9f19f3e |
| archive/presentation_context/docs/edge_files.md | match (git blob) | 3262 | f8d7a60bf4ca1bb47eb6dd23b66ac6232f8118843eeeec8e9a4a47fb14c95bef |
| archive/presentation_context/docs/eval_spec.md | match (Windows checkout, CRLF) | 1410 | 37a0cf688944eb982a39b5873bd41ae003f0b9937ac6165919e6a5695ee37a35 |
| archive/presentation_context/docs/gt_runs_spec.md | match (git blob) | 13841 | acb4a2aa3c343a0399eb12cd590b2c537a04693bf62b0a9e5096ffe827997d4a |
| archive/presentation_context/docs/gt_runs_status.md | match (git blob) | 5402 | 697b90f987b2dc62d43d1bd5041ca749e679d16742b5ac8c07ad40c239b1200d |
| archive/presentation_context/docs/handoff_issues.md | match (Windows checkout, CRLF) | 989 | 4cf4c2cd60464ec93b06f4d8e7277884ad428b9d35e51211f02fe7408c9b7c64 |
| archive/presentation_context/docs/limitations.md | match (Windows checkout, CRLF) | 1563 | b0803ece98510a41b07a952f1e9bf6587845d6241610017a88dddf41dfa8cb92 |
| archive/presentation_context/docs/llm_decisions.md | DIFFERENT | 20039 | bfc71b10313ac00788a0c8f2f3747c2ffcdbcd59c79637669a0bc103068e27ff |
| archive/presentation_context/docs/midway_numbers.md | match (Windows checkout, CRLF) | 79 | b9292492928bd9f78111f37110dd407b12017357fdfaa9bd3358216146a79f25 |
| archive/presentation_context/docs/party_subreddits.md | match (git blob) | 2052 | f4b1b91e01d4e8b1465395741cf0c591a23de241cd22109799db334fd8a93462 |
| archive/presentation_context/docs/pilot_rubric.md | match (Windows checkout, CRLF) | 2856 | 410c802288b9e913cd848d52e2b505dfb76216aa692599921795c8314cfbf0c1 |
| archive/presentation_context/docs/prep_jobs_spec.md | match (git blob) | 23613 | 5066a78515c10df294ed7d8207c3d17caa76a6861e31c4337fe7408957939437 |
| archive/presentation_context/docs/synthetic_spec.md | match (Windows checkout, CRLF) | 3274 | e220e1812f79c56d1b4695af863e115976b7570558a76cbfc83c32824f5584b0 |
| archive/presentation_context/logs/final_evaluation.log | DIFFERENT | 5251 | 719f9888c4830a5c96b3c527f4a2d6ced786e751bfa8d8ce21a28f7a22695e6e |
| archive/presentation_context/logs/overnight_supervisor.log | match (Windows checkout, CRLF) | 4023 | e067f2c4a504a9366433579ce49f943652c4bb2ea6c7af74fc1c54dcde1ed85e |
| archive/presentation_context/logs/parallel_sweep.log | match (Windows checkout, CRLF) | 1288 | db4888dedfeba38c4d05a948c98ae8bf122c2e90d3f0995fc8c244d76402c7e4 |
| archive/presentation_context/pipeline_outputs/figures/fig1_weekly_series.png | match (git blob) | 270668 | 1f4633386507b2d481506939ead2697f22c3d0ab76a9eca0f16cb7cea6a0c7e6 |
| archive/presentation_context/pipeline_outputs/figures/fig2_rho_by_pipeline.png | match (git blob) | 55492 | 1134deb29969050ee2ef2abb7fdcd704a5bfe61527336d5fa1c0746bb9fe38de |
| archive/presentation_context/pipeline_outputs/figures/fig3_delta_over_checkpoints.png | match (git blob) | 61430 | 3061f720512268656c661abbee9a6c5d772bc85cba36541d8301db3e0b0df2e6 |
| archive/presentation_context/pipeline_outputs/figures/fig4_camp_recovery.png | match (git blob) | 91164 | 008ebcf58b483b5b5ea9fe5aebd32e314cf0ed1d67a38bf063bed72130e37258 |
| archive/presentation_context/pipeline_outputs/pipelineA_final/manifest.json | match (Windows checkout, CRLF) | 1794 | 78733d9fcbbe1ead376066dd8313eb552bd34daebe37a52ccf7ec2aacad56a87 |
| archive/presentation_context/pipeline_outputs/pipelineA_final/pipelineA_weekly.png | match (git blob) | 96830 | 7d97b0dee7d4573106b5c36a5d5880911d3f5dd2124139306187576c6a36a162 |
| archive/presentation_context/pipeline_outputs/pipelineA_final/weekly_A.csv | match (Windows checkout, CRLF) | 6539 | 4ff6f08ef30480c4cec6e2691e76c24b5fbf84f5735c4af2cc28b956a06df4c3 |
| archive/presentation_context/pipeline_outputs/pipelineB_final/camp_recovery.csv | match (Windows checkout, CRLF) | 17041 | 017f553be026805e3c9bf379a790c28305530002e3bf311d6cc19c4be55687b5 |
| archive/presentation_context/pipeline_outputs/pipelineB_final/manifest.json | match (Windows checkout, CRLF) | 2309 | 33cb561b0d3abb6ecebb4ced2184e2577b1c3032eb52a8761b783cf7dff385b1 |
| archive/presentation_context/pipeline_outputs/pipelineB_final/pipelineB_weekly.png | match (git blob) | 133751 | c54ea36b06513ec24856ef56af63b2a11eb86f7fbc217b008369adfe7ff7ad11 |
| archive/presentation_context/pipeline_outputs/pipelineB_final/weekly_B.csv | match (Windows checkout, CRLF) | 38666 | 51515be811c73e05858857336cd9fb9efb9cd6b583f55dc03d769538d02448a1 |
| archive/presentation_context/reports/phase_1_report.md | match (Windows checkout, CRLF) | 7183 | aa3d238292ba3e350fc7a2eeb20afec1e2f8885c903969fc03e0a8c5b8aaa48b |
| archive/presentation_context/reports/phase_2_report.md | match (Windows checkout, CRLF) | 1069 | 628c08098108a0db5c14d174680ddba7031b8b8facb1fde0d3480c0b3fc76eb1 |
| archive/presentation_context/reports/phase_3_report.md | match (Windows checkout, CRLF) | 3059 | f1d9fb20a31fdc2a0cf093d418d17c9dd4bd42fc66f6ad77f3d6e633b28a4e02 |
| archive/presentation_context/reports/phase_4_report.md | match (Windows checkout, CRLF) | 4033 | dcb42d5c0361dd0665e10fc3ab6e13abbb2880804e720e137bf900f95e5801de |
| archive/presentation_context/reports/rq1_5pct_report.md | match (Windows checkout, CRLF) | 9914 | f788993ed4a754054005238276ccb711205f81030c4a266bf09690345cf6de33 |
| archive/presentation_context/reports/rq1_tier0_b230_report.md | match (Windows checkout, CRLF) | 1629 | 9d8a3dcdb3271f645ce484abfa933150684695afd7001ecd49865afea661a777 |
| archive/presentation_context/reports/tier0_real_data_report.md | match (Windows checkout, CRLF) | 2249 | cc164125957ebf99dbc9cdacad96a7c2951459646381246279cb21a26ee0ed60 |
| archive/presentation_context/results/ground_truth/ground_truth_weekly.csv | match (Windows checkout, CRLF) | 50196 | 10ae19864514552e40d1caae5d2a2a6e92f999ab8831172cce376ad3944133f2 |
| archive/presentation_context/results/ground_truth/gt_main_shared_full.png | match (git blob) | 326456 | 5186a85f8c9681ae59f44e6ed50008ba72a61e60346043ed561842ba4e7f9a1d |
| archive/presentation_context/results/ground_truth/gt_runs_used.yaml | match (git blob) | 2522 | 3732402ac916ff43b4ac288b86931592e04444afdeda4f0a695a3aa4e2e548f6 |
| archive/presentation_context/results/ground_truth/labels_used.yaml | match (git blob) | 792 | da5dfe3b9d14c23c4466c3bbd4c134222c27023863396da593fc3a5dfcab3f42 |
| archive/presentation_context/results/ground_truth/summary.md | match (Windows checkout, CRLF) | 6559 | 965a613c9ba6bf6299f1cf57eeefabd936488b0a3fab47b1bbccdb16b5bcd4df |
| archive/presentation_context/results/ground_truth/variants_summary.csv | match (Windows checkout, CRLF) | 618 | ae947cd8ff79b02d89f0df93c9b3cbbc94df239b9dddd2b340dae140b2cf0a25 |
| archive/presentation_context/results/ground_truth/within_camp.png | match (git blob) | 136484 | 10fe3e3513be1977cd5810511e0579e206714cd4da34eedd69a600915fcd82ab |
| archive/presentation_context/results/llm/INDEX.md | match (Windows checkout, CRLF) | 8837 | f8a9ddab54f7a6e881f0e05b1eaac61df6db0e57e422976d4d77233d864b525f |
| archive/presentation_context/results/llm/bench/bench_llama3.1_8b.log | match (Windows checkout, CRLF) | 1174 | 318012b38229992592c9fb3ad785c3eb57e5dbc90ff62f867aae9dab7859e490 |
| archive/presentation_context/results/llm/bench/frustration_cost.csv | match (Windows checkout, CRLF) | 338 | 62315aa202c4982814f1cd50ea1b8b4b1e337ed8bec917dddd9a113d70acacd1 |
| archive/presentation_context/results/llm/bench/frustration_gap.csv | match (Windows checkout, CRLF) | 1434 | edfed2fd5a40d1e10fec68506410d682009ef3758e2152646616af812c97ed32 |
| archive/presentation_context/results/llm/bench/llama3.1_8b.csv | match (Windows checkout, CRLF) | 671 | 5358a342780ee015e8a88e1696597bf5a0520ae9394ca7285e556a6ed02b14c1 |
| archive/presentation_context/results/llm/bench/llama3.1_8b_par4srv.csv | match (Windows checkout, CRLF) | 507 | 7e209f537c6b1a48e9fb1fe3b52a91242d0ffbde6719e018e6ef2595dc660db5 |
| archive/presentation_context/results/llm/bench/probs_llama3.1_8b.json | match (git blob) | 299 | cbf41e6662379ec6b746052cc11bb7054c631940dd198738439bedb371ee30c1 |
| archive/presentation_context/results/llm/bench/qwen3.5_9b-q4_K_M_smoke.csv | match (Windows checkout, CRLF) | 348 | c2599d85026a1687876423be616cd0d003b23b05bd388038612fd3a164a60682 |
| archive/presentation_context/results/llm/bench/qwen3.5_9b-q4_K_M_sweep16.csv | match (Windows checkout, CRLF) | 353 | 44e8ee23d61cc6c08c796c57d181742bb3c2d0424715d661e88b9e294a1001dd |
| archive/presentation_context/results/llm/bench/qwen3.5_9b-q4_K_M_sweep4.csv | match (Windows checkout, CRLF) | 345 | 8b391912d210f2194e55235254bfe8f1d9c2349de1104186b1925b0dc913e21f |
| archive/presentation_context/results/llm/bench/qwen3.5_9b-q4_K_M_sweep8.csv | match (Windows checkout, CRLF) | 353 | 9478267a34494240aa8efc78443b10f9ef3115d9b8a0cf849a93c5bfa351f846 |
| archive/presentation_context/results/llm/bench/validate_probs_llama3.1_8b.log | match (Windows checkout, CRLF) | 324 | bf65f4020843683d8c88f5da9b7d3653f89028a84fc93ce7c33a9d89fe84e9ec |
| archive/presentation_context/results/llm/index.csv | match (Windows checkout, CRLF) | 8753 | 5b2de86ec5cbab51f47ab4f9518368f8c1725b8ef2f1d6f33b8ec46d7fde2e78 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt1/rq1_5pct_ckpt1_correlations.csv | match (Windows checkout, CRLF) | 2293 | 33b78aa74a90eef8534541059b4d156e51c22554e56b67608aea295085a4e940 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt1/rq1_5pct_ckpt1_delta.csv | match (Windows checkout, CRLF) | 526 | ed0cee0bc81ac591a6ee1532f0ed0aad43e26a6bba2c5279fe82fb6b9a7a78fa |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt1/rq1_5pct_ckpt1_summary.json | match (Windows checkout, CRLF) | 436 | 6f79b65446261e845191435dbb4fc2de85d009630e9fd4fbb42895a2ac56d592 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt2/rq1_5pct_ckpt2_correlations.csv | match (Windows checkout, CRLF) | 2291 | f1ce00399ac9771229f36de99089d94d3541cd72bb5c032e9bb9f62d2f8c3e14 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt2/rq1_5pct_ckpt2_delta.csv | match (Windows checkout, CRLF) | 535 | 5c75a0fd6cdb658a930e5464132a5fc58dbc61c2a9086941bf30cdecaf4fe738 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt2/rq1_5pct_ckpt2_summary.json | match (Windows checkout, CRLF) | 437 | 956396014c4052d6e6c2ba2693a961e618a1904b23aa9dfab5dc7ca7b0a023ad |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt3/rq1_5pct_ckpt3_correlations.csv | match (Windows checkout, CRLF) | 2289 | a9633903ff126fc5559a8fb35c30a88a7d8c8d01d32c0cb23ebd46b77bbd7f00 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt3/rq1_5pct_ckpt3_delta.csv | match (Windows checkout, CRLF) | 529 | 9da0d8ba8dd7d96e4fd12e7c141361705aa8007ef2414317e93832cd4d254424 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt3/rq1_5pct_ckpt3_summary.json | match (Windows checkout, CRLF) | 434 | 5aa4b1973ee790fdf0068a21e14d9a1f794785d152ba02468497576fae3fd133 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt4/rq1_5pct_ckpt4_correlations.csv | match (Windows checkout, CRLF) | 2307 | 033ff0d6dc25e74962746252ee62dac279225909e23c8ddcacfe3c4fde9ef605 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt4/rq1_5pct_ckpt4_delta.csv | match (Windows checkout, CRLF) | 533 | 2dfd06902bfc663ed38eb32d142ceefaca7ced5787f0f1c7b32e741fd275a882 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_ckpt4/rq1_5pct_ckpt4_summary.json | match (Windows checkout, CRLF) | 436 | 635a5591034bba42eb0f0e02ecf8c012bd6585749198eabe4bc0e69ec88fb2b4 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_final/bootstrap_stability.txt | match (Windows checkout, CRLF) | 655 | 817dc34372a81041c51ba7ccd7a6db38f58f1448c83f235a4de496b360d5c738 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_final/partial_week_sensitivity.txt | match (Windows checkout, CRLF) | 433 | b2dcbfba553582dde554c0b703926aa738e05a970c193b1cdd1d8697fc7cb026 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_final/rq1_5pct_final_correlations.csv | match (Windows checkout, CRLF) | 2257 | 352178e39a266324c5e1556745257e318b973c97e032473b957a3b2ac7ff81b4 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_final/rq1_5pct_final_delta.csv | match (Windows checkout, CRLF) | 533 | ee6233af7734740529485805fcb13eb2eab69993bdc2599f3151e230f05a9b22 |
| archive/presentation_context/results/llm/rq1_5pct/5pct_final/rq1_5pct_final_summary.json | match (Windows checkout, CRLF) | 453 | 7424d44c64b290de62af27e704180ee89729ae31fb813a2321e9164075ecbeb6 |
| archive/presentation_context/results/llm/synthetic/calibration_weekly.csv | match (Windows checkout, CRLF) | 8761 | 88f00710c2b6714913f0ba92267395058a94deb9d891bec68d5b261949b0267c |
| archive/presentation_context/results/llm/synthetic/checks.md | match (Windows checkout, CRLF) | 1054 | cf4b9a6a03a20a5540f72bd51d049ad8a47c636cedc5ebfffed726062910081f |
| archive/presentation_context/results/llm/synthetic/diag_scale.csv | match (Windows checkout, CRLF) | 665 | 815affe84dd3628315feaa88c949bf03792818540106e803cb47c7eada5e77b2 |
| archive/presentation_context/results/llm/synthetic/heuristic_vs_exact_calibrated.csv | match (Windows checkout, CRLF) | 659 | a19c054b65ea93f3e96a8f998f337e7565596a3aa4402bd5d79bddb9d7ac88dd |
| archive/presentation_context/results/llm/synthetic/run1_before_budget_fix/checks.md | match (Windows checkout, CRLF) | 1057 | 6a90c0f8d14ea020bd82549575b9dcd7410761a0ac8f13f21eeca14c96a876b8 |
| archive/presentation_context/results/llm/synthetic/run1_before_budget_fix/diag_scale.csv | match (Windows checkout, CRLF) | 679 | 2c4175b2db5dcfec42ddec45d5b6c2aff1315c95ab37d82f62ad8bcdc43c56b8 |
| archive/presentation_context/results/llm/synthetic/run1_before_budget_fix/synthetic_replicates.csv | match (Windows checkout, CRLF) | 30318 | c203b73da8a0424d72b2a121dbda507980dc86d997181d11517dc0c057a7304c |
| archive/presentation_context/results/llm/synthetic/run2/checks.md | match (Windows checkout, CRLF) | 1054 | cf4b9a6a03a20a5540f72bd51d049ad8a47c636cedc5ebfffed726062910081f |
| archive/presentation_context/results/llm/synthetic/run2/heuristic_vs_exact_calibrated.csv | match (Windows checkout, CRLF) | 659 | a19c054b65ea93f3e96a8f998f337e7565596a3aa4402bd5d79bddb9d7ac88dd |
| archive/presentation_context/results/llm/synthetic/run2/synthetic_checks.pdf | match (git blob) | 21897 | 4dae83df132b0b25ee6214a02e60ff94c9523f9e3f71a883390752b60dae0732 |
| archive/presentation_context/results/llm/synthetic/run2/synthetic_checks.png | match (git blob) | 150190 | 8bd7d231c3b400c90dd8eb32e758a674759e37e6e3d5dd205a7b42a69198d3cb |
| archive/presentation_context/results/llm/synthetic/run2/synthetic_checks_plot_data.csv | match (Windows checkout, CRLF) | 1056 | 5a8acc7c416a38bb243295ac890c24c478db1484f92708bd4cc01bd20e125be1 |
| archive/presentation_context/results/llm/synthetic/run2/synthetic_replicates.csv | match (Windows checkout, CRLF) | 30285 | 64b615e84851d89dd9ad3818499fff69edb5987f14aa3bc77b71567f00db93c9 |
| archive/presentation_context/results/llm/synthetic/synthetic_checks.pdf | match (git blob) | 21897 | 4dae83df132b0b25ee6214a02e60ff94c9523f9e3f71a883390752b60dae0732 |
| archive/presentation_context/results/llm/synthetic/synthetic_checks.png | match (git blob) | 150190 | 8bd7d231c3b400c90dd8eb32e758a674759e37e6e3d5dd205a7b42a69198d3cb |
| archive/presentation_context/results/llm/synthetic/synthetic_checks_plot_data.csv | match (Windows checkout, CRLF) | 1056 | 5a8acc7c416a38bb243295ac890c24c478db1484f92708bd4cc01bd20e125be1 |
| archive/presentation_context/results/llm/synthetic/synthetic_replicates.csv | match (Windows checkout, CRLF) | 30285 | 64b615e84851d89dd9ad3818499fff69edb5987f14aa3bc77b71567f00db93c9 |
| archive/presentation_context/scripts/eval_camp_recovery.py | match (Windows checkout, CRLF) | 845 | 031583f7f94526539159352ad534ba7bcb5729a69a01afbbf8b37f0d28f1f7b3 |
| archive/presentation_context/scripts/make_slide_figures.py | DIFFERENT | 5982 | 07198c9679a40eb572419d26118d723f131e6eca7267b77549cf5193855a365f |
| archive/presentation_context/scripts/overnight.py | match (Windows checkout, CRLF) | 9829 | a7709979afc79791a42c25957ca6d58dd7a11552ea934a8640db83262b7c009c |
| archive/presentation_context/scripts/rq1_bootstrap_stability.py | match (git blob) | 1361 | a37c9e13561c5d8cf1fc2c965e07eabee7f22142b7097b6d71c6c17939092b87 |
| archive/presentation_context/scripts/rq1_compare.py | match (Windows checkout, CRLF) | 6287 | e7b360e637a226f72377a9af2c09b308acff65985fdab064fe1a74844a4a7e39 |
| archive/presentation_context/scripts/rq1_partial_week_sensitivity.py | match (git blob) | 1148 | d8653c67d42186b70eac28477b1b414797d6e6a58b3f4a00a9a359d70acb5706 |
| archive/presentation_context/scripts/run_extraction.py | match (Windows checkout, CRLF) | 4299 | ec734269040d9d589efa31b42be8ab29e84f619a8cc4a223c6c061761b286598 |
| archive/presentation_context/scripts/run_pipeline_a.py | match (Windows checkout, CRLF) | 3464 | acac4ee0c282fb1857940b34befe2f4630462c9d429a52c7511a3c5b55eef975 |
| archive/presentation_context/scripts/run_pipeline_b.py | match (Windows checkout, CRLF) | 5689 | b44f6ccf103e1d32d5cfdab519cb9bd6dd3945dc71090e137c7e1a5824e8dfd4 |
| archive/presentation_context/scripts/start_ollama.ps1 | match (git blob) | 842 | 8c7c2b05ebb58c281a01d00494d216cd0feb7e4ae9ab4872e7e0a5f058c1d54e |
| archive/results_llm/INDEX.md | match (Windows checkout, CRLF) | 16985 | 14418b71f2076c8158c44d647ee2a483a55f0d0c0a4b154e91c8b9d8fbee790f |
| archive/results_llm/bench/bench_llama3.1_8b.log | match (Windows checkout, CRLF) | 1174 | 318012b38229992592c9fb3ad785c3eb57e5dbc90ff62f867aae9dab7859e490 |
| archive/results_llm/bench/eval_2B.json | match (Windows checkout, CRLF) | 1457 | 0f61cb3bef37ad4aff07bdcd2799eb1a0db1a0157c02afe11e142675fa176e7f |
| archive/results_llm/bench/eval_2B_v2json_labels.csv | match (Windows checkout, CRLF) | 36670 | 89fd0f4ed8887ce152d825c669d6ab84bf003012574fc71dc2eee433bc9afaae |
| archive/results_llm/bench/eval_2B_v2json_pilot.csv | match (Windows checkout, CRLF) | 12455 | 27071037912ca696c9a719b54685d20437fc5e934caf372574c2b53838aa0163 |
| archive/results_llm/bench/eval_2B_v5c1200_labels.csv | match (Windows checkout, CRLF) | 36392 | a2f2b72315e757196d96b5c3220ce5ff34e9992abacf4140501efb60f69088a1 |
| archive/results_llm/bench/eval_2B_v5c1200_pilot.csv | match (Windows checkout, CRLF) | 12370 | 7f4010e5b18187689b0eac96c8f56e8426f5ca6810e9c6730878e73e5d7de78e |
| archive/results_llm/bench/eval_4B.json | match (Windows checkout, CRLF) | 1478 | 8185a85dfee0d351747dd6d68b623018f4eb5988ba0be427ba0367c0118291ef |
| archive/results_llm/bench/eval_4B_v2json_labels.csv | match (Windows checkout, CRLF) | 37037 | 00ef387b63bfa05d711560ff27844421043cdb45660f298332d6a996c4bdbc8a |
| archive/results_llm/bench/eval_4B_v5c1200_labels.csv | match (Windows checkout, CRLF) | 36911 | c09518dcc8dde9f4dbf95d8f692c6d09e342230f3fbbc5d35789b9dd16e5ee94 |
| archive/results_llm/bench/eval_prompt_llamaserver.json | match (Windows checkout, CRLF) | 2938 | a8ae98430caafc07ab12c9d838dbc0846247aab437816d09d3b7a087e596b1bf |
| archive/results_llm/bench/eval_prompt_v4.json | match (Windows checkout, CRLF) | 1478 | 9613257417f67f653b0cf61dec0d5e6a1fbd7ec224beda83caa1e62d8a29cc55 |
| archive/results_llm/bench/eval_prompt_v4_v2json_labels.csv | match (Windows checkout, CRLF) | 37372 | 858a7a113e9261c72b22e9b328cede4b19b22d2601e6b6853b113d213dee695a |
| archive/results_llm/bench/eval_prompt_v4_v4c1200_labels.csv | match (Windows checkout, CRLF) | 37031 | e071b5953affb3a02e7abba47a31050baa8c79b8c076747b745b9360b683e4e2 |
| archive/results_llm/bench/eval_prompt_v5.json | match (Windows checkout, CRLF) | 736 | 1e148bf1d0905c084055d2d3714f612d6e5025d48ae5c8af369c299553ebe555 |
| archive/results_llm/bench/eval_prompt_v5_v5c1200_labels.csv | match (Windows checkout, CRLF) | 37112 | bdcb641d1b976e02d01530a028353ccfd33394f0b3e2d1a8ebadab9a20e21cb7 |
| archive/results_llm/bench/eval_v6.json | match (Windows checkout, CRLF) | 1478 | b9c8f2830b75628b98f0894425c9de125f19998ccb628ee1accc9616bd1f5dc6 |
| archive/results_llm/bench/eval_v6_v2json_labels.csv | match (Windows checkout, CRLF) | 37380 | 1a6a02884ce9004d11ebec0ec9b09357c7a2ccb9f976ec10b7ddcd311a562309 |
| archive/results_llm/bench/eval_v6_v2json_pilot.csv | match (Windows checkout, CRLF) | 12734 | d44fce28e92319cb09c9b21b25b0dedd996bdd2297710e4cdad84f0308e8ecd3 |
| archive/results_llm/bench/eval_v6_v6c1200_labels.csv | match (Windows checkout, CRLF) | 37531 | 57ba1b1e8c0db68595d66f572f376eaf7974cdd514a377373d836e00e5acc985 |
| archive/results_llm/bench/eval_v6_v6c1200_pilot.csv | match (Windows checkout, CRLF) | 12805 | c961cef13faba343e2fd73b8307951c756097c1536df58fb8fbd9c64066da1ba |
| archive/results_llm/bench/frustration_cost.csv | match (Windows checkout, CRLF) | 338 | 62315aa202c4982814f1cd50ea1b8b4b1e337ed8bec917dddd9a113d70acacd1 |
| archive/results_llm/bench/frustration_gap.csv | match (Windows checkout, CRLF) | 1434 | edfed2fd5a40d1e10fec68506410d682009ef3758e2152646616af812c97ed32 |
| archive/results_llm/bench/gemma3_12b_partest.csv | match (Windows checkout, CRLF) | 345 | e800a56ec78362205efabb176d042ab547aa366ea67de6370c6a98712cee96c4 |
| archive/results_llm/bench/llama3.1_8b.csv | match (Windows checkout, CRLF) | 671 | 5358a342780ee015e8a88e1696597bf5a0520ae9394ca7285e556a6ed02b14c1 |
| archive/results_llm/bench/llama3.1_8b_par4srv.csv | match (Windows checkout, CRLF) | 507 | 7e209f537c6b1a48e9fb1fe3b52a91242d0ffbde6719e018e6ef2595dc660db5 |
| archive/results_llm/bench/llamaserver_np8.json | match (Windows checkout, CRLF) | 935 | 0213027b74de30a5fcefd793c8dadb349489c2eda8f0c1f6535ab7c96b54ae69 |
| archive/results_llm/bench/ls_e1.json | match (Windows checkout, CRLF) | 353 | 9ddaa726ad65212245bec43163a18e9b53b86195cbbd226d5ebd107813f3e3d4 |
| archive/results_llm/bench/ls_e2a.json | match (Windows checkout, CRLF) | 354 | c0b76fc2b4e91f6cec2fd5323a143b0339e37d5f65a07ce363ace80ade309eb5 |
| archive/results_llm/bench/ls_e2b.json | match (Windows checkout, CRLF) | 354 | 20a5b9d3d1da66a44afe9b9191099de06e4b98ca8239d407e2f3bda62d206a40 |
| archive/results_llm/bench/ls_e2c.json | match (Windows checkout, CRLF) | 354 | 3b28a657a7cb95c95ffc43fab9281e92cf4485b37f8925d736633ecdcf434042 |
| archive/results_llm/bench/ls_gemma3_12b.json | match (Windows checkout, CRLF) | 637 | 3606620b705ec0bd817eedec0cc6d303e75e22db59c5f1e6385f21364c9f540f |
| archive/results_llm/bench/ls_greedy.json | match (Windows checkout, CRLF) | 357 | 1c9f405bfcb16925ae342d433d8652ad5fe6e7c8920093b0dd97d3a2f608b42c |
| archive/results_llm/bench/ls_greedy_toplp3.json | match (Windows checkout, CRLF) | 364 | da2614f866a4accaad3cf4429e12462789ca7b744d94572071a7ea4ea62de0be |
| archive/results_llm/bench/ls_greedy_toplp3_nogrammar.json | match (Windows checkout, CRLF) | 374 | 872f98fe4e7515681a484e66ade1772bf44779baa4af93dfeacebfedab1fe120 |
| archive/results_llm/bench/ls_nogrammar.json | match (Windows checkout, CRLF) | 633 | 9fbdd245733021c344eb6bc674d8769b750b3ce4655d3830d618cc0745df89b7 |
| archive/results_llm/bench/ls_nogrammar_nolp.json | match (Windows checkout, CRLF) | 636 | 58539483ea00e5c4cd9ca0036bf9ad953cb78a4d22f9a2c7748f9a95f3b5aafb |
| archive/results_llm/bench/ls_np16_ub1024.json | match (Windows checkout, CRLF) | 635 | faf57e5972b64248b5c440711e91366c11f848206ea8b8ce221eec1831bbf6b3 |
| archive/results_llm/bench/ls_toplp3.json | match (Windows checkout, CRLF) | 357 | 9d12e4523d7666aedbeb9505eae6e19335c6eaa0b6330b22e9e559eae083c756 |
| archive/results_llm/bench/ls_two_8081.json | match (Windows checkout, CRLF) | 358 | b288082118c3cd633ea182eb1af042dfa3c24088028dfa4f34c50e7e5f7baf84 |
| archive/results_llm/bench/ls_two_8082.json | match (Windows checkout, CRLF) | 358 | 147e8b0f3e464aa8e30831153de5ed4e07b54cd677bb42005c01ad43eeac1073 |
| archive/results_llm/bench/ls_util.json | match (Windows checkout, CRLF) | 353 | a3a91e2a987d70a1265d86e77cf1945627db94c4e123b69f4cf9ec76b60ac800 |
| archive/results_llm/bench/probs_llama3.1_8b.json | match (git blob) | 299 | cbf41e6662379ec6b746052cc11bb7054c631940dd198738439bedb371ee30c1 |
| archive/results_llm/bench/qwen3.5_9b-q4_K_M_partest.csv | match (Windows checkout, CRLF) | 348 | 0b233e19f9e924f24c16e0aed464dbcb79a855d4ebcb19040e29024876cadd90 |
| archive/results_llm/bench/qwen3.5_9b-q4_K_M_smoke.csv | match (Windows checkout, CRLF) | 348 | c2599d85026a1687876423be616cd0d003b23b05bd388038612fd3a164a60682 |
| archive/results_llm/bench/qwen3.5_9b-q4_K_M_sweep16.csv | match (Windows checkout, CRLF) | 353 | 44e8ee23d61cc6c08c796c57d181742bb3c2d0424715d661e88b9e294a1001dd |
| archive/results_llm/bench/qwen3.5_9b-q4_K_M_sweep4.csv | match (Windows checkout, CRLF) | 345 | 8b391912d210f2194e55235254bfe8f1d9c2349de1104186b1925b0dc913e21f |
| archive/results_llm/bench/qwen3.5_9b-q4_K_M_sweep8.csv | match (Windows checkout, CRLF) | 353 | 9478267a34494240aa8efc78443b10f9ef3115d9b8a0cf849a93c5bfa351f846 |
| archive/results_llm/bench/validate_probs_llama3.1_8b.log | match (Windows checkout, CRLF) | 324 | bf65f4020843683d8c88f5da9b7d3653f89028a84fc93ce7c33a9d89fe84e9ec |
| archive/results_llm/final/a_negative/A_by_edge_type.csv | match (Windows checkout, CRLF) | 749 | 5a9e462f89b070d795d21b1e584a0824a9ffea8410399bed3a668f07f7ef411e |
| archive/results_llm/final/a_negative/A_components.csv | match (Windows checkout, CRLF) | 321 | c58c1deef0d275ec3956632bcc5820f78f64498ee96993153ce3453bcced4c9f |
| archive/results_llm/final/a_negative/han_holm.csv | match (Windows checkout, CRLF) | 148 | 45574cf6ba224454d6b5627fd61e1d43084b1aee64d2a4e3f1d9d70ea0a7be45 |
| archive/results_llm/final/a_negative/han_tests.csv | match (Windows checkout, CRLF) | 439 | ac8c6e792647cf4db1ac77fa5fda748cdc358bcfac96aa50147f079155762ab0 |
| archive/results_llm/final/a_negative/shift_share.csv | match (Windows checkout, CRLF) | 7147 | 27d78e5a4000a77ac070f84093af24735bd070d3325f804242fa5ce16e02fc74 |
| archive/results_llm/final/a_negative/summary.json | match (Windows checkout, CRLF) | 2346 | ff2b6d55c28b70fcd4e1af381c2e9ece99efad4b497d59a56d2cfc2e03368ff3 |
| archive/results_llm/final/a_negative/weekly_by_edge_type.csv | match (Windows checkout, CRLF) | 6773 | 6cfa33619ea0eee20524c1c65f0f9a5c5da4aa1f70f9bace4a1a5f569a9899b3 |
| archive/results_llm/final/alignment/alignment_edges_summary.csv | match (Windows checkout, CRLF) | 1152 | 8a27239e4f55137a050f3698ab5a6a5155a5d1f8e2e7b2b83dc5ddeab1590abd |
| archive/results_llm/final/alignment/alignment_weekly.csv | match (Windows checkout, CRLF) | 20176 | d1058f7f75d26a2b7c9a8d37d87f0bfe71f13b28c43292853aa8305f797b2636 |
| archive/results_llm/final/alignment/alignment_weekly_gt_correlations_DIAGNOSTIC.csv | match (Windows checkout, CRLF) | 1171 | 0983211bfe7856b45c7f1651e5b999f91af601decdf6a41590f55e70a09e2ba2 |
| archive/results_llm/final/alignment/summary.json | match (Windows checkout, CRLF) | 1027 | 85b74d6cee793be03118dba6d0a4ddf798a180fb4fc476aa5089358526e5ac26 |
| archive/results_llm/final/encoder/gate.json | match (Windows checkout, CRLF) | 2151 | 6560d6c9180b3df2926d60d8998e989a5a56e947df621a5a4cea0d8ced089149 |
| archive/results_llm/final/encoder/weekly_PA_fidelity.csv | match (Windows checkout, CRLF) | 2622 | bb79d60223bd461a25ceef8362fd5ad75aa2987f13585451f59e896291d46159 |
| archive/results_llm/final/ladder/anchor_5pct_encoder_vs_llm.csv | match (Windows checkout, CRLF) | 399 | e94761c6232c28c5b095da77995bf7b2bab6f60ad548c6ce1562fc853eb3e548 |
| archive/results_llm/final/ladder/coverage_degree_camps.csv | match (Windows checkout, CRLF) | 1283 | 58d024ba8ec83db5b2478614b1fffc85bb278458ab7e0aaded7c962c378abb07 |
| archive/results_llm/final/ladder/fig_ladder.pdf | match (git blob) | 27417 | f51e09dd673a9f9b752c4d9f23bf740e2879f13f02f28a013e2e40a272fc17a7 |
| archive/results_llm/final/ladder/fig_ladder.png | match (git blob) | 179569 | 6b0cb205970ea806732ccaad9c0858a7c2c964656ce20f0eae6c30a14e4c43b6 |
| archive/results_llm/final/ladder/fig_ladder_partial_share_politics.pdf | match (git blob) | 27047 | ea045daedc1dd891421d422b60329e9f383896181c3c6e90a4ae88d75751e920 |
| archive/results_llm/final/ladder/fig_ladder_partial_share_politics.png | match (git blob) | 166336 | a1ffbc18ee6c7f5fe623748f4058a4a567bbd45e2d6035aa9c988aaa53982182 |
| archive/results_llm/final/ladder/h1_tests.json | match (Windows checkout, CRLF) | 2370 | 8755fe3e61eecd23ee6cf1620b86cdde2afbe34f00729c0735ee7934c2b16d02 |
| archive/results_llm/final/ladder/heuristic_spread/graph_meta.csv | match (Windows checkout, CRLF) | 1352 | ed7d19e5a1b5b8eb180e736aa98e65798529c68e23960b3b12620ebb0ec84101 |
| archive/results_llm/final/ladder/heuristic_spread/rho_by_seed.csv | match (Windows checkout, CRLF) | 728 | 263b77d9733ce816e33c0655f9d1e775c09a06f80c0799c0dcfdfd79296ca83d |
| archive/results_llm/final/ladder/heuristic_spread/spread_by_week.csv | match (Windows checkout, CRLF) | 19034 | 4282258002ba9ae2c9170ca857022c3e8eb4f4c43771b731e4c44aa7897e313c |
| archive/results_llm/final/ladder/heuristic_spread/spread_by_week_summary.csv | match (Windows checkout, CRLF) | 5266 | e429340bab2e3cacb2815bacda4aafa4a31c91ddcbc3dd097c7e4f919514529b |
| archive/results_llm/final/ladder/heuristic_spread/spread_summary.json | match (Windows checkout, CRLF) | 1583 | 3666622e9c3e81147c21957c7a64ab43ad8efc87d8336c7b8a65792042255770 |
| archive/results_llm/final/ladder/levels.csv | match (Windows checkout, CRLF) | 7441 | cd53c6733aebe918eb606933dbc35a8994ff4dd22d98e705aad3fcea757544c5 |
| archive/results_llm/final/ladder/llm_anchor_points.csv | match (Windows checkout, CRLF) | 996 | 03680058f55d606bda7deb0592dbbd17e2824aeaeb69f4016fdc2c844a7fff91 |
| archive/results_llm/final/ladder/odd_weeks/anchor_5pct_encoder_vs_llm.csv | match (Windows checkout, CRLF) | 397 | eba08969c79341f794e17c015976feb7d48227cc36c653b8b593a7057a48aefb |
| archive/results_llm/final/ladder/odd_weeks/coverage_degree_camps.csv | match (Windows checkout, CRLF) | 1285 | 422f34aa29afc2341ba8c6afc83342dbda7b42e6f2cb3ff3821b15ae740f3f03 |
| archive/results_llm/final/ladder/odd_weeks/fig_ladder.pdf | match (git blob) | 27580 | c305f85618b72a3ce7566ade89a2c93c27a27c16c1e3c8dcea806d78b6608332 |
| archive/results_llm/final/ladder/odd_weeks/fig_ladder.png | match (git blob) | 175206 | 80e8d35315b948fb39d8c0f2277dd39c1d1e8d0c404b8e9890752b6ae62d58c5 |
| archive/results_llm/final/ladder/odd_weeks/fig_ladder_partial_share_politics.pdf | match (git blob) | 27480 | 8c55b6cb12bc21ea4407011f688a2c8a3f826d132ce9d44ddaa0a711c79b84b9 |
| archive/results_llm/final/ladder/odd_weeks/fig_ladder_partial_share_politics.png | match (git blob) | 164812 | 8726bb18e22f9bc8a497d5a0f779c778e8151a0bcf9f8705d679f38a2fa9bc3a |
| archive/results_llm/final/ladder/odd_weeks/h1_tests.json | match (Windows checkout, CRLF) | 2352 | 105c2b8e24015f6a7105950aff1d4cc07b3a555afdd491c14a41140282bdf7c3 |
| archive/results_llm/final/ladder/odd_weeks/levels.csv | match (Windows checkout, CRLF) | 7396 | da847996cd09c84b0c589a2f3bdb61b5147d7d980d79b5abf2ae56a5ced0cfe6 |
| archive/results_llm/final/ladder/odd_weeks/llm_anchor_points.csv | match (Windows checkout, CRLF) | 991 | 7960cc4fcaf0352dd3f0d8fb6b4f8af8e55ac45aeabe133e0e7782e13d49645b |
| archive/results_llm/final/ladder/odd_weeks/weekly_all.csv | match (Windows checkout, CRLF) | 118879 | 71bd25fd3bb60d1447b62546f523bde48c728c59c0b65379fd4d43f6ac43f028 |
| archive/results_llm/final/ladder/weekly_all.csv | match (Windows checkout, CRLF) | 233537 | 7288c02edeff067d1ab0a5200f3aea91570d3b5e8061d428c9551ff65ad39ddf |
| archive/results_llm/final/noise_ceiling/reliability_by_split.csv | match (Windows checkout, CRLF) | 2049 | 7553bcda9d4de3e22c72800759c8f347720b4fe8f2b7c55e9cfbaeb0661ee312 |
| archive/results_llm/final/noise_ceiling/summary.json | match (Windows checkout, CRLF) | 1275 | dedeefbc7a88b3d06943079cf85893aeb2f6c9db351f4bff78c260a288961fd4 |
| archive/results_llm/final/pipeline_c/C1/camp_recovery.csv | match (Windows checkout, CRLF) | 4590 | b4c81e5d39b12b0f1eacca4f72ceeb26d458f39b9a4f80c3cbe49078299a6209 |
| archive/results_llm/final/pipeline_c/C1/deltas_holm.csv | match (Windows checkout, CRLF) | 609 | f0978d3852edc4d46d3ea448fb4360b0465b7dc8c2d9da0cb2947dfd9d293bc7 |
| archive/results_llm/final/pipeline_c/C1/levels.csv | match (Windows checkout, CRLF) | 490 | 8378ff1931513bba91b724a540fc18a0ef654b37e63c2f54a3b586caba369a31 |
| archive/results_llm/final/pipeline_c/C1/summary.json | match (Windows checkout, CRLF) | 2298 | 06a4cf9d3ab5d4884d0b407f0a5aa7237dbcd1218f1e89c51f2946a405d7995d |
| archive/results_llm/final/pipeline_c/C2/camp_recovery.csv | match (Windows checkout, CRLF) | 4590 | 809036a032f51619437d335f5ffaaa0db929b71550fa2d9d8a3166ea4de39c8e |
| archive/results_llm/final/pipeline_c/C2/deltas_holm.csv | match (Windows checkout, CRLF) | 603 | 8ca5b2552521b2bc14fb4fe5bd8c90f56154ec07f521d0ef1c69bde49b688974 |
| archive/results_llm/final/pipeline_c/C2/levels.csv | match (Windows checkout, CRLF) | 490 | 2412a859991a93871019f0a4350646235ee5f2cc8de34de5932b9b4458919d98 |
| archive/results_llm/final/pipeline_c/C2/summary.json | match (Windows checkout, CRLF) | 2297 | 65a053f47c7ecfd6b1e610db37bd6a22e3fc971ab8d43e4baf9647935822272b |
| archive/results_llm/final/rq1_spec_completion/bootstrap_stability.txt | match (Windows checkout, CRLF) | 655 | a7cc3092e914f26938cfba4ae26a9e83ccd04d338d70da2af25c2d78144666eb |
| archive/results_llm/final/rq1_spec_completion/composition_baselines.csv | match (Windows checkout, CRLF) | 1538 | 0beffa9bdc8bd1165d3bebea7738cfd24c6733e2b1102ed7f3f31ab1d8f23686 |
| archive/results_llm/final/rq1_spec_completion/holm.csv | match (Windows checkout, CRLF) | 443 | caedf654804e18663622f94faaff3af47571987374eb64aa7152080c851583d4 |
| archive/results_llm/final/rq1_spec_completion/partial_week_sensitivity_EXPLORATORY.txt | match (Windows checkout, CRLF) | 435 | e05428e2044f1a68a95be05c791beb8c3170c0a5e6aa3f121998b37886aa012a |
| archive/results_llm/final/rq1_spec_completion/segments_0627.csv | match (Windows checkout, CRLF) | 1114 | 6022415c6675f10e82ae9f8fe4986cee80a31570fa490874e9fbd22b28efbf2b |
| archive/results_llm/final/rq1_spec_completion/summary.json | match (Windows checkout, CRLF) | 3239 | 9b50a47e90af57df2175c4c75033c84894f265ebe1d322ab77a12bdaa75b76af |
| archive/results_llm/final/rq2/discordant_allies_weekly.csv | match (Windows checkout, CRLF) | 4326 | 5df3082bdae1622409e1d880bb3e83ecdb89d518b8669782dd488a290e896640 |
| archive/results_llm/final/rq2/quartiles.csv | match (Windows checkout, CRLF) | 588 | 1370dc0d1ce58f91ec7ce97dd65976611d4c025d4d566650dfa2bc53e038d15c |
| archive/results_llm/final/rq2/summary.json | match (Windows checkout, CRLF) | 292 | 4cd7f287d71d2234e26351fcd2bac6fc1236630fced1a6e8ff5f25574496daf3 |
| archive/results_llm/final/rq3/camp_recovery_by_rung.csv | match (Windows checkout, CRLF) | 241 | 287fa589a3f57bc37adf08b7daefa36ed33c35b8f506acc9d73c6304914575d9 |
| archive/results_llm/final/rq3/delta_vs_B_by_rung.csv | match (Windows checkout, CRLF) | 731 | 5a0c47249e4935ba50c3a043b95abf1abaffd42baab3bc1a53916d70799a0303 |
| archive/results_llm/final/rq3/ladder.png | match (git blob) | 60093 | b61e8f86f583046ee7eb42c5b4a0bdd0a386b6d7d9485d2f39916534d5c5a572 |
| archive/results_llm/final/rq3/levels_by_rung.csv | match (Windows checkout, CRLF) | 1002 | 654d8fd00cf18251fd5953b4a87050405c6bfaf5ff9ab1ce9022f653e110e987 |
| archive/results_llm/final/rq3/pilot_accuracy_by_rung.csv | match (Windows checkout, CRLF) | 260 | 9a4b5a1f18855a382ffcc8ddecf0dc467d6e1ed7274a771b1857396e7c5ed398 |
| archive/results_llm/final/rq3_rq2_jobs/jobs_by_seed.csv | match (Windows checkout, CRLF) | 7655 | 0e07f277eb3906f287c242186532c75d47134f4c6ca6ac9890229e5cba3ebbdb |
| archive/results_llm/final/rq3_rq2_jobs/noise_and_thinning_summary.csv | match (Windows checkout, CRLF) | 1447 | db948b17f4d63f2006f6bbceb0e42c3c6731e930c7b0200e3a4f04cae5cf2a22 |
| archive/results_llm/final/rq3_rq2_jobs/noise_curve.png | match (git blob) | 93058 | 7c34251dbf1455eaf3633c286473cc2769a61bf121b45969e58ae45d8bb204d3 |
| archive/results_llm/final/rq3_rq2_jobs/thin_curve.png | match (git blob) | 90193 | bba4c6e0bbc0068f7685633b6dc43302e77d193311dc65a023eae9e58536c513 |
| archive/results_llm/final/rq3_rq2_jobs/windows_summary.json | match (Windows checkout, CRLF) | 866 | c8c37eb432d66ca173f7be70c704e13a0882a745c3b722fcece5f267a4d2079a |
| archive/results_llm/final/rq4/forecasts_gt1_excess.csv | match (Windows checkout, CRLF) | 3239 | 86e7c920b8431ab970bb289267cadaf52c6a8b68e4e25ffec8c1bfbb3c5c7fb3 |
| archive/results_llm/final/rq4/forecasts_gt2.csv | match (Windows checkout, CRLF) | 3326 | 265db7e4fcef2fa23d5981e3d498369a5295792f2d90b9b40de1c4a4a57454e9 |
| archive/results_llm/final/rq4/rq4_mae_dm.csv | match (Windows checkout, CRLF) | 1120 | 4c98d1ea0bee609e4a54cad6495142c03067a08c0209634fd78c9468c6cc8fe6 |
| archive/results_llm/final/rq4/rq4_pred_vs_actual.png | match (git blob) | 62163 | be14fd24e5b2aa49c775725db25c2e76c06658a40312991cf4936233c1b64ba6 |
| archive/results_llm/final/rq4/summary.json | match (Windows checkout, CRLF) | 2474 | bac1eee1034ab3fdb027a21f5fb3663545ea4d2f6bcaff6b7e335bca6a5142d7 |
| archive/results_llm/index.csv | match (git blob) | 16806 | 99ed04f3ef8b724f39dc37c7894216557d615c4013244f43a6570c38cc7b87bd |
| archive/results_llm/rq1_5pct/5pct_ckpt1/rq1_5pct_ckpt1_correlations.csv | match (Windows checkout, CRLF) | 2293 | 33b78aa74a90eef8534541059b4d156e51c22554e56b67608aea295085a4e940 |
| archive/results_llm/rq1_5pct/5pct_ckpt1/rq1_5pct_ckpt1_delta.csv | match (Windows checkout, CRLF) | 526 | ed0cee0bc81ac591a6ee1532f0ed0aad43e26a6bba2c5279fe82fb6b9a7a78fa |
| archive/results_llm/rq1_5pct/5pct_ckpt1/rq1_5pct_ckpt1_summary.json | match (Windows checkout, CRLF) | 436 | 6f79b65446261e845191435dbb4fc2de85d009630e9fd4fbb42895a2ac56d592 |
| archive/results_llm/rq1_5pct/5pct_ckpt2/rq1_5pct_ckpt2_correlations.csv | match (Windows checkout, CRLF) | 2291 | f1ce00399ac9771229f36de99089d94d3541cd72bb5c032e9bb9f62d2f8c3e14 |
| archive/results_llm/rq1_5pct/5pct_ckpt2/rq1_5pct_ckpt2_delta.csv | match (Windows checkout, CRLF) | 535 | 5c75a0fd6cdb658a930e5464132a5fc58dbc61c2a9086941bf30cdecaf4fe738 |
| archive/results_llm/rq1_5pct/5pct_ckpt2/rq1_5pct_ckpt2_summary.json | match (Windows checkout, CRLF) | 437 | 956396014c4052d6e6c2ba2693a961e618a1904b23aa9dfab5dc7ca7b0a023ad |
| archive/results_llm/rq1_5pct/5pct_ckpt3/rq1_5pct_ckpt3_correlations.csv | match (Windows checkout, CRLF) | 2289 | a9633903ff126fc5559a8fb35c30a88a7d8c8d01d32c0cb23ebd46b77bbd7f00 |
| archive/results_llm/rq1_5pct/5pct_ckpt3/rq1_5pct_ckpt3_delta.csv | match (Windows checkout, CRLF) | 529 | 9da0d8ba8dd7d96e4fd12e7c141361705aa8007ef2414317e93832cd4d254424 |
| archive/results_llm/rq1_5pct/5pct_ckpt3/rq1_5pct_ckpt3_summary.json | match (Windows checkout, CRLF) | 434 | 5aa4b1973ee790fdf0068a21e14d9a1f794785d152ba02468497576fae3fd133 |
| archive/results_llm/rq1_5pct/5pct_ckpt4/rq1_5pct_ckpt4_correlations.csv | match (Windows checkout, CRLF) | 2307 | 033ff0d6dc25e74962746252ee62dac279225909e23c8ddcacfe3c4fde9ef605 |
| archive/results_llm/rq1_5pct/5pct_ckpt4/rq1_5pct_ckpt4_delta.csv | match (Windows checkout, CRLF) | 533 | 2dfd06902bfc663ed38eb32d142ceefaca7ced5787f0f1c7b32e741fd275a882 |
| archive/results_llm/rq1_5pct/5pct_ckpt4/rq1_5pct_ckpt4_summary.json | match (Windows checkout, CRLF) | 436 | 635a5591034bba42eb0f0e02ecf8c012bd6585749198eabe4bc0e69ec88fb2b4 |
| archive/results_llm/rq1_5pct/5pct_final/bootstrap_stability.txt | match (Windows checkout, CRLF) | 655 | 817dc34372a81041c51ba7ccd7a6db38f58f1448c83f235a4de496b360d5c738 |
| archive/results_llm/rq1_5pct/5pct_final/partial_week_sensitivity.txt | match (Windows checkout, CRLF) | 433 | b2dcbfba553582dde554c0b703926aa738e05a970c193b1cdd1d8697fc7cb026 |
| archive/results_llm/rq1_5pct/5pct_final/rq1_5pct_final_correlations.csv | match (Windows checkout, CRLF) | 2257 | 352178e39a266324c5e1556745257e318b973c97e032473b957a3b2ac7ff81b4 |
| archive/results_llm/rq1_5pct/5pct_final/rq1_5pct_final_delta.csv | match (Windows checkout, CRLF) | 533 | ee6233af7734740529485805fcb13eb2eab69993bdc2599f3151e230f05a9b22 |
| archive/results_llm/rq1_5pct/5pct_final/rq1_5pct_final_summary.json | match (Windows checkout, CRLF) | 453 | 7424d44c64b290de62af27e704180ee89729ae31fb813a2321e9164075ecbeb6 |
| archive/results_llm/rq1_5pct/5pct_interim_nov3/rq1_5pct_interim_nov3_correlations.csv | match (Windows checkout, CRLF) | 2288 | 889caf30710b1cf2755dc89315f051fd7476eafaaa2b938ced4e07f7c51f15e8 |
| archive/results_llm/rq1_5pct/5pct_interim_nov3/rq1_5pct_interim_nov3_delta.csv | match (Windows checkout, CRLF) | 530 | 2e7c9b42ea2dfc2fdf01b479942540e6450f78a2464a16c57b5b563d0a3135c8 |
| archive/results_llm/rq1_5pct/5pct_interim_nov3/rq1_5pct_interim_nov3_summary.json | match (Windows checkout, CRLF) | 486 | b87529c9e2b7c70cebc6d7f12161c7443760dc168096494ad497e5ae65262708 |
| archive/results_llm/rq1_5pct/rq1_5pct_full_correlations.csv | match (Windows checkout, CRLF) | 2288 | 551782c1bab1f9059785b48b9814e2056d4888bcbe3247f6e19a26ea0170944b |
| archive/results_llm/rq1_5pct/rq1_5pct_full_delta.csv | match (Windows checkout, CRLF) | 522 | ae814526383eb4997567380b4fa18b361e6afdd72bfecab46e0196e31f815fc6 |
| archive/results_llm/rq1_5pct/rq1_5pct_full_summary.json | match (Windows checkout, CRLF) | 455 | 718c5423609850a22e4fca9aa85af387f5a1ec685fc50a4bbdea83dbd38b6fd7 |
| archive/results_llm/rq1_plumbing/rq1_plumb_correlations.csv | match (Windows checkout, CRLF) | 2193 | 258a2d3c8075447b118ed09bee89d1169e4b383f2717e3bf267a349519b42b76 |
| archive/results_llm/rq1_plumbing/rq1_plumb_delta.csv | match (Windows checkout, CRLF) | 530 | d53771f580a30a138ce48b3aba01d8417aac6ba7d92ec65b7ea11741d288926b |
| archive/results_llm/rq1_plumbing/rq1_plumb_summary.json | match (Windows checkout, CRLF) | 564 | dca92be9b372395aad8ae07526477f4748ab9e028060e534f5a7e99c6fe3ff23 |
| archive/results_llm/synthetic/calibration_weekly.csv | match (Windows checkout, CRLF) | 8761 | 88f00710c2b6714913f0ba92267395058a94deb9d891bec68d5b261949b0267c |
| archive/results_llm/synthetic/checks.md | match (Windows checkout, CRLF) | 1054 | cf4b9a6a03a20a5540f72bd51d049ad8a47c636cedc5ebfffed726062910081f |
| archive/results_llm/synthetic/degree_pool.npy | match (git blob) | 1218632 | d232ed6f0f821db3ee4783e9f9276f8606ab3d9c08d6b59a1302c74b20f4ea62 |
| archive/results_llm/synthetic/diag_scale.csv | match (Windows checkout, CRLF) | 665 | 815affe84dd3628315feaa88c949bf03792818540106e803cb47c7eada5e77b2 |
| archive/results_llm/synthetic/heuristic_vs_exact_calibrated.csv | match (Windows checkout, CRLF) | 659 | a19c054b65ea93f3e96a8f998f337e7565596a3aa4402bd5d79bddb9d7ac88dd |
| archive/results_llm/synthetic/run1_before_budget_fix/checks.md | match (Windows checkout, CRLF) | 1057 | 6a90c0f8d14ea020bd82549575b9dcd7410761a0ac8f13f21eeca14c96a876b8 |
| archive/results_llm/synthetic/run1_before_budget_fix/diag_scale.csv | match (Windows checkout, CRLF) | 679 | 2c4175b2db5dcfec42ddec45d5b6c2aff1315c95ab37d82f62ad8bcdc43c56b8 |
| archive/results_llm/synthetic/run1_before_budget_fix/synthetic_replicates.csv | match (Windows checkout, CRLF) | 30318 | c203b73da8a0424d72b2a121dbda507980dc86d997181d11517dc0c057a7304c |
| archive/results_llm/synthetic/run2/checks.md | match (Windows checkout, CRLF) | 1054 | cf4b9a6a03a20a5540f72bd51d049ad8a47c636cedc5ebfffed726062910081f |
| archive/results_llm/synthetic/run2/heuristic_vs_exact_calibrated.csv | match (Windows checkout, CRLF) | 659 | a19c054b65ea93f3e96a8f998f337e7565596a3aa4402bd5d79bddb9d7ac88dd |
| archive/results_llm/synthetic/run2/synthetic_checks.pdf | match (git blob) | 21897 | 4dae83df132b0b25ee6214a02e60ff94c9523f9e3f71a883390752b60dae0732 |
| archive/results_llm/synthetic/run2/synthetic_checks.png | match (git blob) | 150190 | 8bd7d231c3b400c90dd8eb32e758a674759e37e6e3d5dd205a7b42a69198d3cb |
| archive/results_llm/synthetic/run2/synthetic_checks_plot_data.csv | match (Windows checkout, CRLF) | 1056 | 5a8acc7c416a38bb243295ac890c24c478db1484f92708bd4cc01bd20e125be1 |
| archive/results_llm/synthetic/run2/synthetic_replicates.csv | match (Windows checkout, CRLF) | 30285 | 64b615e84851d89dd9ad3818499fff69edb5987f14aa3bc77b71567f00db93c9 |
| archive/results_llm/synthetic/synthetic_checks.pdf | match (git blob) | 21897 | 4dae83df132b0b25ee6214a02e60ff94c9523f9e3f71a883390752b60dae0732 |
| archive/results_llm/synthetic/synthetic_checks.png | match (git blob) | 150190 | 8bd7d231c3b400c90dd8eb32e758a674759e37e6e3d5dd205a7b42a69198d3cb |
| archive/results_llm/synthetic/synthetic_checks_plot_data.csv | match (Windows checkout, CRLF) | 1056 | 5a8acc7c416a38bb243295ac890c24c478db1484f92708bd4cc01bd20e125be1 |
| archive/results_llm/synthetic/synthetic_replicates.csv | match (Windows checkout, CRLF) | 30285 | 64b615e84851d89dd9ad3818499fff69edb5987f14aa3bc77b71567f00db93c9 |

## Decision, Wed 2 Dec ~21:30
User: line-ending-only differences count as matching. All 8 re-compared against the 4080 copies with CR removed: empty difference for all 8.
Deletions committed as "move archive/ to 4080" (e72004f).
