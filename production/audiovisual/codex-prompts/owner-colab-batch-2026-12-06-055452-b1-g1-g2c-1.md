# Codex prompt: Colab batch b1-g1-g2c (thakurda), 6 job(s) in ONE runtime

You are operating Google Colab and Google Drive in the owner's signed-in browser (Colab Pro) for the Earnalism project. This is a single
notebook that runs all the jobs below back to back in one runtime, so you ask Colab for a GPU once, not once per job.

Rules:
- Spend nothing beyond the compute units the batch uses. Do not upgrade any plan or add a payment method.
- Never open, move, rename or copy `exchange.json` or paste any URL with a signature; never copy a secret value.
- Do not publish, share, delete or edit anything other than what a step says. If a page asks for a sign-in, a code or a payment, stop and report what it asks.

Jobs in this batch (in this order): film-clips-c4fb94c8, film-clips-a305f486, film-clips-8b4e5438, film-clips-243e17a2, film-clips-ae371122, film-clips-2659a8a4

## Steps

1. **Stage the files first. Nothing else may start until this step is verified.** On 6 Dec 2026 the first run of this batch skipped every job
   in 5 seconds because the job folders were never created in Drive. In Google Drive (My Drive) make sure these exist, and change nothing else:
   - `earnalism-audiovisual/thakurda/batch-b1-g1-g2c/colab_batch.ipynb`. If missing, download it from
     https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/batches/b1-g1-g2c/ (`colab_batch.ipynb`, Download raw file button) and upload it into that Drive folder (create the folder path if absent).
   - `earnalism-audiovisual/thakurda/film-clips-c4fb94c8/`: `inputs.zip` (83.9 MB) and `film_clips.ipynb` (0.0 MB). Download both from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-c4fb94c8/ (Download raw file button, signed in as the owner) and upload them into that Drive folder (create the folder if it is absent).
   - `earnalism-audiovisual/thakurda/film-clips-a305f486/`: `inputs.zip` (2.6 MB) and `film_clips.ipynb` (0.0 MB). Download both from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-a305f486/ (Download raw file button, signed in as the owner) and upload them into that Drive folder (create the folder if it is absent).
   - `earnalism-audiovisual/thakurda/film-clips-8b4e5438/`: `inputs.zip` (2.1 MB) and `film_clips.ipynb` (0.0 MB). Download both from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-8b4e5438/ (Download raw file button, signed in as the owner) and upload them into that Drive folder (create the folder if it is absent).
   - `earnalism-audiovisual/thakurda/film-clips-243e17a2/`: `inputs.zip` (1.2 MB) and `film_clips.ipynb` (0.0 MB). Download both from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-243e17a2/ (Download raw file button, signed in as the owner) and upload them into that Drive folder (create the folder if it is absent).
   - `earnalism-audiovisual/thakurda/film-clips-ae371122/`: `inputs.zip` (1.2 MB) and `film_clips.ipynb` (0.0 MB). Download both from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-ae371122/ (Download raw file button, signed in as the owner) and upload them into that Drive folder (create the folder if it is absent).
   - `earnalism-audiovisual/thakurda/film-clips-2659a8a4/`: `inputs.zip` (0.9 MB) and `film_clips.ipynb` (0.0 MB). Download both from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-2659a8a4/ (Download raw file button, signed in as the owner) and upload them into that Drive folder (create the folder if it is absent).
   Then open each of those folders in Drive and check that both files are listed with about the sizes above. **If any file is missing or
   any download or upload fails, stop here: do not open Colab, do not run anything, and report which file and what the page said.**
2. Open `colab_batch.ipynb` from `earnalism-audiovisual/thakurda/batch-b1-g1-g2c/` in Colab. Runtime → Change runtime type → **A100 GPU** first (an L4 only if no A100 is offered). Save. Do this **before** connecting, so Colab allocates the GPU you chose in one step.
3. If Colab does not give you an A100 or an L4 (a T4, no GPU, or "unavailable"): Runtime → Disconnect and delete runtime, wait one minute, and try again, A100 first and then L4. Stop after 6 tries and report exactly what Colab said each time. Never keep a T4 runtime.
4. Open the resources panel (Runtime → View resources) and write down the **compute units balance**.
5. In the **first cell** change `RUN = False` to `RUN = True`. Change nothing else.
6. Runtime → Run all, **once**. Allow the Google Drive mount for the owner's account. If a Secrets prompt offers notebook access to `HF_TOKEN`, allow it.
7. Keep the tab open until the last cell prints `batch finished`. The notebook ends the runtime itself. A cell that stops on purpose or fails: copy its message exactly; do not work around it and do not press Run all again, even after a browser crash.
8. Refresh the resources panel and write down the **balance after**.

Report back in exactly this form:

```
Batch: b1-g1-g2c
Staging verified (each job folder lists inputs.zip and its notebook, sizes): yes / no
Runtime: <A100 or L4>
Allocation tries: <number> (what Colab said on each failed try)
Balance before: <number>
Balance after: <number>
Batch finished (saw "batch finished"): yes / no
batch-summary.json in the Drive folder batch-b1-g1-g2c: yes / no (paste its contents)
Drive folders with manifest.json: <list the job ids that have one>
Last cell output (last 30 lines): <paste>
Anything unexpected: <text or "none">
```
