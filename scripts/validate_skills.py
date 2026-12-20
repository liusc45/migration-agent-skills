#!/usr/bin/env python3
"""Validate the skills repository.

Checks:
  1. Every skills/<name>/SKILL.md has YAML frontmatter with 'name' and 'description',
     and 'name' matches the folder name.
  2. scripts/build_suite.py --check passes (0 drift between skills/ and skills/migration-suite/).
  3. skills/migration-suite/SKILL.md <= 200 lines and zero nested SKILL.md under references/.
  4. No broken or escaping relative links inside own skills and skills/migration-suite/.
  5. Basic scan for secrets/tokens and personal emails across tracked files and migration-suite.
  6. Hard-gate markers, Etapa 0 — Cartografía markers, Spanish prompt starting with Etapa 0,
     and the pruned-skill guard (removed skills must not return to the manifest or router).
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
        except Exception as e:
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


def check_suite_build_and_structure():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_suite.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        errors.append("build_suite.py --check failed (drift detected): " + (proc.stdout + proc.stderr).strip())
    else:
        print(proc.stdout.strip())

    suite_dir = ROOT / "skills" / "migration-suite"
    skill_md = suite_dir / "SKILL.md"
    if skill_md.is_file():
        n_lines = len(skill_md.read_text(encoding="utf-8").splitlines())
        if n_lines > 200:
            errors.append(f"skills/migration-suite/SKILL.md has {n_lines} lines (limit <= 200)")
        else:
            print(f"migration-suite SKILL.md: {n_lines} lines (<= 200 OK)")

    refs_dir = suite_dir / "references"
    if refs_dir.is_dir():
        nested = sorted(refs_dir.rglob("SKILL.md"))
        for n in nested:
            errors.append(f"{n.relative_to(ROOT)}: nested SKILL.md must be renamed to PLAYBOOK.md")
        print(f"migration-suite nested SKILL.md: {len(nested)} found")


LINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
FENCE = re.compile("```.*?```", re.S)
INLINE_CODE = re.compile("`[^`\n]+`")


def check_links():
    total = 0
    own = [
        "migration-suite",
        "modernize-backend",
        "codeigniter-to-rust",
        "spring-boot-to-rust",
        "paradigm-migration-planner",
        "rust-go-design-patterns",
        "system-icd-and-rfc",
        "parity-and-shadow-testing",
        "migration-security-review",
        "rust-framework-playbooks",
    ]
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
        text = INLINE_CODE.sub("", text)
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
PERSONAL_HOME = re.compile(r"/Users/(?!you\b|x/|<)[A-Za-z0-9._-]+")


def scan_target_files():
    seen = set()
    files = []
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
        for p in out.decode().split("\0"):
            if p:
                fp = ROOT / p
                if fp not in seen:
                    seen.add(fp)
                    files.append(fp)
    except Exception:
        pass
    # Also scan skills/migration-suite, suite.manifest.yaml, and scripts/ even before git add
    for extra_root in (ROOT / "skills" / "migration-suite", ROOT / "scripts"):
        if extra_root.exists():
            for fp in sorted(extra_root.rglob("*")):
                if fp.is_file() and fp not in seen:
                    seen.add(fp)
                    files.append(fp)
    manifest = ROOT / "suite.manifest.yaml"
    if manifest.is_file() and manifest not in seen:
        seen.add(manifest)
        files.append(manifest)
    return files


def check_secrets():
    n = 0
    for f in scan_target_files():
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


SAFEGUARD_FILES = [
    "skills/migration-suite/SKILL.md",
    "skills/modernize-backend/SKILL.md",
    "skills/paradigm-migration-planner/SKILL.md",
    "skills/codeigniter-to-rust/SKILL.md",
    "skills/spring-boot-to-rust/SKILL.md",
    "skills/parity-and-shadow-testing/SKILL.md",
    "README.md",
]
SAFEGUARD_MARKERS = ["dependency graph", "leaf", "jsonl", "uncovered edge cases"] + [
    f"`{f}`" for f in ("stage", "file", "line", "error_type", "status", "detail")
]

CARTOGRAFIA_REF = "skills/modernize-backend/references/cartografia.md"
CARTOGRAFIA_MARKERS = ["cartograf", "00-cartografia", "cut map", "data contract", "framework detection"]
CARTOGRAFIA_REF_MARKERS = CARTOGRAFIA_MARKERS + [
    "afferent", "efferent", "shared tables", "circular", "shared transactions",
    "modular monolith", "single owner", "mermaid", "unknown — measure", "[file:line]",
]
README_ES_MARKERS = ["etapa 0", "cartografía", "detección de framework", "mapa de cortes",
                     "contratos de datos", "monolito modular", "00-cartografia"]
PRUNED_FROM_SUITE = [
    "how", "why", "architect", "hexagonal-architecture", "c4-architecture",
    "documentation-and-adrs", "api-and-interface-design", "blast-radius", "interrogate",
    "principle-prove-it-works", "tdd", "principle-attack-the-premise",
    "principle-fix-root-causes", "principle-sequence-verifiable-units",
    "principle-make-operations-idempotent",
]
ROUTER = "skills/migration-suite/SKILL.md"
ROUTER_CARTOGRAFIA_LINK = "references/01-planning/modernize-backend/references/cartografia.md"


def check_safeguards():
    for rel in SAFEGUARD_FILES:
        text = (ROOT / rel).read_text(encoding="utf-8").lower()
        for marker in SAFEGUARD_MARKERS:
            if marker not in text:
                errors.append(f"{rel}: hard-gate marker missing ({marker})")
        for marker in CARTOGRAFIA_MARKERS:
            if marker not in text:
                errors.append(f"{rel}: Etapa 0 marker missing ({marker})")
        if rel == "README.md" and "casos límite" not in text:
            errors.append(f"{rel}: Spanish prompt missing 'Casos límite'")

    ref = ROOT / CARTOGRAFIA_REF
    if not ref.is_file():
        errors.append(f"{CARTOGRAFIA_REF}: missing")
    else:
        ref_text = ref.read_text(encoding="utf-8").lower()
        for marker in CARTOGRAFIA_REF_MARKERS:
            if marker not in ref_text:
                errors.append(f"{CARTOGRAFIA_REF}: Etapa 0 reference marker missing ({marker})")

    router = (ROOT / ROUTER).read_text(encoding="utf-8")
    if ROUTER_CARTOGRAFIA_LINK not in router:
        errors.append(f"{ROUTER}: must link {ROUTER_CARTOGRAFIA_LINK}")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    m = re.search(r"```text\n(.*?)```", readme, flags=re.S)
    if not m:
        errors.append("README.md: Spanish prompt block (```text) not found")
    else:
        block = m.group(1).lower()
        for marker in README_ES_MARKERS:
            if marker not in block:
                errors.append(f"README.md: Spanish prompt missing Etapa 0 marker ({marker})")
        first_item = block.find("\n0. etapa 0")
        item_one = block.find("\n1. ")
        if first_item == -1 or (item_one != -1 and first_item > item_one):
            errors.append("README.md: Spanish prompt must start with item '0. Etapa 0'")

    manifest = (ROOT / "suite.manifest.yaml").read_text(encoding="utf-8")
    names = set(re.findall(r"^\s*- name:\s*(\S+)", manifest, flags=re.M))
    for name in PRUNED_FROM_SUITE:
        if name in names:
            errors.append(f"suite.manifest.yaml: pruned skill re-added ({name})")
        if f"/{name}/PLAYBOOK.md" in router:
            errors.append(f"{ROUTER}: routes to pruned skill ({name})")
    print("safeguards: hard-gate and Etapa 0 markers checked")


def main():
    check_frontmatter()
    check_suite_build_and_structure()
    check_links()
    check_safeguards()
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
