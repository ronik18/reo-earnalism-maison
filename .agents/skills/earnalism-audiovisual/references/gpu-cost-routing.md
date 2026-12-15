# GPU cost routing (owner, 14 Dec 2026)

The owner asked for "a cost-optimized path without compromising quality" across Colab, Modal and RunPod, and lifted
every month cap ("Remove all per month cap on the resource usage"). Per-title caps stand. Quality is fixed first:
an editing or stills job runs its model in bf16 on a GPU with at least 70 GiB (`min_vram_gib` 70), never 8-bit or
NF4. The route is then chosen on cost, with no difference in output.

## What the same job costs on each route

| Route | 80 GB-class GPU | Cost per GPU hour | Source |
|---|---|---|---|
| RunPod | A100 80GB PCIe | **US$2.11** (median of 21 runs) | our run records, `modal-requests/*.json` |
| Modal | A100-80GB | **US$6.20** (median of 8 runs) | our run records (GPU plus CPU, memory and start overhead) |
| Colab | A100 80GB / G4 96GB / H100 | about 7-9 / 9-10 / 18 CU per hour, at US$0.10 per CU | other users' 2026 measurements, not measured here; Colab publishes no rate |

One Qwen-Image-Edit candidate at 40 steps took about 130 s on the RunPod A100 80GB, after a model load of about
10 minutes per pod (runs 13b, 13f and 13n).

## Route order

1. **RunPod (default).** About a third of Modal's price for the same GPU and model, fully automatic, with no owner
   time. Put every edit or stills item that is ready into one job, so the 10-minute model load is paid once.
2. **Colab (when it is genuinely cheaper).** Use it when the owner has unused Colab units already paid for this month
   and Colab offers a GPU with 80 GB or more (often only on Pro+). It costs the owner's session time, and Colab's
   standard A100 is the 40 GB card, which the notebook refuses. A sheets, stills, edit or retouch notebook resumes after a cut-off session (an edit or retouch notebook built before 15 Dec 2026's per-item resume starts again at its first item).
3. **Modal (fallback only).** Use it only when RunPod has no 80 GB GPU free and the work cannot wait.

Hosted video (vidIQ, ElevenLabs) stays limited to the shots that need motion, as the reference-v1 design sets out.

## Where the money really goes

GPU hours are a small share of the spend. Most of it went on rework: re-rolled stills, failed Wan takes and repeated
fix rounds. The check-and-fix line and the reference-v1 pipeline are there to cut rework. Choosing the route only
trims the price of work that has to be done anyway.
