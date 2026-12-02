# Downloads (Part B)

Everything was fetched by the libraries themselves into D:\SNA_gt\hf_cache\ (HF_HOME; TORCH_HOME = hf_cache\torch).
Hugging Face stores large (LFS) files under blobs/<sha256>, so for those files the published hash is the blob name and is compared below. Small git files are named by their git sha1 and cannot be compared that way.
The Detoxify checkpoint name carries the first 8 hex characters of its published sha256 (torch.hub convention); that prefix is compared too.

| file | bytes | sha256 | published hash check |
|---|---|---|---|
| .agent_harnesses.json | 9,285 | 6b9243071c605c41a973720cb3b09dd8419eb0c4a5de23d31ccc1ef8ca665017 |  |
| hub\blobs\.huggingface-shared-blobs | 3 | f1b2f662800122bed0ff255693df89c4487fbdcf453d3524a42d4ec20c3d9c04 | MISMATCH |
| hub\blobs\2b\2b6ef662a7c63db11fa1deb0ecb76497314862b60725166b376d7423b6769bb1 | 500,982,668 | 9efebad6b828ab4a1d1a33d55bd2b9623d1904f157b16921c0f31a41806939c8 |  |
| hub\blobs\2b\2b6ef662a7c63db11fa1deb0ecb76497314862b60725166b376d7423b6769bb1.refs | 130 | 09fa77de329986be81d04b7db7e9818ae2bd05d8e9d5848bd0b377ae01ffa2ad |  |
| hub\blobs\de\de96942de0344f84515de75d9e26290d81909535c2bfaa2513a5f520433cf3a4 | 501,045,531 | 4d24a3e32a88ed1c4e5b789fc6644e2e767500554e954b27dccf52a8e762cbae |  |
| hub\blobs\de\de96942de0344f84515de75d9e26290d81909535c2bfaa2513a5f520433cf3a4.refs | 130 | b5ba9486fad0b480e8361bb821c796ac224ba44e4dce641fdc11f165c63d0914 |  |
| hub\CACHEDIR.TAG | 195 | e8893e2dcb3f4545ef67a0a5b7b769113d38eef1aa61c7c7ba14659b02af955f |  |
| hub\models--albert-base-v2\.no_exist\8e2f239c5f8a2c0f253781ca60135db913e5c80c\added_tokens.json | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |  |
| hub\models--albert-base-v2\.no_exist\8e2f239c5f8a2c0f253781ca60135db913e5c80c\chat_template.jinja | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |  |
| hub\models--albert-base-v2\.no_exist\8e2f239c5f8a2c0f253781ca60135db913e5c80c\special_tokens_map.json | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |  |
| hub\models--albert-base-v2\blobs\34ddbd64a4cd3f2d9d8a9120d3662d0bf91baead | 25 | 994f46754c5bf4014f1aa92d34b1374319c3a6b3f702105cd5b742beaecd18ce | git sha1 name (small file) |
| hub\models--albert-base-v2\blobs\94497932512c0b3a8797ae709a0c157fe79e074d | 1,312,669 | 6e2aa3d5ca4c6841bc36a5028179cb4d63c129931fa18fce38fdb38cec4d2ac3 | git sha1 name (small file) |
| hub\models--albert-base-v2\blobs\c2add1241bd78eba74468c5458e248d6579d1ad1 | 684 | f5b7ef285a15ebbc7043b23284e60ac6f6de8d0a6051e282dfdf81da9351dc03 | git sha1 name (small file) |
| hub\models--albert-base-v2\blobs\c91b8acfa56ccfc80e1cdd854ddcaf9b6c44ab2a | 760,289 | fefb02b667a6c5c2fe27602d28e5fb3428f66ab89c7d6f388e7c8d44a02d0336 | git sha1 name (small file) |
| hub\models--albert-base-v2\refs\main | 40 | 6260570ba8f092e29dd71e2dbc6b0b0356cb742ebc1a2129c3a9e9da406a8f62 |  |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\.no_exist\3216a57f2a0d9c45a2e6c20157c20c49fb4bf9c7\added_tokens.json | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |  |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\.no_exist\3216a57f2a0d9c45a2e6c20157c20c49fb4bf9c7\chat_template.jinja | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |  |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\.no_exist\3216a57f2a0d9c45a2e6c20157c20c49fb4bf9c7\model.safetensors | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |  |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\.no_exist\3216a57f2a0d9c45a2e6c20157c20c49fb4bf9c7\model.safetensors.index.json | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |  |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\.no_exist\3216a57f2a0d9c45a2e6c20157c20c49fb4bf9c7\tokenizer.json | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |  |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\.no_exist\3216a57f2a0d9c45a2e6c20157c20c49fb4bf9c7\tokenizer_config.json | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |  |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\blobs\0a39732b2d8be8e493cab3da68b68cc3e28221de | 898,822 | 06b4d46c8e752d410213d9548eb27a54db70fda0319b6271fb8d59dead5e1cab | git sha1 name (small file) |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\blobs\226b0752cac7789c48f0cb3ec53eda48b7be36cc | 456,318 | 1ce1664773c50f3e0cc8842619a93edc4624525b728b188a9e0be33b7726adc5 | git sha1 name (small file) |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\blobs\2ea7ad0e45a9d1d1591782ba7e29a703d0758831 | 239 | 378eb3bf733eb16e65792d7e3fda5b8a4631387ca04d2015199c4d4f22ae554d | git sha1 name (small file) |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\blobs\baae943f01ad3371bc9d543de3229512dfe27cb8 | 929 | d2fba19997da698157196ba16f5fcb30a97a7551cef6845a0f3d743ee19c6129 | git sha1 name (small file) |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\refs\main | 40 | fb051f764348b568d3fce031ea85fe3292b1f0c45fdb37fc700a82798015ce76 |  |
| hub\models--cardiffnlp--twitter-roberta-base-sentiment-latest\refs\refs\pr\43 | 40 | 5fd7df1774dd31ccda515939b3a17db04888f7bb59e771b111bfeb820bb555e9 |  |
| torch\hub\checkpoints\original-albert-0e1d6498.ckpt | 46,768,043 | c853aed2fb4de6cba1617a0ec2c9c04b881b5220b2da39eee7d24e5a4277c68f | prefix 0e1d6498 does not match |
| xet\logs\xet_20261128T023013719+0200_33408.log | 112,809 | 2cc68bc49f9484c2687c7456eb03299183aea9b9edc8b39ae9c7573ad547023e |  |

Total downloaded model files: 1.05 GB.

Selftests (one tiny forward pass each, CPU): ```{"toxicity": {"model": "toxicity", "cols": ["toxicity", "severe_toxicity", "obscene", "threat", "insult", "identity_attack"], "scores": [[0.008053325116634369, 6.804748409194872e-05, 0.0006704581901431084, 0.00010994415788445622, 0.0002852896286640316, 0.00017360637139063329], [0.9934452772140503, 0.07114343345165253, 0.8623648881912231, 0.004913108889013529, 0.8816219568252563, 0.03350508585572243]], "ntok": [9, 11], "torch": "2.15.0+cpu", "threads": 2, "cuda_available": false, "load_s": 23.3}, "roberta": {"model": "roberta", "cols": ["negative", "neutral", "positive"], "scores": [[0.02215239591896534, 0.13806818425655365, 0.8397794365882874], [0.9495705962181091, 0.040423132479190826, 0.010006286203861237]], "ntok": [9, 11], "torch": "2.15.0+cpu", "threads": 2, "cuda_available": false, "load_s": 213.2}}```
