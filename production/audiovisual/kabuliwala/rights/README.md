Kabuliwala rights statement (gate G1): the owner's own words, written by the owner only.
Copy source-rights.template.json to source-rights.json in this same folder (the evidence path is relative to it) and fill five fields: basis ("public_domain"), by (your name), quote (your own words clearing this text), at (ISO time), input_sha256.
input_sha256 to paste: 1fd5a771f09df1f45f339dff32ce5caba8e7083d4d3b456c5af07606180a0fc6 (input/kabuliwala.bn.md, as make printed it); any edit to that file changes it.
Leave regions and evidence as they are (editing evidence-public-domain.txt changes its sha256), and do not write the word DRAFT in capitals anywhere in the file.
Then run, from skills/earnalism-audiovisual/software: python3 -m eav.cli make <root>/input/kabuliwala.bn.md --root <root> --langs bn --slug kabuliwala --source-lang bn --rates <repo>/production/audiovisual/rates.json --rights <root>/rights/source-rights.json
