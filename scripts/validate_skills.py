#!/usr/bin/env python3
"""Validate the skills repository.

Checks:
  1. Every skills/<name>/SKILL.md has YAML frontmatter with 'name' and 'description',
     and 'name' matches the folder name.
  2. No broken relative links inside the skills written for this repository (so installing one alone
     with 'npx skills add --skill modernize-backend' leaves no broken links).
  3. Basic scan for secrets/tokens and personal emails across tracked files.
Exit code 0 = all checks pass.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors = []


def frontmatter(text):
    if not text.startswith("---"):
        return None
    parts = re.split(r"^---\s*$", text, maxsplit=2, flags=re.M)
    if len(parts) < 3:
        return None
    return parts[1]


def parse_yaml(fm):
    try:
        import yaml  # type: ignore
        return yaml.safe_load(fm)
    except ImportError:
        data = {}
        for line in fm.splitlines():
            m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
            if m:
                data[m.group(1)] = m.group(2) or True
        return data


def check_frontmatter():
    dirs = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    for d in dirs:
        f = d / "SKILL.md"
        if not f.is_file():
            errors.append(f"{d.name}: missing SKILL.md")
            continue
        fm = frontmatter(f.read_text(encoding="utf-8"))
        if fm is None:
            errors.append(f"{f.relative_to(ROOT)}: missing YAML frontmatter")
            continue
        try:
            data = parse_yaml(fm) or {}
        except Exception as e:  # invalid YAML
            errors.append(f"{f.relative_to(ROOT)}: invalid YAML frontmatter: {e}")
            continue
        if not isinstance(data, dict):
            errors.append(f"{f.relative_to(ROOT)}: frontmatter is not a mapping")
            continue
        for key in ("name", "description"):
            if not data.get(key):
                errors.append(f"{f.relative_to(ROOT)}: frontmatter missing '{key}'")
        name = str(data.get("name", "")).strip().strip('"\'')
        if name and name != d.name:
            errors.append(f"{f.relative_to(ROOT)}: name '{name}' != folder '{d.name}'")
    print(f"frontmatter: checked {len(dirs)} skills")
    return len(dirs)


LINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
FENCE = re.compile("\x60\x60\x60.*?\x60\x60\x60", re.S)


def check_links():
    total = 0
    own = ["modernize-backend", "paradigm-migration-planner", "rust-go-design-patterns",
           "system-icd-and-rfc", "parity-and-shadow-testing", "migration-security-review"]
    for name in own:
        total += check_links_in(ROOT / "skills" / name)
    print(f"links: checked {total} relative links in {', '.join(own)}")


def check_links_in(base):
    checked = 0
    for f in sorted(base.rglob("*")):
        if not f.is_file() or f.suffix not in (".md", ".html"):
            continue
        text = f.read_text(encoding="utf-8", errors="ignore")
        text = FENCE.sub("", text)
        for m in LINK.finditer(text):
            link = m.group(1)
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", link) or link.startswith("/"):
                continue
            checked += 1
            target = (f.parent / link).resolve()
            if not target.exists():
                errors.append(f"{f.relative_to(ROOT)}: broken relative link -> {link}")
            elif base.resolve() not in target.parents and target != base.resolve():
                errors.append(f"{f.relative_to(ROOT)}: link leaves the skill folder -> {link}")
    return checked


SECRET_PATTERNS = [
    ("github token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}")),
    ("github fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("openai/anthropic key", re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}")),
    ("aws access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("google api key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}")),
    ("gitlab token", re.compile(r"\bglpat-[A-Za-z0-9_-]{16,}")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]
PERSONAL_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@(?:gmail|hotmail|outlook|yahoo|tuta|tutamail|icloud|live)\.[a-z.]+", re.I)
PERSONAL_MARKERS = ["yamoshi" + "454", "/home/" + "box"]
# Real macOS home paths, ignoring the documented placeholder /Users/you
PERSONAL_HOME = re.compile(r"/Users/(?!you\b|x/|<)[A-Za-z0-9._-]+")


def tracked_files():
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
        return [ROOT / p for p in out.decode().split("\0") if p]
    except Exception:
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]


def check_secrets():
    n = 0
    for f in tracked_files():
        if not f.is_file():
            continue
        if f.name == ".env" or f.name.startswith(".env."):
            errors.append(f"{f.relative_to(ROOT)}: .env file must not be committed")
        if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except Exception:
            continue
        n += 1
        for label, pat in SECRET_PATTERNS:
            if pat.search(text):
                errors.append(f"{f.relative_to(ROOT)}: possible {label}")
        for m in PERSONAL_EMAIL.finditer(text):
            errors.append(f"{f.relative_to(ROOT)}: personal email address found ({m.group(0).split('@')[1]})")
        for marker in PERSONAL_MARKERS:
            if marker in text:
                errors.append(f"{f.relative_to(ROOT)}: personal path or identifier found ({marker})")
        if PERSONAL_HOME.search(text):
            errors.append(f"{f.relative_to(ROOT)}: personal macOS home path found")
    print(f"secrets: scanned {n} text files")


def main():
    check_frontmatter()
    check_links()
    check_secrets()
    if errors:
        print(f"\nFAILED: {len(errors)} problem(s)")
        for e in errors:
            print("  -", e)
        return 1
    print("\nOK: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
