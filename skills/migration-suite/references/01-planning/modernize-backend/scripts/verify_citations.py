#!/usr/bin/env python3
"""Verify [path:line] / [path:start-end] citations in a migration plan against the repo on disk.

Checks, for every citation:
  1. the file exists (repository-relative path),
  2. the line range is within the file and the cited line is not blank,
  3. CONTENT: the cited line range actually contains the symbol/keyword the claim binds
     to the citation (the code span right before it, e.g. `verify_admin_password` [a/b.py:12]),
     plus a "commented default" claim check. A citation whose bound anchor is absent
     from the cited lines but present elsewhere in the same file is reported as
     CONTENT_MISMATCH with the line(s) where the anchor really is.

Zero dependencies (Python 3.8+ stdlib only). Read-only.

Usage:
  python3 verify_citations.py PLAN.md --root REPO [--strict] [--critical-only] [--json OUT.json]

Exit codes: 0 = no blocking findings; 1 = blocking findings (missing file, out of range,
blank, content mismatch; with --strict also REVIEW items); 2 = usage error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

BT = chr(96)
CITE_RE = re.compile(r"\[([^\[\]\s" + BT + r"|]+?):(\d+)(?:\s*[-\u2013]\s*(\d+))?\]")
SPAN_RE = re.compile(BT + r"([^" + BT + r"\n]+)" + BT)
BARE_FILE_RE = re.compile(r"^\[[^\]\s/:.]+\.[A-Za-z0-9_]+:\d+")

CONFIG_EXT = {".conf", ".ini", ".cfg", ".cnf", ".toml", ".yaml", ".yml", ".env", ".properties",
              ".service", ".json", ".xml", ".spec", ".tf", ".tfvars", ".lock"}
CONFIG_NAMES = {"dockerfile", "containerfile", "makefile", "procfile", "nginx.conf", "caddyfile",
                "docker-compose.yml", "compose.yaml", "gemfile", "requirements.txt", "setup.py",
                "pyproject.toml", "package.json", "cargo.toml", "go.mod", "pom.xml"}
CONFIG_DIRS = ("debian/", "setup/", "config/", "conf/", "etc/", "deploy/", "helm/", "charts/",
               "k8s/", ".github/", ".gitlab-ci")
CRITICAL_WORDS = re.compile(
    r"passw|passwd|secret|token|credential|api[_ -]?key|auth|csrf|session|cookie|admin|root|"
    r"permission|acl|rbac|security|seguridad|tls|ssl|cors|entrypoint|entry point|main\(|"
    r"config|default|contrase|credencial|permiso", re.I)
COMMENTED_CLAIM = re.compile(r"comentad|commented|comment[- ]out|auskommentiert", re.I)
COMMENT_PREFIX = ("#", "//", ";", "/*", "*", "--", "%", "<!--", '"""', "'''")

STOP = set("""the and for with from this that con los las del que por para sin una uno como sus
son ser mas más pero entre sobre cada solo sólo where when then else not""".split())

IDENT_LIKE = re.compile(r"[_./\-]|[a-z0-9][A-Z]|\d|\(")


CONNECTOR_STOP = {"y", "and", "o", "or", "e", "see", "ver", "cf"}


def is_anchor_text(t: str) -> bool:
    t = t.strip()
    if not t or not re.search(r"[A-Za-z0-9]", t):
        return False
    if CITE_RE.fullmatch(t):
        return False
    if IDENT_LIKE.search(t):
        return True
    # single CamelCase / PascalCase / ALLCAPS word, or a single identifier
    if " " not in t and (re.search(r"[a-z][A-Z]", t) or t.isupper() or re.fullmatch(r"[A-Za-z_]\w*", t) and len(t) >= 4):
        return True
    return False


def split_words(s: str) -> set[str]:
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    out = set()
    for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)*", s):
        tl = t.lower().strip("_")
        if len(tl) >= 3 and tl not in STOP:
            out.add(tl)
    return out


def anchor_tokens(anchor: str) -> set[str]:
    toks = split_words(anchor)
    # drop file extensions inside path-like anchors (server.py -> server)
    return {t for t in toks if t not in {"py", "php", "json", "yaml", "yml", "toml", "conf"}}


def present(tokens: set[str], text: str) -> set[str]:
    low = text.lower()
    words = split_words(text)
    hits = set()
    for t in tokens:
        if t in words or t in low:
            hits.add(t)
            continue
        # loose stem match for passwd/password, auth/authenticate, config/configuration
        if len(t) >= 5:
            stem = t[:5]
            if stem in low:
                hits.add(t)
    return hits


def is_comment(line: str) -> bool:
    s = line.strip()
    return bool(s) and s.startswith(COMMENT_PREFIX)


DEF_RE = re.compile(r"^\s*(?:async\s+)?(?:def|class|func|fn|function|sub|impl|pub\s+fn)\b|^\s*(?:export\s+)?(?:public|private|protected|static)\b.*\(")


def enclosing_region(lines: list[str], a: int, b: int) -> tuple[int, int]:
    """1-indexed [start, end] of the definition block (decorators + def/class body) that
    contains the cited range; falls back to the cited range +/- a few lines."""
    n = len(lines)
    start = a
    while start > 1:
        cur = lines[start - 1]
        if DEF_RE.match(cur):
            break
        start -= 1
        if a - start > 400:
            return max(1, a - 3), min(n, b + 3)
    if not DEF_RE.match(lines[start - 1]):
        return max(1, a - 3), min(n, b + 3)
    # include decorators / attributes directly above the definition
    while start > 1 and lines[start - 2].strip().startswith(("@", "#[")):
        start -= 1
    indent = len(lines[start - 1]) - len(lines[start - 1].lstrip())
    # if start is a decorator, definition indent is that of the def below
    k = start
    while k <= n and lines[k - 1].strip().startswith(("@", "#[")):
        k += 1
    if k <= n:
        indent = len(lines[k - 1]) - len(lines[k - 1].lstrip())
    end = max(b, k)
    j = end + 1
    while j <= n:
        l = lines[j - 1]
        if l.strip() and (len(l) - len(l.lstrip())) <= indent and not l.strip().startswith(("@", "#[", ")", "]")):
            break
        j += 1
    return start, j - 1


def is_config_path(path: str) -> bool:
    p = path.lower()
    ext = os.path.splitext(p)[1]
    base = os.path.basename(p)
    return ext in CONFIG_EXT or base in CONFIG_NAMES or base.startswith(".env") or p.startswith(CONFIG_DIRS) or "/config" in p


def critical_reason(path: str, context: str) -> str | None:
    p = path.lower()
    ext = os.path.splitext(p)[1]
    base = os.path.basename(p)
    if ext in CONFIG_EXT or base in CONFIG_NAMES or base.startswith(".env") or p.startswith(CONFIG_DIRS) or "/config" in p:
        return "config"
    m = CRITICAL_WORDS.search(context)
    if m:
        return "claim:" + m.group(0).lower()
    if re.search(r"auth|security|session|secret|password|login|permission|acl", p):
        return "path"
    return None


class Source:
    def __init__(self, root: Path):
        self.root = root
        self.cache: dict[str, list[str] | None] = {}
        self.index: dict[str, list[str]] | None = None

    def resolve(self, rel: str) -> tuple[str | None, str]:
        rel = rel.lstrip("./") if rel.startswith("./") else rel
        cand = self.root / rel
        if cand.is_file():
            return rel, "ok"
        if os.path.isabs(rel):
            return None, "absolute path"
        # bare file name: try to resolve by basename if unique
        if "/" not in rel:
            if self.index is None:
                self.index = {}
                for dp, dns, fns in os.walk(self.root):
                    dns[:] = [d for d in dns if d not in {".git", "node_modules", "__pycache__"}]
                    for fn in fns:
                        self.index.setdefault(fn, []).append(os.path.relpath(os.path.join(dp, fn), self.root))
            hits = self.index.get(rel, [])
            if len(hits) == 1:
                return hits[0], "bare"
            if len(hits) > 1:
                return None, f"bare file name ambiguous ({len(hits)} matches)"
        return None, "missing"

    def lines(self, rel: str) -> list[str]:
        if rel not in self.cache:
            self.cache[rel] = (self.root / rel).read_text(encoding="utf-8", errors="replace").split("\n")
        return self.cache[rel]  # type: ignore[return-value]


def unwrap_citations(line: str) -> str:
    """Turn `[path:line]` code spans into bare [path:line] citations."""
    parts = line.split(BT)
    if len(parts) < 3:
        return line
    out = [parts[0]]
    for i in range(1, len(parts)):
        if i % 2 == 1 and CITE_RE.fullmatch(parts[i].strip()):
            out.append(parts[i])  # drop the wrapping backticks
        else:
            out.append(BT + parts[i] if i % 2 == 1 else parts[i])
            if i % 2 == 1:
                out.append(BT)
    return "".join(out)


def segments(line: str):
    """Split a markdown line into text pieces and citations, in order."""
    out = []
    pos = 0
    for m in CITE_RE.finditer(line):
        out.append(("text", line[pos:m.start()]))
        out.append(("cite", m))
        pos = m.end()
    out.append(("text", line[pos:]))
    return out


def bind_anchors(line: str):
    """Return list of (cite_match, anchors:list[str], how:str, context:str)."""
    parts = segments(line)
    cites = [p[1] for p in parts if p[0] == "cite"]
    result = []
    # groups: consecutive citations separated only by list separators
    i = 0
    n = len(parts)
    idx = 0
    while idx < n:
        if parts[idx][0] != "cite":
            idx += 1
            continue
        # start of a group
        g_start = idx
        g_end = idx
        j = idx + 1
        while j + 1 < n and parts[j][0] == "text" and parts[j + 1][0] == "cite":
            sep = parts[j][1].replace(BT, "").strip()
            if re.fullmatch(r"[,;/]|y|and|e", sep or "x") or sep == "":
                g_end = j + 1
                j += 2
            else:
                break
        group = [parts[k][1] for k in range(g_start, g_end + 1, 2)]
        before = parts[g_start - 1][1] if g_start > 0 else ""
        # clause = text since previous citation or sentence boundary, limited
        clause = before
        # anchors in the clause: code spans that look like identifiers, in order
        spans = [(m.start(), m.end(), m.group(1)) for m in SPAN_RE.finditer(clause)]
        spans = [s for s in spans if is_anchor_text(s[2]) and not CITE_RE.search(s[2])
                 and not s[2].rstrip().endswith("(")]
        tail = clause
        if spans:
            tail = clause[spans[-1][1]:]
        tail_clean = tail.replace(BT, "").strip()
        anchors_all = [s[2] for s in spans]
        how = "none"
        per = [[] for _ in group]
        # direct: last span is adjacent (only whitespace / opening punctuation between)
        if spans and re.fullmatch(r"[\s(\[:=,]*", tail_clean):
            # collect adjacent run of spans separated by / , y and
            run = [spans[-1]]
            for s in reversed(spans[:-1]):
                between = clause[s[1]:run[0][0]].replace(BT, "").strip()
                if re.fullmatch(r"[/,]|y|and|o|or|\+|->|\u2192", between or "x"):
                    run.insert(0, s)
                else:
                    break
            # citations listed inside parentheses, e.g. tuning `X` (`[a:1]`, `[b:2]`), can sit on
            # later lines of a list whose earlier anchors belong to earlier citations:
            # give such a citation the anchor written right after the previous citation.
            if len(group) > 1 and len(run) > 1 and clause[:spans[-1][0]].rstrip().endswith("("):
                fixed = [run[-1][2]]
                for k in range(1, len(group)):
                    between = line[group[k - 1].end():group[k].start()]
                    after = [x for x in SPAN_RE.findall(between) if is_anchor_text(x) and not CITE_RE.search(x)]
                    fixed.append(after[0] if after else fixed[-1])
                run = [(0, 0, x) for x in fixed]
            run_txt = [s[2] for s in run]
            if len(group) == 1:
                per[0] = run_txt
            elif len(run_txt) == len(group):
                for k in range(len(group)):
                    per[k] = [run_txt[k]]
            else:
                for k in range(len(group)):
                    per[k] = run_txt
            how = "direct"
        elif spans and tail_clean and "(" not in tail_clean and ")" not in tail_clean and "|" not in tail_clean \
                and not re.search(r"[.;:!?]", tail_clean) and len(tail_clean.split()) <= 4 \
                and not any(w.lower() in CONNECTOR_STOP for w in tail_clean.split()):
            # short prose bridge, e.g. "`admin_passwd` default [debian/odoo.conf:6]"
            run_txt = [spans[-1][2]]
            per = [list(run_txt) for _ in group]
            how = "near"
        elif spans and tail_clean.startswith("(") and tail_clean.endswith("en") or (spans and re.search(r"\([^()]*\ben\s*$", tail_clean)):
            # parenthetical location reference: "(... default comentado en [file:line])"
            gov = spans[-1][2]
            per = [[gov] for _ in group]
            how = "paren-location"
        for k, c in enumerate(group):
            # context: clause text (without code markup) + anchor
            ctx = clause[-240:]
            result.append((c, per[k], how if per[k] else "none", ctx, anchors_all[-6:]))
        idx = g_end + 1
    assert len(result) == len(cites)
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan", help="plan markdown file containing [path:line] citations")
    ap.add_argument("--root", required=True, help="repository root the citations are relative to")
    ap.add_argument("--strict", action="store_true", help="also fail on REVIEW findings")
    ap.add_argument("--critical-only", action="store_true", help="content-check only critical citations (config, auth/secrets, security, entrypoints)")
    ap.add_argument("--json", help="write full results as JSON")
    ap.add_argument("--quiet", action="store_true", help="print only non-OK findings and the summary")
    args = ap.parse_args()

    plan = Path(args.plan)
    root = Path(args.root)
    if not plan.is_file() or not root.is_dir():
        print("error: plan file or --root directory not found", file=sys.stderr)
        return 2
    src = Source(root)
    results = []
    for ln, line in enumerate(plan.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
        # unwrap citations written as code spans so backticks do not pair with neighbour spans
        line = unwrap_citations(line)
        for m, anchors, how, ctx, clause_spans in bind_anchors(line):
            path, a = m.group(1), int(m.group(2))
            b = int(m.group(3)) if m.group(3) else a
            cite = m.group(0)
            rec = {"plan_line": ln, "citation": cite, "path": path, "start": a, "end": b,
                   "anchors": anchors, "binding": how, "critical": None, "status": "OK",
                   "detail": "", "cited_text": "", "suggested_lines": []}
            results.append(rec)
            crit = critical_reason(path, ctx + " " + " ".join(anchors))
            rec["critical"] = crit
            resolved, why = src.resolve(path)
            if resolved is None:
                rec["status"] = "FILE_MISSING"
                rec["detail"] = why
                continue
            if why == "bare":
                rec["detail"] = f"bare file name resolved to {resolved}; use the full repository-relative path"
            lines = src.lines(resolved)
            total = len(lines) - 1 if lines and lines[-1] == "" else len(lines)
            if a < 1 or b < a or b > total:
                rec["status"] = "OUT_OF_RANGE"
                rec["detail"] = f"file has {total} lines"
                continue
            cited_lines = lines[a - 1:b]
            cited = "\n".join(cited_lines)
            rec["cited_text"] = cited.strip()[:160]
            if not cited.strip():
                rec["status"] = "BLANK"
                rec["detail"] = "cited line range is blank"
                continue
            do_content = (crit is not None) or not args.critical_only
            if not do_content:
                continue
            # Check A: claim says the cited location is commented out, but it is not a comment
            paren = how == "paren-location" or COMMENTED_CLAIM.search(ctx[-80:] or "")
            if COMMENTED_CLAIM.search(ctx[-120:]) and paren and not any(is_comment(l) for l in cited_lines):
                sugg = [k + 1 for k, l in enumerate(lines) if is_comment(l)]
                # prefer commented lines sharing tokens with anchors
                at = set().union(*[anchor_tokens(x) for x in anchors]) if anchors else set()
                gov = [g for g in SPAN_RE.findall(line[:m.start()]) if is_anchor_text(g) and not CITE_RE.search(g)]
                gt = set().union(*[anchor_tokens(g) for g in gov[-2:]]) if gov else set()
                gt = gt | {part for t in gt for part in t.split("_") if len(part) >= 4}
                pref = [k for k in sugg if at and present(at, lines[k - 1])]
                if not pref and gt:
                    scored = [(len(present(gt, lines[k - 1])), k) for k in sugg]
                    best = max((sc for sc, _ in scored), default=0)
                    pref = [k for sc, k in scored if sc == best and sc > 0]
                    if pref:
                        rec["governing_symbols"] = gov[-2:]
                rec["status"] = "CONTENT_MISMATCH"
                rec["suggested_lines"] = pref or sugg[:10]
                rec["detail"] = ("claim says the cited location is commented/default-commented, but line "
                                 f"{a} is not a comment: {cited.strip()[:80]!r}")
                continue
            # Check B: bound anchor tokens must appear in the cited range
            if not anchors:
                rec["status"] = "NO_ANCHOR"
                rec["detail"] = ("no bound symbol/keyword; content must be checked manually with nl -ba"
                                 if crit else "no bound symbol/keyword")
                continue
            at = set().union(*[anchor_tokens(x) for x in anchors])
            path_tokens = split_words(resolved)
            if not at:
                rec["status"] = "NO_ANCHOR"
                rec["detail"] = f"anchor {anchors!r} has no checkable tokens"
                continue
            if present(at, cited) or (at & path_tokens and all(x in path_tokens for x in at)):
                continue
            config_like = is_config_path(resolved)
            if config_like:
                # config/packaging files: the cited line (plus comment lines directly above it) must carry the anchor
                lo = a
                while lo > 1 and is_comment(lines[lo - 2]):
                    lo -= 1
                region = "\n".join(lines[lo - 1:b])
                region_label = f"line(s) {lo}-{b}" if lo != a else f"line(s) {a}-{b}"
            else:
                rs, re_ = enclosing_region(lines, a, b)
                region = "\n".join(lines[rs - 1:re_])
                region_label = f"enclosing block lines {rs}-{re_}"
            elsewhere = [k + 1 for k, l in enumerate(lines) if present(at, l)]
            if present(at, region):
                if not config_like and (crit is not None):
                    rec["status"] = "REVIEW"
                    rec["detail"] = (f"anchor {anchors!r} is not on the cited line(s) but is inside the "
                                     f"{region_label}; cite the exact line of the anchor if the claim names it")
                continue
            near = "\n".join(lines[max(0, a - 3):b + 2])
            if present(at, near):
                rec["status"] = "REVIEW"
                rec["detail"] = f"anchor {anchors!r} is within +/-2 lines of the cited range"
                continue
            if elsewhere:
                rec["status"] = "CONTENT_MISMATCH" if (crit or config_like) else "REVIEW"
                rec["suggested_lines"] = elsewhere[:10]
                rec["detail"] = (f"anchor {anchors!r} not in {region_label}; found in same file at "
                                 f"{elsewhere[:10]}")
            else:
                rec["status"] = "REVIEW"
                rec["detail"] = f"anchor {anchors!r} not found on cited line(s) nor elsewhere in file (anchor may be descriptive)"
            # coordinated anchors: "`root` o usuario PG `postgres` [a:33], [b:42]" binds both
            # symbols to the citation list; accept if another symbol of the same clause is in the region
            if rec["status"] in ("CONTENT_MISMATCH", "REVIEW") and anchors:
                others = [x for x in clause_spans if x not in anchors]
                hit = [x for x in others if present(anchor_tokens(x), region) or present(anchor_tokens(x), cited)]
                if hit:
                    rec["status"] = "OK"
                    rec["suggested_lines"] = []
                    rec["detail"] = f"matched coordinated symbol {hit[-1]!r} from the same clause"
    blocking = {"FILE_MISSING", "OUT_OF_RANGE", "BLANK", "CONTENT_MISMATCH"}
    counts: dict[str, int] = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
        if args.quiet and (r["status"] == "OK" or (r["status"] == "NO_ANCHOR" and not r["critical"])):
            continue
        tag = "CRITICAL" if r["critical"] else "normal"
        extra = f" | cited: {r['cited_text']!r}" if r["status"] != "OK" else ""
        sugg = f" | suggested: {r['suggested_lines']}" if r["suggested_lines"] else ""
        print(f"{r['status']:<16} plan:{r['plan_line']:<4} {r['citation']} [{tag}{':' + r['critical'] if r['critical'] else ''}]"
              f" anchors={r['anchors']} ({r['binding']}) {('- ' + r['detail']) if r['detail'] else ''}{extra}{sugg}")
    n_block = sum(v for k, v in counts.items() if k in blocking)
    n_review = counts.get("REVIEW", 0)
    print(f"\nSUMMARY citations={len(results)} " + " ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    fail = n_block > 0 or (args.strict and n_review > 0)
    print("RESULT:", "FAIL" if fail else "PASS")
    if args.json:
        Path(args.json).write_text(json.dumps({"results": results, "counts": counts}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
