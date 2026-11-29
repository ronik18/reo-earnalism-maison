# Codex prompt: run the scene 14 shot 11 stills job (stills-f01s014-fix-r4), GPU

You are operating Google Colab in the owner's signed-in browser. This job draws 3 candidate stills for বিচারক scene 14,
shot 11: Hem's mother beside the empty cot, hand to her mouth, with a brass pot fallen on the floor. The mother is drawn to
match her look in shot 7. Forecast: about 0.3–0.9 compute units; the booking is 0.88. The notebook downloads its own
inputs and uploads its own outputs, so you download nothing.

Steps:

1. Open the notebook from Drive in Colab: https://colab.research.google.com/drive/1uh4WBTqVtqAaU0ByzFf_2HfTOJfKTXcG
   It is in Drive folder `earnalism-audiovisual/bicharak/stills-f01s014-fix-r4/`, next to `exchange.json`. Do not move,
   rename, open or copy `exchange.json`, and never paste its contents anywhere.
2. Go to Runtime → Change runtime type and pick **A100 GPU** if it is offered; otherwise pick **L4 GPU**. Either works
   (the notebook adapts to an L4). Leave High-RAM as Colab sets it. Save.
3. Open the resources panel (Runtime → View resources) and write down the **compute units balance**.
4. In the **first cell**, change `RUN = False` to `RUN = True`. Change nothing else in any cell.
5. Run all (Runtime → Run all). If Colab asks to mount Google Drive, allow it for the owner's account.
6. Wait until the last cell finishes. It typically takes 10–20 minutes, mostly downloading the model.
   - If a cell stops on purpose ("already complete", a GPU check, a time limit), copy its message exactly and do not
     work around it.
   - If a cell fails with an error, copy the last 30 lines of its output.
7. Run Runtime → Disconnect and delete runtime.
8. Refresh the resources panel and write down the compute units balance again.
9. **Run it once only.** Do not press Run all a second time, even after a browser crash; report what you saw instead.

Report back in exactly this form:

```
Job: stills-f01s014-fix-r4
Runtime: <A100 or L4>
Balance before: <number>
Balance after: <number>
Finished: yes / no
Last cell output (last 30 lines): <paste>
Anything unexpected: <text or "none">
```
