---
name: verify
description: Check that the French (UNFmontreal/fr) and English (UNFmontreal/en) UNF Montréal sites match, page by page and section by section, and that a change has its companion pull request in the other repo. Mandatory before opening a pull request that changes the site, after every revision to it, and before calling it ready.
---

# /verify — French and English sites must match

The UNF Montréal site exists in two repos that must stay in step:
`UNFmontreal/fr` (French, the reference for content) and `UNFmontreal/en`
(English). This file and `compare_sites.py` are identical in both repos.

Run every step. Any failure means the pull request is **not ready**.

## 1. Check out both sides

- Work out which repo you are in (`git remote get-url origin`) and find the
  other one as a sibling folder: `../fr` or `../en`. If it is missing, clone it
  there (`gh repo clone UNFmontreal/<fr|en> ../<fr|en>`).
- Both repos must be on the same branch name (the companion branch). If the
  other repo has no such branch yet, the companion change has not been made:
  make it (see `CLAUDE.md`) before continuing.
- `git fetch` in both, and make sure neither branch is behind its remote and
  neither has uncommitted site changes you are not aware of.

## 2. Structure check (mechanical)

From the root of the current repo (the script needs PyYAML: `pip install pyyaml`):

```bash
python .claude/skills/verify/compare_sites.py --fr <path to fr> --en <path to en>
```

It checks: the same pages exist; `myst.yml` TOC trees have the same files,
order and nesting (titles may differ) and the rest of `myst.yml` matches
except title, description, GitHub link and the language-switch action; per
page, the same frontmatter keys, heading levels, MyST directives, tables,
table rows, list items, local links/files, email addresses and the numbers
in the text (prices, phone and room numbers, times, dates; English 12-hour
times are read as 24-hour ones); every local link resolves; `images/`, `documents/` files and `custom.css` are
byte-identical; and this skill is identical in both repos.

- Any **error** is a failure. Fix it in whichever repo is wrong, then rerun.
- Each **warning** (an external link that differs) must be judged: fine if
  it points to the same resource in the page's own language, otherwise fix it.
- A number written in words on one side and in digits on the other ("deux"
  and "2") is a difference: write it the same way in both.

The `Verify fr/en match` GitHub Action runs this same script on every pull
request and push to `main`, against the other repo's branch of the same name
(or its `main`). It does not replace this skill: steps 3 to 5 still need
reading. When you push to one side, rerun the Action on the other side's pull
request so that its check reflects the latest pair.
When a pair is merged, the push-to-`main` check on whichever side is merged
first fails until the other side is merged too: merge both, then rerun it.

## 3. Content review (by reading)

List the pages changed on the branch in both repos:

```bash
git -C <fr> diff --name-only origin/main...HEAD
git -C <en> diff --name-only origin/main...HEAD
```

The two lists of site files (`*.md` pages, `myst.yml`, `images/`,
`documents/`, `custom.css`) must be the same. For every changed page, read
the French and English versions side by side, whole, and confirm the English
says what the French says: no missing, extra or outdated sentences,
paragraphs, list items or table rows; the same names, titles, numbers,
prices, dates, times, phone numbers, emails and room numbers. Also read the
diff in each repo to confirm the same change was made on both sides. Fix any
mismatch, then go back to step 2.

## 4. Companion pull requests

```bash
gh pr view --repo UNFmontreal/fr <branch> --json url,body,state
gh pr view --repo UNFmontreal/en <branch> --json url,body,state
```

Once the pull requests are open, both must exist, be open, and link to each
other in their descriptions. Before they are open, note that this step is
pending.

## 5. Report

Report a table with one row per step — structure, content, companion pull
requests — each PASS or FAIL with the reason, plus any warnings and how you
judged them. Put this report in both pull request descriptions (update it
after each revision). Do not call a pull request ready unless every row is
PASS.
