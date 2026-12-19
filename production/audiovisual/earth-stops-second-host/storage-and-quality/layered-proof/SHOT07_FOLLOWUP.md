# Shot 07 highlight, motion and storage follow-up

The owner's cinematic and publication hold remains in force. The original D
movie and the A/B comparison movies retain their SHA-256 pins. The tests
below were offline and made no provider request.

## Highlight and registration controls

The original D cloud patch at frames 64, 80 and 113 was compared with the
decoded D delivery at identical pixel coordinates. Native and delivery
95th-percentile luma differ by about one 8-bit level. No pixel in the tested
area is near code 250 in either version. The flat area is already visible
before encoding. In the controlled patch 30–58% of samples have at least
0.95 combined cloud opacity. The source map's hard upper density cutoff
affects about 1.3% of its global samples.

An offline single-scattering control added direct-beam attenuation within the
same finite stratum and held the original fixed camera, solar direction,
diffuse term and coverage. It reduced local cloud contrast in all three frames,
so preserve it as a rejected experiment. It is neither measured weather nor
a full multiple-scattering implementation.

The strongest flagged pair is 100→101. Ground-only pixels are exactly equal
in the flagged patch. The shadow-only version moves no registered integer
pixels. Adding the cloud layer reproduces the same apparent displacement in
the native image and the delivery decode, one pixel vertically and five
horizontally. An unobstructed ground patch registers zero drift in all three
ablation variants. Keep the mixed-region registration result with its scope
and use the actual ground layer or independently clean anchor regions to test
ground position. No global motion acceptance is inferred.

## Single-source bounded-cache option

The existing cache and encoder now accept `prefetch=False`. The default
continues to prefetch one adjacent asset. The optional single-source mode
retains exact pin checks, the volume lease, provider preflight, the same
decoder, the continuous encoder, and both approval checks. It removes the
current verified cache copy before staging the next one.

The exact local 06–08 fixture with real single- and multipart boundaries
produced a byte-identical H.264 movie. All 718 frames, audio and subtitles
matched the previous output. The fixture reservation dropped from 592,799,560
to 321,687,363 bytes. Across the historical 65-shot capacity forecast with
provisional shot 07 size, serial mode reduces the peak by 175,339,779 bytes.
This forecast cannot choose a final source, provision a cloud service, lower
the master quality or authorize a build.
