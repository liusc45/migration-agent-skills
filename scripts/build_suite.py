#!/usr/bin/env python3
"""Deterministic builder for skills/migration-suite/ from suite.manifest.yaml.

Uses Python 3 standard library only (no PyYAML required).

Usage:
  python3 scripts/build_suite.py          # Build/refresh skills/migration-suite/
  python3 scripts/build_suite.py --check  # Exit 0 if in sync, 1 if drifted
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "suite.manifest.yaml"

# Match markdown links to SKILL.md (with optional ./ or ../ prefixes and optional #anchor)
SKILL_MD_LINK_RE = re.compile(r"(\]\((?:\.\.?/)*)SKILL\.md((?:#[^)]*)?\))")


def _unquote(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        return val[1:-1]
    return val


def parse_manifest(path: Path) -> dict:
    """Minimal stdlib YAML parser tailored to suite.manifest.yaml."""
    lines = path.read_text(encoding="utf-8").splitlines()
    data: dict = {
        "suite": {},
        "exclude_dirs": [],
        "exclude_globs": [],
        "layers": [],
    }
    section: str | None = None
    current_layer: dict | None = None
    current_skill: dict | None = None

    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))

        if indent == 0:
            current_layer = None
            current_skill = None
            section = stripped.rstrip(":")
            continue

        if section == "suite" and indent == 2:
            k, _, v = stripped.partition(":")
            data["suite"][k.strip()] = _unquote(v)
        elif section in ("exclude_dirs", "exclude_globs") and indent == 2 and stripped.startswith("- "):
            data[section].append(_unquote(stripped[2:]))
        elif section == "layers":
            if indent == 2 and stripped.startswith("- "):
                current_layer = {"skills": []}
                data["layers"].append(current_layer)
                current_skill = None
                k, _, v = stripped[2:].partition(":")
                current_layer[k.strip()] = _unquote(v)
            elif indent == 4 and current_layer is not None:
                if stripped == "skills:":
                    continue
                k, _, v = stripped.partition(":")
                current_layer[k.strip()] = _unquote(v)
            elif indent == 6 and stripped.startswith("- ") and current_layer is not None:
                current_skill = {}
                current_layer["skills"].append(current_skill)
                k, _, v = stripped[2:].partition(":")
                current_skill[k.strip()] = _unquote(v)
            elif indent == 8 and current_skill is not None:
                k, _, v = stripped.partition(":")
                current_skill[k.strip()] = _unquote(v)
            else:
                raise ValueError(f"Unsupported manifest line (indent={indent}): {raw}")
        else:
            raise ValueError(f"Unsupported manifest line in section {section}: {raw}")

    return data


def should_exclude(rel: Path, exclude_dirs: set[str], exclude_globs: list[str]) -> bool:
    for part in rel.parts[:-1]:
        if part in exclude_dirs:
            return True
    name = rel.name
    if name in exclude_dirs:
        return True
    for pattern in exclude_globs:
        if fnmatch.fnmatch(name, pattern):
            return True
    return False


def copy_skill_tree(
    src_dir: Path,
    dst_dir: Path,
    rename_to: str,
    exclude_dirs: set[str],
    exclude_globs: list[str],
) -> tuple[int, int]:
    """Copy a skill tree intact, renaming SKILL.md -> PLAYBOOK.md and fixing internal links."""
    copied = 0
    excluded = 0
    for item in sorted(src_dir.rglob("*")):
        rel = item.relative_to(src_dir)
        if should_exclude(rel, exclude_dirs, exclude_globs):
            if item.is_file():
                excluded += 1
            continue
        if item.is_dir():
            continue

        out_rel = rel.with_name(rename_to) if rel.name == "SKILL.md" else rel
        target = dst_dir / out_rel
        target.parent.mkdir(parents=True, exist_ok=True)

        if item.suffix.lower() == ".md":
            text = item.read_text(encoding="utf-8")
            updated = SKILL_MD_LINK_RE.sub(rf"\1{rename_to}\2", text)
            target.write_text(updated, encoding="utf-8", newline="\n")
        else:
            shutil.copy2(item, target)
        copied += 1
    return copied, excluded


def render_layer_index(layer: dict, rename_to: str) -> str:
    lines = [
        f"# {layer['title']}",
        "",
        layer["purpose"],
        "",
        "| Playbook | When to open |",
        "| --- | --- |",
    ]
    for sk in layer["skills"]:
        name = sk["name"]
        when = sk["when"]
        lines.append(f"| [{name}]({name}/{rename_to}) | {when} |")
    lines.append("")
    return "\n".join(lines)


def render_notice(manifest: dict, copied_licenses: list[str]) -> str:
    rename_to = manifest["suite"]["rename_skill_md_to"]
    excl_dirs = ", ".join(f"`{d}/`" for d in manifest["exclude_dirs"])
    excl_globs = ", ".join(f"`{g}`" for g in manifest["exclude_globs"])

    first_layer = manifest["layers"][0]["id"]
    last_layer = manifest["layers"][-1]["id"]

    lines = [
        "# NOTICE — migration-suite",
        "",
        "This self-contained skill is deterministically generated from `skills/` via `scripts/build_suite.py` and `suite.manifest.yaml`.",
        "Each bundled third-party skill retains its upstream license; full license texts are included in [`licenses/`](licenses/) and [`LICENSE`](LICENSE).",
        "",
        "## Packaging changes applied during build",
        "",
        "To allow `npx skills add --skill migration-suite` to install a single skill without nested skill collisions or broken relative links:",
        "",
        f"1. Every nested `SKILL.md` under `references/` was renamed to `{rename_to}`, and internal relative Markdown links pointing to `SKILL.md` were updated to `{rename_to}`.",
        f"2. Test and evaluation directories ({excl_dirs}) and files matching ({excl_globs}) were excluded from the bundle.",
        f"3. A layer `INDEX.md` was generated for each layer (`{first_layer}` through `{last_layer}`).",
        "",
        "## Bundled skills and upstream attribution",
        "",
        "| Layer | Skill | License | Upstream / Copyright |",
        "| --- | --- | --- | --- |",
    ]
    for layer in manifest["layers"]:
        lid = layer["id"]
        for sk in layer["skills"]:
            lic_file = sk["license_file"]
            lic_link = "LICENSE" if lic_file == "LICENSE" else f"licenses/{Path(lic_file).name}"
            lines.append(
                f"| `{lid}` | `{sk['name']}` | [{sk['license']}]({lic_link}) | {sk['upstream']} |"
            )

    lines.extend([
        "",
        "## Included license files",
        "",
        "- [`LICENSE`](LICENSE) (Apache License 2.0 — repository root license)",
    ])
    for lf in sorted(copied_licenses):
        lines.append(f"- [`licenses/{lf}`](licenses/{lf})")
    lines.append("")
    return "\n".join(lines)


def build_to_staging(manifest: dict, stage_dir: Path) -> dict:
    rename_to = manifest["suite"]["rename_skill_md_to"]
    exclude_dirs = set(manifest["exclude_dirs"])
    exclude_globs = list(manifest["exclude_globs"])

    refs_dir = stage_dir / "references"
    lics_dir = stage_dir / "licenses"
    refs_dir.mkdir(parents=True, exist_ok=True)
    lics_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(ROOT / "LICENSE", stage_dir / "LICENSE")

    copied_licenses: set[str] = set()
    total_files = 0
    total_excluded = 0
    total_skills = 0

    for layer in manifest["layers"]:
        layer_dir = refs_dir / layer["id"]
        layer_dir.mkdir(parents=True, exist_ok=True)

        for sk in layer["skills"]:
            name = sk["name"]
            src_skill = ROOT / "skills" / name
            if not (src_skill / "SKILL.md").is_file():
                raise FileNotFoundError(f"Manifest references missing skill: {src_skill}")

            c, e = copy_skill_tree(
                src_skill,
                layer_dir / name,
                rename_to=rename_to,
                exclude_dirs=exclude_dirs,
                exclude_globs=exclude_globs,
            )
            total_files += c
            total_excluded += e
            total_skills += 1

            lic_rel = sk["license_file"]
            if lic_rel != "LICENSE":
                lic_src = ROOT / lic_rel
                if not lic_src.is_file():
                    raise FileNotFoundError(f"Missing license file: {lic_src}")
                shutil.copy2(lic_src, lics_dir / lic_src.name)
                copied_licenses.add(lic_src.name)

        index_md = render_layer_index(layer, rename_to)
        (layer_dir / "INDEX.md").write_text(index_md, encoding="utf-8", newline="\n")

    notice_md = render_notice(manifest, sorted(copied_licenses))
    (stage_dir / "NOTICE.md").write_text(notice_md, encoding="utf-8", newline="\n")

    return {
        "skills": total_skills,
        "files_copied": total_files,
        "files_excluded": total_excluded,
        "licenses": len(copied_licenses),
    }


def snapshot_tree(base: Path) -> dict[str, str]:
    """Return {relative_posix_path: sha256} for all generated paths inside base."""
    snap: dict[str, str] = {}
    if not base.exists():
        return snap
    for p in sorted(base.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(base).as_posix()
        if rel == "SKILL.md":
            continue
        snap[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return snap


def sync_generated(stage_dir: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("references", "licenses"):
        dst = out_dir / sub
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(stage_dir / sub, dst)
    for fname in ("NOTICE.md", "LICENSE"):
        shutil.copy2(stage_dir / fname, out_dir / fname)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build or check skills/migration-suite/")
    parser.add_argument("--check", action="store_true", help="Fail if skills/migration-suite/ diverges from manifest build")
    args = parser.parse_args()

    manifest = parse_manifest(MANIFEST_PATH)
    out_dir = ROOT / manifest["suite"]["output_dir"]

    with tempfile.TemporaryDirectory(prefix="migration-suite-build-") as tmp:
        stage_dir = Path(tmp)
        stats = build_to_staging(manifest, stage_dir)

        if args.check:
            expected = snapshot_tree(stage_dir)
            actual = snapshot_tree(out_dir)
            if expected != actual:
                exp_keys, act_keys = set(expected), set(actual)
                missing = sorted(exp_keys - act_keys)
                extra = sorted(act_keys - exp_keys)
                changed = sorted(k for k in (exp_keys & act_keys) if expected[k] != actual[k])
                print("DRIFT DETECTED in skills/migration-suite/:")
                if missing:
                    print(f"  Missing ({len(missing)}): {missing[:10]}")
                if extra:
                    print(f"  Extra ({len(extra)}): {extra[:10]}")
                if changed:
                    print(f"  Modified ({len(changed)}): {changed[:10]}")
                print("Run: python3 scripts/build_suite.py")
                return 1
            print(
                f"build_suite --check OK: {stats['skills']} skills, "
                f"{len(expected)} generated files in sync (excluded {stats['files_excluded']} test/eval files)"
            )
            return 0

        sync_generated(stage_dir, out_dir)
        print(
            f"Built {out_dir.relative_to(ROOT)}: {stats['skills']} skills across "
            f"{len(manifest['layers'])} layers ({stats['files_copied']} skill files copied, "
            f"{stats['files_excluded']} excluded, {stats['licenses']} upstream licenses)"
        )
        return 0


if __name__ == "__main__":
    sys.exit(main())
