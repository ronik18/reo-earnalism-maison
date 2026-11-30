# Codex prompt: read the Colab CPU-only compute-unit rate

You are operating Google Colab in the owner's signed-in browser. The goal is to read one number: how many compute units per hour Colab charges for a **CPU-only** runtime. Run no code, upload nothing and open no existing notebooks.

1. Go to https://colab.research.google.com and create a new, empty notebook (File → New notebook in Drive).
2. Open Runtime → Change runtime type. Set Hardware accelerator to **CPU**, leave any high-RAM option off, and save.
3. Before connecting, open the resources panel: click the RAM/Disk indicator at the top right, or go to Runtime → View resources. Write down the **compute units balance** shown.
4. Click Connect and wait until the runtime is connected.
5. In the resources panel, read the **usage rate**. Colab shows it as "approximately X compute units per hour" or similar. Copy the exact wording and number.
6. Immediately go to Runtime → Disconnect and delete runtime.
7. Refresh the resources panel and write down the compute units balance again.
8. Leave the empty notebook in Drive; do not delete it.

Report back in exactly this form:

```
CPU runtime rate: <exact wording and number Colab shows, e.g. "about 0.07 compute units per hour">
Balance before: <number>
Balance after: <number>
Runtime type confirmed: CPU (no GPU/TPU)
Screenshot of the rate line: <attached or "not possible">
```

If Colab shows no rate for a CPU runtime, or the wording differs, report exactly what it shows instead. Do not guess a number.
