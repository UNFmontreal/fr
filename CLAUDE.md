# UNF Montréal — French site (MyST/Jupyter Book v2)

## Project context

This is a rewrite of the UNF Montréal website using MyST markdown and Jupyter Book v2.

- **This repo (new):** https://github.com/UNFmontreal/fr
- **English mirror:** https://github.com/UNFmontreal/en (served at https://unfmontreal.github.io/en/); local clone expected at `../en`
- **Old Hugo codebase:** https://github.com/UNFmontreal/unf-montreal.ca
- **MyST formatting inspiration:** https://github.com/SIMEXP/simexp.github.io

## Stack

- [Jupyter Book v2](https://jupyterbook.org) (powered by [mystmd](https://mystmd.org))
- Site config and TOC: `myst.yml`
- Deployed via GitHub Actions to the `gh-pages` branch, served by GitHub Pages at `https://unf-montreal.ca`
- Pull requests from branches of this repo get a preview at `https://unf-montreal.ca/pr-preview/pr-<number>/`
- GitHub Pages source must be set to **Deploy from a branch**: `gh-pages`, `/ (root)`

## Content migration

French content was migrated from `content/fr/` in the old Hugo repo. The migration script is `migrate.py` — re-run it if pulling updated content from the old repo.

Hugo-specific frontmatter fields (`type`, `draft`, `bg_image`, `weight`, etc.) are stripped. Only `title`, `date`, and `description` are kept.

## Structure

```
myst.yml                  # site config + full TOC
intro.md                  # landing page
team.md                   # team gallery (grid layout)
contact.md
about.md                  # history of the UNF
links.md                  # useful links
facility/                 # access, MRI, simulation and testing rooms, hardware/software, neurothèque
your_study/               # before the visit, MRI setup, visit, emergencies, after the visit
your_data/                # data storage, download, preprocessing, analysis
documents/                # screening forms (+ PDFs), logos, rates
images/                   # logo, team photos and documentation images
custom.css
.claude/skills/verify/    # /verify skill: checks fr and en match (identical in both repos)
.github/workflows/        # GitHub Actions deploy workflow, and verify.yml (fr/en check, identical in both repos) (+ PR previews)
```

## Bilingual site — mandatory rules

The site exists in French (this repo, the reference for content) and English (`UNFmontreal/en`). The two must always say the same thing. There is no automatic sync: keeping them in step is part of every change.

### Companion pull request

Any pull request that changes the site — `*.md` pages, `myst.yml`, `images/`, `documents/`, `custom.css` — must have a matching pull request on `UNFmontreal/en` carrying the English version of the same change.

- Use the same branch name in both repos, and link each pull request from the other's description.
- When revising a pull request, **amend its companion pull request** (push to the same branch in the other repo) instead of opening a new one. Open a companion pull request only if none exists.
- Use the local clone at `../en`; if it is missing, `gh repo clone UNFmontreal/en ../en`. Start from an up-to-date `main`.
- Translate human-readable text only (headings, paragraphs, table cells, link text, card titles, alt text, frontmatter `title`/`description`). Keep MyST directives, frontmatter keys, links, URLs, emails, image and file paths, markdown formatting and inline HTML exactly as they are. Copy new or changed files in `images/` and `documents/` byte for byte.
- Copy phone numbers character for character, with the same spaces and dashes. The `/verify` number check reads a space as a thousands separator (as in `1 500 $`), so `514 340 3540` on one side and `514-340-3540` on the other is reported as a mismatch.
- Changes to repo plumbing (CI, `README.md`, `CLAUDE.md`, `.claude/`) need a companion pull request only when the same change applies to `en`. The `.claude/skills/verify/` files and `.github/workflows/verify.yml` must stay identical in both repos.

### Mandatory `/verify`

Run `/verify` (`.claude/skills/verify/SKILL.md`) with both branches checked out:

- before opening a pull request that changes the site,
- after every later revision to it (in either repo),
- and before saying it is ready.

The `Verify fr/en match` GitHub Action runs the structural check of `/verify` (`compare_sites.py`) on every pull request, against the companion branch, so it also catches changes made outside Claude Code (e.g. in GitHub's web editor). It must pass, but it does not replace `/verify`: the content review still has to be done by reading.

A pull request is not ready while `/verify` or the Action fails. Put the `/verify` report in both pull request descriptions and keep it current.

## Build locally

```bash
pip install jupyter-book
jupyter-book build --html
```

Output is in `_build/html/`.
