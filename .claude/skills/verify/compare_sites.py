#!/usr/bin/env python3
"""Check that the French and English UNF Montréal sites match structurally.

This file is identical in UNFmontreal/fr and UNFmontreal/en. Run it from
either repo:

    python .claude/skills/verify/compare_sites.py --fr ../fr --en ../en

Errors (exit code 1) are differences that must be fixed. Warnings are
differences a human (or Claude) must judge, such as an external link that
points to a language-specific page.

Text itself is not compared, except for the numbers in it (prices, phone
numbers, room numbers, times, dates...): every page must carry the same
numbers in both languages (each number at least once: how often it
appears is not checked, so "24h sur 24" matches "24 hours a day"). The rest of the text is the content review step of
/verify.

Needs PyYAML (`pip install pyyaml`).
"""

import argparse
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("compare_sites.py needs PyYAML: pip install pyyaml")

# Markdown files that are repo documentation, not site pages.
NON_PAGE_MD = {"CLAUDE.md", "README.md"}
# Directories never part of the site.
SKIP_DIRS = {".git", ".github", ".claude", "_build", "node_modules", ".jupyter_cache"}
# Asset locations that must be byte-identical in both repos.
ASSET_DIRS = ["images", "documents"]
ASSET_FILES = ["custom.css"]
# myst.yml keys allowed to differ (dotted paths). TOC titles are handled apart.
MYST_ALLOWED_DIFF = {"project.title", "project.description", "project.github", "site.actions"}
SELF = Path(".claude/skills/verify")

HEADING = re.compile(r"^(#{1,6})\s+\S")
FENCE = re.compile(r"^(`{3,}|:{3,})\s*(\{([A-Za-z0-9_-]+)\})?")
TABLE_ROW = re.compile(r"^\s*\|")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{3,}")
LIST_ITEM = re.compile(r"^\s*([-*+]|\d+[.)])\s+\S")
MD_LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
HTML_REF = re.compile(r"""\b(?:src|href)\s*=\s*["']([^"']+)["']""", re.I)
AUTOLINK = re.compile(r"<((?:https?|mailto):[^>\s]+)>")
EXTERNAL = re.compile(r"^(https?:|//)", re.I)
# Numbers in the text: "1 500", "1,500", "1.5" and "1,5" are each one number.
NUMBER = re.compile(r"\d+(?:[ \u00a0\u202f.,]\d{3}(?!\d))*(?:[.,]\d+)?")
# English 12-hour clock times ("5 p.m.", "1:00 PM"), turned into 24-hour times
# so that they match the French ones ("17h", "13h00").
AMPM = re.compile(r"\b(\d{1,2})(:\d{2})?\s*([ap])\.?m\b\.?", re.I)
# Zero minutes, dropped so that "17h00", "17:00" and "17h" all read 17.
ZERO_MINUTES = re.compile(r"(?<=\d)(?::|\s?h\s?)00\b")
# Parts of a page whose digits are not text: link targets, URLs, emails,
# HTML attributes, directive options and MyST roles.
NOT_TEXT = [re.compile(r, f) for r, f in (
    (r"\]\([^)]*\)", 0),
    (r"""\b[\w-]+\s*=\s*["'][^"']*["']""", 0),
    (r"(?:https?|mailto):[^\s)>\]]+", re.I),
    (r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", 0),
    (r"^\s*:[\w-]+:.*$", re.M),
    (r"\{[\w:-]+\}`[^`]*`", 0),
)]


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"{where}: {msg}")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def list_pages(root):
    pages = set()
    for p in root.rglob("*.md"):
        rel = p.relative_to(root)
        if rel.parts[0] in SKIP_DIRS or (len(rel.parts) == 1 and rel.name in NON_PAGE_MD):
            continue
        pages.add(rel.as_posix())
    return pages


def list_assets(root):
    assets = set()
    for d in ASSET_DIRS:
        base = root / d
        if base.is_dir():
            for p in base.rglob("*"):
                if p.is_file() and p.suffix != ".md":
                    assets.add(p.relative_to(root).as_posix())
    for f in ASSET_FILES:
        if (root / f).is_file():
            assets.add(f)
    return assets


# ---------------------------------------------------------------- myst.yml

def toc_shape(entries):
    """TOC tree with titles dropped: files, urls, patterns and nesting only."""
    shape = []
    for e in entries or []:
        node = {k: e[k] for k in ("file", "url", "pattern") if k in e}
        if "children" in e:
            node["children"] = toc_shape(e["children"])
        shape.append(node)
    return shape


def toc_files(entries):
    for e in entries or []:
        if "file" in e:
            yield e["file"]
        yield from toc_files(e.get("children"))


def flatten(d, prefix=""):
    out = {}
    for k, v in (d or {}).items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, key + "."))
        else:
            out[key] = v
    return out


def compare_myst(fr, en, rep):
    cfg = {}
    for lang, root in (("fr", fr), ("en", en)):
        try:
            cfg[lang] = yaml.safe_load((root / "myst.yml").read_text(encoding="utf-8"))
        except FileNotFoundError:
            rep.error("myst.yml", f"missing in {lang}")
            return None
    toc = {lang: cfg[lang].get("project", {}).pop("toc", []) for lang in cfg}
    if toc_shape(toc["fr"]) != toc_shape(toc["en"]):
        fr_files, en_files = list(toc_files(toc["fr"])), list(toc_files(toc["en"]))
        detail = ""
        if fr_files != en_files:
            only_fr = [f for f in fr_files if f not in en_files]
            only_en = [f for f in en_files if f not in fr_files]
            detail = f" (only in fr: {only_fr}; only in en: {only_en})" if only_fr or only_en \
                else " (same files, different order)"
        rep.error("myst.yml", "TOC trees differ in files, order or nesting" + detail)
    flat = {lang: flatten(cfg[lang]) for lang in cfg}
    for key in sorted(set(flat["fr"]) | set(flat["en"])):
        if any(key == a or key.startswith(a + ".") for a in MYST_ALLOWED_DIFF):
            continue
        if flat["fr"].get(key) != flat["en"].get(key):
            rep.error("myst.yml", f"{key}: fr={flat['fr'].get(key)!r} en={flat['en'].get(key)!r}")
    return set(toc_files(toc["fr"])), set(toc_files(toc["en"]))


# ------------------------------------------------------------------ pages

def parse_page(text):
    """Structural signature of a MyST page; prose is ignored."""
    sig = {"frontmatter": [], "headings": [], "directives": [], "tables": 0,
           "table_rows": 0, "list_items": 0, "refs": []}
    lines = text.splitlines()
    i = 0
    if lines and lines[0].strip() == "---":
        end = next((j for j in range(1, len(lines)) if lines[j].strip() == "---"), None)
        if end:
            fm = yaml.safe_load("\n".join(lines[1:end])) or {}
            sig["frontmatter"] = sorted(fm) if isinstance(fm, dict) else []
            i = end + 1
    in_code = None  # fence that closes the plain code block being skipped
    open_fences = []  # fences of directives still open
    in_table = False
    for line in lines[i:]:
        stripped = line.strip()
        if in_code:
            if stripped == in_code:
                in_code = None
            continue
        m = FENCE.match(stripped)
        if m:
            fence, name = m.group(1), m.group(3)
            if name:
                open_fences.append(fence)
                sig["directives"].append(name)
                arg = stripped[m.end():].strip()
                if name in ("image", "figure") and arg:
                    sig["refs"].append(arg)
            elif open_fences and stripped == open_fences[-1]:
                open_fences.pop()
            elif fence.startswith("`"):
                in_code = fence  # plain code block: its body is not structure
            in_table = False
            continue
        h = HEADING.match(line)
        if h:
            sig["headings"].append(len(h.group(1)))
        if TABLE_ROW.match(line):
            if not TABLE_SEP.match(stripped.lstrip("|")):
                sig["table_rows"] += 1
            if not in_table:
                sig["tables"] += 1
                in_table = True
        elif line.strip():
            in_table = False
        if LIST_ITEM.match(line) and not TABLE_SEP.match(line):
            sig["list_items"] += 1
        sig["refs"] += MD_LINK.findall(line) + HTML_REF.findall(line) + AUTOLINK.findall(line)
    return sig


def clock24(m):
    hour = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
    return f"{hour}{m.group(2) or ''}"


def numbers(text):
    """Set of the numbers in a page's text, written the same way in both languages."""
    for pattern in NOT_TEXT:
        text = pattern.sub(" ", text)
    text = ZERO_MINUTES.sub("", AMPM.sub(clock24, text))
    out = set()
    for n in NUMBER.findall(text):
        n = re.sub(r"[ \u00a0\u202f]", "", n)  # 1 500 -> 1500
        n = re.sub(r"[.,](?=\d{3}\b)", "", n)  # 1,500 -> 1500
        out.add(n.replace(",", "."))            # 1,5 -> 1.5
    return out


def is_local(ref):
    return not (EXTERNAL.match(ref) or ref.lower().startswith(("mailto:", "tel:")) or ref.startswith("#"))


def slug(page):
    """URL slug MyST gives a page: its file name, lowercased, non-alphanumerics as '-'."""
    return re.sub(r"[^a-z0-9]+", "-", Path(page).stem.lower()).strip("-")


def resolves(root, page, ref, slugs):
    target = ref.split("#")[0].split("?")[0]
    if not target:
        return True
    # MyST serves every page at /<slug>, whatever its folder, so a bare slug is a valid link.
    if "/" not in target.strip("/") and "." not in target and target.strip("/") in slugs:
        return True
    base = root if target.startswith("/") else (root / page).parent
    p = (base / target.lstrip("/")).resolve()
    return any(c.exists() for c in (p, p.with_suffix(".md"), Path(str(p) + ".md"), p / "index.md"))


def compare_page(page, fr, en, rep, slugs):
    sig = {}
    for lang, root in (("fr", fr), ("en", en)):
        text = (root / page).read_text(encoding="utf-8")
        sig[lang] = parse_page(text)
        sig[lang]["numbers"] = numbers(text)
        for ref in sig[lang]["refs"]:
            if is_local(ref) and not resolves(root, page, ref, slugs[lang]):
                rep.error(f"{lang}/{page}", f"broken local link or file: {ref}")
    a, b = sig["fr"], sig["en"]
    if a["frontmatter"] != b["frontmatter"]:
        rep.error(page, f"frontmatter keys differ: fr={a['frontmatter']} en={b['frontmatter']}")
    if a["headings"] != b["headings"]:
        rep.error(page, f"heading levels differ: fr={''.join(map(str, a['headings']))} "
                        f"en={''.join(map(str, b['headings']))} ({len(a['headings'])} vs {len(b['headings'])} headings)")
    if a["directives"] != b["directives"]:
        rep.error(page, f"MyST directives differ: fr={a['directives']} en={b['directives']}")
    for key, label in (("tables", "tables"), ("table_rows", "table rows"),
                       ("list_items", "list items")):
        if a[key] != b[key]:
            rep.error(page, f"number of {label} differs: fr={a[key]} en={b[key]}")
    if a["numbers"] != b["numbers"]:
        only_fr = sorted(a["numbers"] - b["numbers"])
        only_en = sorted(b["numbers"] - a["numbers"])
        rep.error(page, f"numbers differ (prices, phones, rooms, times...): "
                        f"only in fr {only_fr}; only in en {only_en}")
    for kind, pick, report in (
        ("local link/file", lambda r: is_local(r), rep.error),
        ("email", lambda r: r.lower().startswith("mailto:"), rep.error),
        ("external link", lambda r: bool(EXTERNAL.match(r)), rep.warn),
    ):
        ca = Counter(r for r in a["refs"] if pick(r))
        cb = Counter(r for r in b["refs"] if pick(r))
        if ca != cb:
            only_fr = sorted((ca - cb).elements())
            only_en = sorted((cb - ca).elements())
            report(page, f"{kind}s differ: only in fr {only_fr}; only in en {only_en}")


# ---------------------------------------------------------------- driver

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fr", required=True, type=Path, help="path to the UNFmontreal/fr checkout")
    ap.add_argument("--en", required=True, type=Path, help="path to the UNFmontreal/en checkout")
    args = ap.parse_args()
    fr, en = args.fr.resolve(), args.en.resolve()
    rep = Report()

    for f in ("compare_sites.py", "SKILL.md"):
        pa, pb = fr / SELF / f, en / SELF / f
        if not (pa.is_file() and pb.is_file()):
            rep.error(f"{SELF / f}", "missing in " + ("fr" if not pa.is_file() else "en"))
        elif sha(pa) != sha(pb):
            rep.error(f"{SELF / f}", "the /verify skill differs between fr and en; keep both copies identical")

    pages = {"fr": list_pages(fr), "en": list_pages(en)}
    for lang, other in (("fr", "en"), ("en", "fr")):
        for p in sorted(pages[lang] - pages[other]):
            rep.error(p, f"page exists only in {lang}")

    tocs = compare_myst(fr, en, rep)
    if tocs:
        for lang, toc in zip(("fr", "en"), tocs):
            for f in sorted(toc - pages[lang]):
                rep.error("myst.yml", f"{lang} TOC lists {f}, which does not exist")

    common = sorted(pages["fr"] & pages["en"])
    slugs = {lang: {slug(p) for p in pages[lang]} for lang in pages}
    for page in common:
        compare_page(page, fr, en, rep, slugs)

    assets = {"fr": list_assets(fr), "en": list_assets(en)}
    for lang, other in (("fr", "en"), ("en", "fr")):
        for a in sorted(assets[lang] - assets[other]):
            rep.error(a, f"asset exists only in {lang}")
    for a in sorted(assets["fr"] & assets["en"]):
        if sha(fr / a) != sha(en / a):
            rep.error(a, "asset differs between fr and en")

    print(f"Compared {len(common)} pages and {len(assets['fr'] | assets['en'])} assets "
          f"(fr: {fr}, en: {en})")
    for title, items in (("ERRORS", rep.errors), ("WARNINGS (judge each)", rep.warnings)):
        print(f"\n{title}: {len(items)}")
        for item in items:
            print(f"  - {item}")
    print("\nRESULT:", "FAIL" if rep.errors else "PASS")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
