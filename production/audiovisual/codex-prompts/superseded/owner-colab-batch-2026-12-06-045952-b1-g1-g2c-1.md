# Codex prompt: Colab batch b1-g1-g2c (thakurda), 6 job(s) in ONE runtime

You are operating Google Colab and Google Drive in the owner's signed-in browser (Colab Pro) for the Earnalism project. This is a single
notebook that runs all the jobs below back to back in one runtime, so you ask Colab for a GPU once, not once per job.

Rules:
- Spend nothing beyond the compute units the batch uses. Do not upgrade any plan or add a payment method.
- Never open, move, rename or copy `exchange.json` or paste any URL with a signature; never copy a secret value.
- Do not publish, share, delete or edit anything other than what a step says. If a page asks for a sign-in, a code or a payment, stop and report what it asks.

Jobs in this batch (in this order): film-clips-c4fb94c8, film-clips-a305f486, film-clips-8b4e5438, film-clips-243e17a2, film-clips-ae371122, film-clips-2659a8a4

## Steps

1. In Google Drive (My Drive) make sure these exist, and change nothing else:
   - `earnalism-audiovisual/thakurda/batch-b1-g1-g2c/colab_batch.ipynb`. If missing, download it from
     https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/batches/b1-g1-g2c/ (`colab_batch.ipynb`, Download raw file button) and upload it into that Drive folder (create the folder path if absent).
   - `earnalism-audiovisual/thakurda/film-clips-c4fb94c8/` must hold `inputs.zip` and `film_clips.ipynb`. If either is missing, download it from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-c4fb94c8/ (Download raw file button, signed in as the owner) and upload it into that Drive folder.
   - `earnalism-audiovisual/thakurda/film-clips-a305f486/` must hold `inputs.zip` and `film_clips.ipynb`. If either is missing, download it from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-a305f486/ (Download raw file button, signed in as the owner) and upload it into that Drive folder.
   - `earnalism-audiovisual/thakurda/film-clips-8b4e5438/` must hold `inputs.zip` and `film_clips.ipynb`. If either is missing, download it from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-8b4e5438/ (Download raw file button, signed in as the owner) and upload it into that Drive folder.
   - `earnalism-audiovisual/thakurda/film-clips-243e17a2/` must hold `inputs.zip` and `film_clips.ipynb`. If either is missing, download it from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-243e17a2/ (Download raw file button, signed in as the owner) and upload it into that Drive folder.
   - `earnalism-audiovisual/thakurda/film-clips-ae371122/` must hold `inputs.zip` and `film_clips.ipynb`. If either is missing, download it from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-ae371122/ (Download raw file button, signed in as the owner) and upload it into that Drive folder.
   - `earnalism-audiovisual/thakurda/film-clips-2659a8a4/` must hold `inputs.zip` and `film_clips.ipynb`. If either is missing, download it from https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/jobs/film-clips-2659a8a4/ (Download raw file button, signed in as the owner) and upload it into that Drive folder.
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
