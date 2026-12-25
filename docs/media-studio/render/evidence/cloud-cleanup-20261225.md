# Cloud container cleanup, 25 December 2026 (UTC 24 December, late)

Section U method. Superseded local master copies, to make room for the last Earth revision. Before removal: each manifest tracked and unchanged in git, each local file equal to its manifest by sha256, each stored object present in the private store (media-check --sha). Sidecars, manifests and every other file stay. Restore with `eav media-pull`.

Free before: 3.3G

| file | bytes | sha256 |
|---|---|---|
| production/audiovisual/earth-stops/master-v11/media/private-master-v11.mp4 | 396728113 | 1078c37f60d04129a972f6ce738dd10ca3286a83e848d955ed5c706f4bba4adb |
| production/audiovisual/earth-stops/master-v13/media/private-master-v13.mp4 | 396634228 | b3065a0dca32c5748b5f4e5d3d9b0dfd968a8602b61cc869701a4ca8b2d12a59 |
| production/audiovisual/earth-stops/master-v14/media/private-master-v14.mp4 | 396248332 | 822418adf58a9efdc8df70fc33122f0d28818f522186111444ef6f5568c6d33e |

Free after: 4.4G

- 25 December: removed the local copies of private-master v15 and v17 (mp4) after media-check --sha passed; both stay in the private store.
