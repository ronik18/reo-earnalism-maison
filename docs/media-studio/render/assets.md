# Assets and licence ledger (render lane, shot A)

Status: licence recorded, clearance pending. Nothing here is a rights clearance. Clearance for
publication is the owner's decision. All times are UTC from `date -u` on the render box on 2026-12-16.

## 1. Files used

| Item | Value |
|---|---|
| Role | Earth colour map (land, shallow water, ocean colour, ice, topographic shading) |
| Commons title | `File:Land shallow topo 2048.jpg` |
| Commons page | https://commons.wikimedia.org/wiki/File:Land_shallow_topo_2048.jpg (from API field `descriptionurl`; the page itself was not opened) |
| Original URL (API `url`) | https://upload.wikimedia.org/wikipedia/commons/9/91/Land_shallow_topo_2048.jpg |
| Original size (API) | 21600 x 10800 px, 57,631,470 bytes, image/jpeg |
| Commons sha1 (of the original) | `fea08a183c2edf2e832b7f34ece58e5efc54e654` |
| Exact URL fetched | https://upload.wikimedia.org/wikipedia/commons/thumb/9/91/Land_shallow_topo_2048.jpg/3840px-Land_shallow_topo_2048.jpg (Commons' own 3840 px thumbnail, not the original) |
| Fetched file | 3840 x 1920 px, 1,105,175 bytes, HTTP 200, fetched 2026-12-16 14:46:15 UTC |
| My sha256 of the fetched bytes | `2259add157c46894faab34646ec1a4cb3c3bd3ca9de4753300a58899ef2fbdf6` (pinned in `fetch_earth_map.py`) |
| Commons API record fetched | 2026-12-16 14:46:02 UTC, `prop=imageinfo&iiprop=url|size|sha1|mime|extmetadata` |
| `LicenseShortName` | `Public domain` |
| `UsageTerms` | `Public domain` |
| `Permission` | none (field empty) |
| `Copyrighted` / `AttributionRequired` | `False` / `false` |
| `Artist` | `Reto Stöckli/NASA GSFC (land surface, shallow water, clouds); Robert Simmon (ocean color, compositing, 3D globes, animation); MODIS Land Group; MODIS Science Data Support Team; MODIS Atmosphere Group; MODIS Ocean Group; USGS EROS Data Center (topography); USGS Terrestrial Remote Sensing Flagstaff Field Center (Antarctica); Defense Meteorological Satellite Program (city lights).` |
| `Credit` (HTML stripped) | `https://visibleearth.nasa.gov/view.php?id=57752 (image link)`; the link target is `https://eoimages.gsfc.nasa.gov/images/imagerecords/57000/57752/land_shallow_topo_21600.tif` |
| Stated NASA source | NASA Visible Earth record 57752 (page not opened: host not allowed here) |

The Commons description says the land and coastal ocean are based on surface observations from June to
September 2001 (MODIS, Terra), with topographic shading from GTOPO 30. City lights are mentioned in the
description; I did not check whether this particular colour file contains them.

Width is 3840 px, below the 4096 to 8192 px that was wanted. Commons serves only its standard thumbnail
widths without a throttle; the 57 MB original was not requested.

## 2. Clouds: not obtained

No separate cloud map was found. Guessed titles for the "Cloud combined" map and a night-lights map did
not exist on Commons (many `missing` replies); the Commons search endpoint answered "too busy" once and
HTTP 429 three times. The only candidate found was `File:Land ocean ice cloud hires.jpg` (8192 x 4096,
10,240,470 bytes, Commons sha1 `2c9fc0c990c5951f2897c10789ad77822f2364eb`, `LicenseShortName` "Public
domain", no Artist or Credit in the record). It has clouds baked into the colour image, so it is not a
usable cloud shell without a derivation step. Its download returned HTTP 429 at 14:46:25 UTC and again
after a 60 s wait at 14:47:32 UTC, so I stopped, as instructed. Nothing from it is used.

Also seen, not used: `File:Land ocean ice 2048.jpg` (2048 x 1024) is tagged `CC BY-SA 3.0` on Commons
with `Credit` http://visibleearth.nasa.gov/view.php?id=57730 (uploaded by a Commons user). The same kind of
NASA imagery carries a different licence tag on a different Commons copy. This is one more reason the owner
should look at the NASA record itself before clearing anything. It was not downloaded.

Result: the cloud shell in the film is procedural noise (`earth_spin.py` without `--clouds`). `--clouds` is
implemented and was exercised only with a synthetic test image, not with real data.

## 3. NASA's own usage guidance

- URL: https://www.nasa.gov/nasa-brand-center/images-and-media/ (HTTP 200, no redirect)
- Fetched: 2026-12-16 14:46:25 UTC
- sha256 of the HTML: `eb6378d594835d1bb30f128382b08c04cf6bfc9153f6470c3e3085b6e34fbaec` (317,613 bytes)

Quoted exactly from the page text:

> The NASA Insignia, Logotype, identifiers, and imagery are not in the public domain. The use of the Insignia, Logotype and NASA identifiers is protected by law, and imagery is made available for use consistent with Media Usage Guidelines.

> NASA content – images, audio, video, and media files used in the rendition of 3-dimensional models, such as texture maps and polygon data in any format – generally are not subject to copyright in the United States. You may use this material for educational or informational purposes, including photo collections, textbooks, public exhibits, computer graphical simulations and Internet Web pages.

> NASA content used in a factual manner that does not imply endorsement may be used without needing explicit permission. NASA should be acknowledged as the source of the material.

> NASA occasionally uses copyright-protected material of third parties with permission on its website. Those images will be marked identified as copyright protected with the name of the copyright holder. NASA's use does not convey any rights to others to use the same material. Those wishing to use copyright protected material of third parties must contact the copyright holder directly.

Commercial use, quoted:

> If the NASA material is to be used for commercial purposes, including advertisements, it must not explicitly or implicitly convey NASA's endorsement of commercial goods or services.

> For use of NASA images clearances may be necessary for images that include any NASA logos or NASA employees to be used as cover art or in promotional content. Otherwise, NASA imagery can be generally used editorially within published works that are not promotional in nature.

The same page has a section on "Super Intelligence (SI) Applications" (generative AI). It says, among
other things, "NASA does not permit our Insignia (i.e., NASA Meatball, Worm logotype, or Seal) to appear
with SI generated imagery". This film's Earth is a deterministic Blender render, not generated imagery, but
the owner should read that section before deciding on the film's credits and on any AI-labelled use.

Note the word "generally": the guidance does not say "public domain" or "no restrictions". It says NASA
content is generally not subject to copyright in the United States. Rights outside the United States are
not addressed by what I read.

## 4. Attribution line the film should carry

Suggested end-card or description text:

> Earth imagery: NASA Earth Observatory / Visible Earth "Blue Marble" (Reto Stöckli, Robert Simmon; MODIS; USGS), via Wikimedia Commons. Rendered by Earnalism.

Rules from the NASA text above: acknowledge NASA as the source; do not imply NASA endorses the film, the
channel or any product; do not show the NASA insignia, meatball, worm or seal.

## 5. Not verified

- The NASA Visible Earth item page (record 57752) was not opened. Its host (visibleearth.nasa.gov) is not
  allowed in this environment and I did not probe it. The Commons record is a secondary record of NASA's
  terms, written by a Commons contributor, not NASA.
- I did not open the Commons file page or its edit history; only the API record was read.
- The Commons `sha1` is for the 21600 px original. I did not download the original, so the fetched
  thumbnail's bytes are not matched to any Commons-published hash; only my own sha256 is pinned.
- Whether the thumbnail is a faithful downscale of the original was not checked.
- No legal review. Rights outside the United States were not assessed.
- Whether the film counts as "educational or informational" or "commercial" use under NASA's text is a
  call for the owner (a monetised YouTube film may be viewed as commercial).
- Stars, atmosphere rim and procedural clouds are generated in `earth_spin.py`; no third-party asset.
- Fonts, Blender (GPL) and Manim (MIT) are tools only; their licence texts were not audited.

## 6. Network record

Requests to commons.wikimedia.org and upload.wikimedia.org: 13 (5 returned data, 7 returned HTTP 429,
1 was a "search too busy" reply). One request to www.nasa.gov. Generic User-Agent
`render-lane-fetch/1.0 (automated; low volume)` throughout. Two search requests were sent seconds apart
before the first 429 was understood; later retries waited at least 60 s. NASA image hosts and
naturalearthdata.com were not contacted.

## 7. Principal's own checks (16 Dec 2026, 15:19 to 15:21 UTC)

Run by the principal after the worker's report, on this machine.

- `fetch_earth_map.py` run over the network into an empty name: one HTTP 429, a 60 s wait, then HTTP 200; 1,105,175 bytes,
  sha256 `2259add157c46894faab34646ec1a4cb3c3bd3ca9de4753300a58899ef2fbdf6`, equal to the pin. Exit 0.
- Projection and orientation, sampled from the downloaded pixels at ten known places (longitude -180 at the left edge,
  0 at the centre, north at the top): Gulf of Guinea 0 E 0 N, mid Pacific 150 W 0 N and Indian Ocean 80 E 30 S are ocean
  blue; Congo basin 22 E 0 N and Amazon 62 W 4 S are forest green; Sahara 10 E 23 N and central Australia 134 E 25 S are
  desert colours; Greenland 40 W 72 N is white; Tibet 88 E 33 N is brown; 0 E 85 S is Antarctic grey-white. All ten are
  where an equirectangular map centred on Greenwich puts them. The file is not mirrored and not shifted.
- Commons page revision, read from the Commons API with one request: `lastrevid` 909934140, revision time
  2024-08-15T21:30:27Z. The supervisor's independent reader reports the same revision, the same original size
  (21600 x 10800) and the same credit, and that the Commons page carries the NASA United States public-domain notice.
- Four frames (1, 49, 97, 144) rendered again with the committed script and the pinned map, Cycles on the CPU at
  1280 x 720: each differs from the worker's frame by at most 0.006 of 255 (mean absolute difference per channel).
- Looked at the contact sheet: north is up, South America is left of Africa, the surface moves west to east, and the
  ground has stopped by frame 100 while the cloud shell still differs between frames 100 and 144.

What these checks do not show:

- A United States public-domain notice is not a worldwide clearance. Publication clearance is a separate gate and has
  not been given by anyone.
- `File:Land ocean ice cloud hires.jpg` (8192 x 4096) is a still picture with cloud already in it. It is not a
  cloud-only layer and is not moving cloud. It is not used, and nothing here describes it as a cloud map.
- The cloud shell in the test shot is procedural noise. It is an illustration and it looks like one: soft white
  patches, not real weather. It is below film quality. For the film, the shot is rendered without the shell, or with
  real cloud data under terms that have been read; that choice belongs to the film's own acceptance (package G2).
- The 3840 px file is a Commons-made reduction of the 21600 px original. It is enough for a 720p or 1080p globe that
  fills part of the frame, not for a close pass over the surface.

