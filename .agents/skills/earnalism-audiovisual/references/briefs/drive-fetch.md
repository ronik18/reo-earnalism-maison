# Brief: fetch one Drive folder of a finished Colab job (a haiku sub-agent, one per chunk, run in parallel)

Used by root after the owner reports a finished run with its Drive folder link. The Drive connector returns every downloaded
file into the caller's context (a PNG is an image), so the fetch is always delegated, never done by root.

Give the agent: the folder id, the job id, the expected counts (stills = candidates x items; one `.gate.json` each; `manifest.json`),
the target `<scratchpad>/import/<job id>/` and the `_notebooks/<job id>/` sibling for `*.ipynb`. Tell it:

1. Load the schemas of `search_files`, `download_file_content`, `get_file_metadata` with ToolSearch first.
2. List with `'<folder id>' in parents` and page every `nextPageToken`. **Paging is unreliable** (a page-2 call once returned 174
   rows and missed 5 PNGs; another listing returned 179): compare the found `.png` and `.gate.json` counts with the expected
   ones and re-query with a title filter (`title contains 'f01s02'`) until every pair is found.
3. `download_file_content` each file (10-20 per turn), `cp` the saved copy to the target under its exact Drive title.
4. `*.ipynb` never goes in the target (the importer refuses a folder with files outside the manifest). `inputs.zip`,
   `progress.jsonl`, `sessions.jsonl` are fine.
5. Do not describe images, edit contents, run git or `eav`. Verify with bash: counts, manifest present, every png has its gate.json.
6. Reply in 3 lines: counts, anything missing, anything odd.

Root then imports the chunks **one at a time** (never two `import` commands at once: the record is one file), each with
`--units <CU>` from the owner's balance drop; when only the balance after the whole batch is known, settle pro rata and say so.
