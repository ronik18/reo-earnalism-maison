# Codex prompt: split big output files in Drive (b1, thakurda), 6 job(s), CPU only

You are operating Google Colab and Google Drive in the owner's signed-in browser for the Earnalism project. This small notebook only
copies big files in already-finished jobs' Drive folders into 8 MiB parts in a new `_chunks` folder. It needs no GPU.

Rules:
- Spend nothing. Do not upgrade any plan or add a payment method. Use a **CPU runtime** (Runtime → Change runtime type → CPU / None), never a GPU.
- Never open, move, rename or copy `exchange.json` or paste any URL with a signature; never copy a secret value.
- Do not publish, share, delete or edit anything other than what a step says. Do not touch the job folders themselves. If a page asks for a sign-in, a code or a payment, stop and report what it asks.

Jobs: film-clips-c4fb94c8, film-clips-a305f486, film-clips-8b4e5438, film-clips-243e17a2, film-clips-ae371122, film-clips-2659a8a4

## Steps

1. Get the notebook into Colab. Either open it from GitHub in Colab:
   https://colab.research.google.com/github/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/batches/chunks-b1/drive_chunks.ipynb
   (File → Open notebook → GitHub tab, signed in as the owner, if the link asks), or download `drive_chunks.ipynb` from
   https://github.com/ronik18/reo-earnalism-maison/blob/claude/wonderful-bardeen-s9k90x/production/audiovisual/thakurda/batches/chunks-b1/drive_chunks.ipynb (Download raw file button) and upload it to Colab (File → Upload notebook).
2. Runtime → Change runtime type → **CPU** (no GPU, no TPU). Save.
3. In the **first code cell** change `RUN = False` to `RUN = True`. Change nothing else.
4. Runtime → Run all, **once**. Allow the Google Drive mount for the owner's account.
5. Wait until the output says `chunking finished` (the runtime then ends itself). A cell that fails: copy its last 30 lines; do not run it again.
6. In Drive open `earnalism-audiovisual/thakurda/_chunks/` and check there is one folder per job with `.part000` files and `.parts.json` files.

Report back in exactly this form:

```
Runtime: CPU
Finished (saw "chunking finished"): yes / no
Lines printed: <paste every "split ..." and "SKIP ..." line>
_chunks folder in Drive lists a folder for each job: yes / no
Anything unexpected: <text or "none">
```
