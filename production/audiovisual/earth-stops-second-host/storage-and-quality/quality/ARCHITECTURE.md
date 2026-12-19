# Earth rendering correction and proof sequence

The controlled still recovers high-frequency cloud structure while holding the camera and timing fixed. It preserves the thin-shell mechanism and therefore leaves cloud volume, shadow separation and the original camera experience unresolved. The cloud estimate was derived from a composite. Some high-frequency traces could follow terrain or snow edges. Verify these against the original RGB and cloud-only maps before adopting it.

## Source and lighting

Use the pinned 8K surface and water mask. Compare the existing 2048 cloud coverage, the 8192 private coverage estimate and an observational cloud-height and optical-thickness swath as distinct inputs. NASA MODIS MOD06_L2 supplies 1 km and 5 km swath products. Align time, coverage, coordinates and quality flags. A regional swath cannot stand in for a contemporaneous global cloud field. Use a regional region-of-interest to qualify that workflow before designing a mosaic or a longer production render. Record source conditions, credits, derivatives and exact review hash in the existing rights ledger. [NASA MOD06_L2](https://ladsweb.modaps.eosdis.nasa.gov/missions-and-measurements/products/MOD06_L2)

For a matched control, keep the ground mesh, camera pose and physical timing fixed while changing one of coverage, optical depth, cloud height or water shading. Keep measured cloud height separate from clearly described optical modelling beneath the measured top. Use sRGB review stills and BT.709 video. Watch for a second shoreline in the cloud layer, spurious silver speckle, washed-out cloud tops and an artificial solid atmosphere ring.

## Cinematic continuity

Give the viewer a fixed geographic anchor through the sudden-stop explanation. Motion comes from the relative movement of the atmosphere. Reserve new camera movement for an editorially distinct approach or establishing beat and explain the frame of reference if a move can be confused with rotation. For transitions into latitude diagrams, carry the same geographic orientation, equator or landmark over the first shot boundary. Add diagram labels after that landmark has registered. Hold enough contrast for motion and captions without obscuring the photographed or modelled feature.

Preserve the approved narration and exact sentence anchors. Keep the actual explanatory physics, presentational time-lapse and modelled imagery disclosures separate. Reuse the technical colour-tagging patch and run the final delivery encodes once through the chosen qualified pipeline. The lossless B profile is a diagnostic separation of delivery losses. Its 397 MB for 29.92 seconds is materially larger than the reviewed 111 MB file. Reforecast the actual final profile.

## Cost and timing

The Mac uses an existing, local CPU Blender runtime. The first fully finished controlled frame took 292.98 seconds including cold atmospheric cache. Earlier qualified adjacent frames using the same geometry were materially faster after warmup. Measure the burst's sustained rate before estimating a longer proof. The short burst uses 12 consecutive frames, including one preserved result. Hold broader rendering until the device and independent comparison establishes an improvement worth scaling. No GPU workload or storage expansion is needed for the current proof. Existing Colab Pro+ is a fallback that would need a fresh include-only capacity check, same-input test, rights-safe private transfer and acceptance of host differences before use.
