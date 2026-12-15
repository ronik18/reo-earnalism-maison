# Draft: GitHub Support request to finish shrinking the repository

Send this after the history rewrite is force-pushed and checked. The `[...]` items are filled in at that point.
Send it at https://support.github.com/contact (choose the repository, topic "Repository size / Git history").

---

**Subject:** Please run garbage collection on ronik18/reo-earnalism-maison after a history rewrite (large media removed)

Hello,

I own the repository **ronik18/reo-earnalism-maison**. It had grown to about 12.8 GB because audio, video and image production files were committed to Git. Those files now live in our own object storage. On [date of the force-push, UTC] I rewrote the repository's history with git-filter-repo, removing media files under `production/` from every commit, and force-pushed every affected branch.

Please could you:

1. Remove cached views and references to the old commits, including the `refs/pull/*` references of past and present pull requests that still point at pre-rewrite commits.
2. Run garbage collection on the repository so the unreferenced objects are deleted and the reported size goes down.

Details:

- Branches rewritten and force-pushed: [number] of them, including the default branch `main`. Full list: [attached or listed].
- Open pull requests at the time of the rewrite (#43, #60, #124, #132, #133) have been [closed and recreated as #... / rebased onto the rewritten branches]. Their old head commits no longer need to be kept.
- There are no forks I need preserved. [Confirm before sending, and list any that exist.]
- This is a size clean-up, not a leaked secret, so no credential needs revoking.
- Expected size after clean-up: about [size of a fresh `git clone --mirror` after the rewrite] GB.

I understand old commit SHAs will stop resolving and that collaborators must re-clone. That is intended.

Thank you,
[your name]
