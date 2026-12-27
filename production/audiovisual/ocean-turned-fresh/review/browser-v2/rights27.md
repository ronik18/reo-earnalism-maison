# Ocean v2.7 · source changes

Use final27/final-assets.json for the 208 inventory entries, including inputs, derived shots and deliverables. The existing shot-specific clearances described in rights26.md continue only for retained uses. The register records credit, licence and SHA-256 separately. The release scope remains the owner's educational film. No benchmark media entered the cut.

* Removed the ISS photograph and previous polar plate. Shots 25 and 65 use original tangent-ray models for sunrise and twilight. The Greenland material following sunrise retains its original source credit.
* In shots 25, 37, 90 and 65 the cloud texture is the existing NASA Goddard data credited to Reto Stöckli, digest cf8624a20779435f70d32372f0ab0c43f2c781e527c1f902c6b3c894d2e0455c. The source register carries the full technical credit and captured NASA usage conditions. The description credits the data and distinguishes illustrated motion. Existing ground and night data retain their own terms.
* The fish, water, sea ice, flow and rock sections use original artwork and models. The register includes hashes of the render and composition code. The two shorter source excerpts stay within previously assessed footage. The organism extension restores the corresponding part of the earlier approved shot.
* The arrangement of A Line in the Water uses the film's existing musical material and original instrumental parts. The wind, water and surf recordings retain their source credits. Existing narration and pickups are unchanged. No new voice, purchased material or paid generation was used.

The dependency checks are in audit27.py. They verify inventory consistency, programme hashes, captioned credit pixels for shots 72 and 73 and decoded frame equality for the four orbital sequences. They do not independently determine permissions.
