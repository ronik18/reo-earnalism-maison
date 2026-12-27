# Ocean v2.8 · changes from the reviewed v2.7 inventory

The inventory is cumulative. See rights27.md for the previous cut. This review covers the two photographic textures and the local rendering, compositing and audio changes. No third-party soundtrack or speech is added. The new models incorporate photographs. The label “Model” and description distinguish them from recorded orbital footage. No reference-pack frame is included.

## NASA textures

[Conditions of use](https://eol.jsc.nasa.gov/FAQ/default.htm#terms) read 27 December 2026. The captured terms SHA-256 is a490f89a0736f1bb27f061885b368a4bb641585ec721bf8a982fc73c2f1a430f. The two selected photographs show the Earth limb without visible persons, insignia, advertising, copyrighted insertions or separately credited third-party imagery. The film uses the textures for educational explanation and identifies the NASA source without suggesting endorsement. This review makes no blanket public-domain claim. The register's detailed NASA terms qualify the coarse direction-check category.

* Shot 25 uses [ISS067-E-264803](https://eol.jsc.nasa.gov/SearchPhotos/photo.pl?mission=ISS067&roll=E&frame=264803), 5568 by 3712, SHA-256 57b76bf9d38a27d174065c361b614292ee91d6a41fe2e3c41594e5bd6b660535. The official [NASA article](https://www.nasa.gov/image-article/first-rays-of-an-orbital-sunrise-illuminate-earths-atmosphere/) describes a southern Pacific sunrise. Article SHA-256 5904de5bf7cdfd41c140e6b44f2616527904060f0092a3583f19881b4eadec3b. The reviewer reported a sunset tag. The film uses it for the material in an illustrative sunrise. It does not locate the photograph over Greenland or use it to prove an event. The following Greenland footage retains its original attribution.
* Shot 65 uses [ISS071-E-67117](https://eol.jsc.nasa.gov/SearchPhotos/photo.pl?mission=ISS071&roll=E&frame=67117), 8256 by 5504, SHA-256 cd0151a9bc2e1184edf993e7f7913b74068b927ec8570626a2fd0ba2fef2a9dd. See rights26.md for the original source record and conditions. The earlier photograph treatment was removed from v2.7. This new use is a separate model after the organism caption. The full required acknowledgement for both images appears in the description.
* The NASA clip searches supplied viewing tests only. No part of those time-lapses was incorporated.

## Original layers

ship28.py and ship28.cpp apply contact shading and render the displacement inset at 16 samples per pixel from the registered section source. Their receipts identify source layers and program hashes. biology28.cpp uses the functions preceding main in sections27.cpp. Build with the first 125 lines as an included header, with the project folder on the include path. direct28.py places the text after particles. The ion-exchange inset overlays shot 59 of the previous registered edit. The opening orbital simulation uses sun28.py and sun28.cpp, and twilight uses proof28.py and limb28.cpp. The existing voice and score components are recorded in the previous inventory. The new mix from tide28.py is bound in evidence/28/gain.json.

## Revised opening proof

The first opening-minute proof was held. Evidence for the second uses minuteB.json. Shot 4 uses the same registered ocean source plus salts28.py. The magnified sphere and marker positions are illustrative. Shots 6 and 7 now use the original section geometry with ship28b.cpp and ship28b.py. The inset is projected at 560 pixels per metre, 28 times the wide scale of 20 pixels per metre. The second music pass accents28.py uses the original score's instruments and timing. The final audio digests are in evidence/28/accents.json, which supersedes the first proof mix for the release candidate. No paid media were requested.

## Final opening mix

The sound retest used resolve28.py to change the musical phrasing on the 36.8–61.77 s interval only. The final voice and companion stems are identified by evidence/28/resolution.json, superseding the intermediate accents mix. The embedded AAC stream was encoded directly from that master PCM and independently re-encoded for packet hash equality. No new recording or paid audio service was used.
