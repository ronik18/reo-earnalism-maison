# Subscribe pointer end card (Thakurda, 9 Dec 2026)

Follows the owner's 3 s brand intro unchanged (skills/earnalism-video/software/assets/standard-intro/v1/landscape.mp4,
byte-identical to the Drive copy). Its last frame is held for 4.5 s and anim.html is drawn over it frame by frame
(`node shot.js <dir>` writes fr/fNNN.png at 24 fps, 108 frames; render(t) is the timeline). The logo pixels are never touched.
Motion: Subscribe pill rises, a clean pointing hand (index out, three curled fingers) hops three times like the logo's red L,
taps, the pill turns to Subscribed with a ripple, a bell rings. Sounds are original synthesis (tap, tick, bell). The button is a
generic red pill, not the YouTube logo.

anim2.html / shot2.js: the same animation with a time warp (KEYS) so the tap, Subscribed state and bell land on spoken words; 284 frames at 24 fps for the 14.8 s Bengali end card. Welcome and appeal takes live in production/audiovisual/thakurda/welcome/.

Public-site switch (12 Dec 2026): the separator and address sit in `<span id=site>`. shot.js and shot2.js read
`contracts/public-site.json` and remove `#site` while `website_public` is false; they stop if the contract is unreadable.
Sparks draw beneath the appeal line (`#sparks{z-index:-1}`) so none crosses the Bengali text.

anim3.html / shot3.js: the overlays of the end sequence (references/bookends.md), driven by software/scripts/end_sequence.py: the next video's title card (next-videos.json holds each line's next video), and Like then Subscribe (9:16: Follow) with the pointer, in English or Bengali. Generic buttons; the website line follows contracts/public-site.json; the top-right is left for the logo watermark. anim.html and anim2.html stay as they are, so Thakurda's card can be rebuilt.
