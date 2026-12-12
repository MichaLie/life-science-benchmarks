# Working on Life Science Benchmarks

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [MAINTENANCE.md](MAINTENANCE.md) before updating the collection. They apply to agents and human editors alike.

- Inspect the actual primary sources. Never invent a review, author, locator, licence, access status, current score or review date. Keep research downloads and private notes outside the repository.
- Preserve the scope of each task, edition, metric and testing route. Leave unresolved claims out. Flag important corrections and reopen dependent interpretations.
- Edit the sources, never the generated site. Run `python3 audit.py --pending` to identify affected records. Complete a separate evidence check before recording an editorial decision. Identify AI work as such. Never mark it as independent human review.
- Keep the baseline and completed reviews intact. Never silence an audit by updating expected hashes, loosening tests or resetting the baseline. Add a fresh dated review for corrected content.
- Rebuild for the public branch with `python3 build.py --base https://michalie.github.io/life-science-benchmarks/`. Run `python3 tools/check.py --base HEAD` against the pre-change revision, or supply the original base commit. Check the actual reader journey and report remaining limits.
- A local update does not authorise publishing, submitting to a leaderboard, contacting third parties or granting reuse rights.
