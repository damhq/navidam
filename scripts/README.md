# Maintenance scripts

These scripts support local maintenance of the Jekyll site and its assessment data.
Run them from the repository root with Python 3:

```bash
python3 scripts/add_categories.py
python3 scripts/clean_method_assessments.py
python3 scripts/generate_method_pages.py
python3 scripts/assessment_consensus.py
```

`assessment_consensus.py` rebuilds the gitignored `_data/assessment_status.json` (Consensus / Debated / single-assessment status and per-criterion agreement shown on method pages) from the votes stored in `_data/assessment_votes/`. Votes are written by `process_method_assessment_issue.py`; `ci.yml`, `pages.yml` and `build_local.sh` run the script before `jekyll build`. The method is documented in the Contributing page ("How assessments are combined").

Each named assessor contributes at most one vote per method. A later
assessment replaces their earlier one, and legacy duplicate votes are reduced
to the newest assessment before consensus is calculated.

Assessment issue PRs set the assessment status to `Complete`. After a method
documentation PR is merged, `documentation-status.yml` opens a follow-up PR
when a status change is needed: `Reviewed` requires an independent human
approval of the final PR head; otherwise the proposed status is `To review`.
The issue submitter is excluded as a reviewer for issue-generated PRs. Review
and merge the follow-up PR to publish the change. The workflow fails rather
than guessing if the page or its status changed again or its title was renamed.
Repository Actions settings must allow GitHub Actions to create pull requests;
the default branch remains protected by its ruleset. CI validates coverage
status values and flags changed method pages for the follow-up process.

`generate_method_pages.py` creates missing method pages from the TSV assessment data. Review its output before committing generated pages.

## Assessment TSV updates are automatic

Replacing `_data/DetectionAttribution methods - Method Assessment.tsv` (e.g. with a
fresh export) needs no manual step:

- **Local (`jekyll serve` / `jekyll build`):** the `_plugins/clean_method_assessments.rb`
  hook regenerates the gitignored `_data/method_assessments_clean.tsv` (skipping the
  3 metadata rows) on every build, including `--watch` rebuilds. Just rebuild/refresh.
- **Remote (PR or push to `main`):** `ci.yml` and `pages.yml` both run
  `scripts/clean_method_assessments.py` before `jekyll build`, so the deployed site
  always renders the committed TSV. A malformed upload (wrong header, missing
  `Method` column) fails the build instead of silently rendering empty tables.

`python3 scripts/clean_method_assessments.py` remains available for manual use
(e.g. to inspect the cleaned file), but it is no longer required before building.
