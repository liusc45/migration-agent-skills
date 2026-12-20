#!/usr/bin/env python3
"""Telemetry, markdown report, and HTML infographic for the modernize-backend skill.

Derived from Google's migrate-to-rust scripts/telemetry.py (Apache-2.0).
See ../NOTICE and the Apache License in ../LICENSE.

Tracks wall-clock time across task buckets (including Challenge and go/no-go),
codebase censuses, test/parity self-healing, component verdicts, web and
compute benchmarks (RSS, RPS, p50/p95/p99), and PGO staircases. Renders
modernization_report.md and, when useful, the HTML infographic template.
The cost-estimate subcommand prices infra vs engineering payback.
"""

import argparse
import datetime
import json
import os
from pathlib import Path
import re
import sys
import time

BUCKET_META = {
    "discovery": ("Discovery & Baseline Capture", "bg-sky-400"),
    "challenge": ("Devil's-Advocate Challenge", "bg-rose-400"),
    "blueprint": ("Deep Audit & Blueprint", "bg-indigo-400"),
    "decide": ("Component Decision Matrix", "bg-fuchsia-400"),
    "rewrite": ("Implementation of Chosen Paths", "bg-emerald-400"),
    "test_heal": ("Test Generation & Self-Healing Loop", "bg-amber-400"),
    "parity": ("A/B Differential Parity Verification", "bg-cyan-400"),
    "pgo_bench": ("PGO Profiling & Benchmarks", "bg-violet-400"),
    "go_nogo": ("Go / No-Go Re-Challenge", "bg-orange-400"),
}

STAGE_LABELS = {
    "legacy_baseline": "1. Legacy Baseline",
    "optimized_legacy": "1b. Optimized In Place (Keep Current Stack)",
    "safe_rust": "2. Initial Safe Rust Port (Idiomatic)",
    "soa_simd": "3. Struct-of-Arrays (SoA) & Zero-Alloc Tuning",
    "pgo_lto": "4. Profile-Guided Optimization (PGO) + Fat LTO",
    "keep_optimize": "Keep and Optimize",
    "hybrid": "Hybrid / Strangler-Fig Slice",
    "pyo3": "PyO3 / maturin Extension",
    "other": "Other Target Stack",
}

BENCHMARK_STAGE_ORDER = [
    "legacy_baseline",
    "optimized_legacy",
    "keep_optimize",
    "safe_rust",
    "soa_simd",
    "pgo_lto",
    "hybrid",
    "pyo3",
    "other",
]

VALID_VERDICTS = {
    "do_nothing",
    "keep_optimize",
    "pyo3_extension",
    "rewrite_rust_axum",
    "rewrite_rust_loco",
    "hybrid_strangler",
    "rewrite_go",
}

VALID_GO_NOGO = {"stop", "roll_back", "hold_hybrid", "proceed"}

LEGACY_EXTS = {
    ".c",
    ".cc",
    ".cpp",
    ".cxx",
    ".h",
    ".hh",
    ".hpp",
    ".f",
    ".f90",
    ".f95",
    ".for",
    ".py",
    ".java",
    ".sh",
    ".bash",
    ".r",
}
RUST_EXTS = {".rs"}


class TelemetryError(Exception):
  """Actionable error raised when telemetry input or files are invalid."""


def grade_from_score(score: int | None) -> str:
  if score is None:
    return "N/A"
  if score >= 95:
    return "A+"
  if score >= 90:
    return "A"
  if score >= 85:
    return "A-"
  if score >= 80:
    return "B+"
  if score >= 75:
    return "B"
  if score >= 65:
    return "C"
  if score >= 50:
    return "D"
  return "F"


def clamp_score(val: float, low: int = 0, high: int = 100) -> int:
  return max(low, min(high, int(round(val))))


def load_telemetry(path: Path) -> dict:
  if not path.exists():
    raise TelemetryError(
        f"Telemetry file not found: '{path}'. Run 'telemetry.py init"
        f" --telemetry {path} --project-name <name> --legacy-lang <lang>'"
        " first."
    )
  try:
    with path.open("r", encoding="utf-8") as f:
      data = json.load(f)
  except json.JSONDecodeError as exc:
    raise TelemetryError(
        f"Malformed JSON in telemetry file '{path}': {exc}. Re-initialize with"
        " 'telemetry.py init' or fix the JSON syntax."
    ) from exc
  except OSError as exc:
    raise TelemetryError(
        f"Unable to read telemetry file '{path}': {exc}"
    ) from exc
  if not isinstance(data, dict):
    raise TelemetryError(
        f"Telemetry file '{path}' must contain a top-level JSON object."
    )
  return data


def save_telemetry(path: Path, data: dict) -> None:
  try:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
      json.dump(data, f, indent=2)
  except OSError as exc:
    raise TelemetryError(
        f"Unable to write telemetry file '{path}': {exc}"
    ) from exc


def resolve_effective_model(
    cli_model: str | None, existing_model: str | None
) -> str | None:
  """Resolve the active model name from CLI flags, existing telemetry, or environment."""
  for candidate in (
      cli_model,
      existing_model,
      os.environ.get("MIGRATE_TO_RUST_MODEL"),
  ):
    if candidate and candidate.strip():
      cleaned = candidate.strip()
      if cleaned.lower() not in {"none", "unspecified", "unknown"}:
        return cleaned
  return None


def close_active_bucket(data: dict, now: float) -> None:
  active = data.get("_active_bucket")
  if isinstance(active, dict) and active.get("name"):
    bname = active["name"]
    elapsed_sec = max(0.0, now - float(active.get("started_at", now)))
    buckets = data.setdefault("_bucket_seconds", {})
    buckets[bname] = buckets.get(bname, 0.0) + elapsed_sec
    data["_active_bucket"] = None


def cmd_init(args: argparse.Namespace) -> None:
  out_path = Path(args.telemetry)
  now = time.time()
  user = getattr(args, "user", None) or os.environ.get("USER", "developer")
  model = resolve_effective_model(getattr(args, "model", None), None)
  data = {
      "project_name": args.project_name,
      "legacy_language": args.legacy_lang,
      "user": user,
      "model": model,
      "source_url": getattr(args, "source_url", None) or "",
      "scope_summary": getattr(args, "scope_summary", None) or "",
      "started_at_epoch": now,
      "completed_at": None,
      "_active_bucket": None,
      "_bucket_seconds": {k: 0.0 for k in BUCKET_META},
      "story": {
          "headline": "",
          "intro": "",
          "ch1_narrative": "",
          "ch2_narrative": "",
          "ch3_narrative": "",
          "ch4_narrative": "",
          "ch5_narrative": "",
      },
      "census": {
          "before": {
              "scanned": False,
              "files": 0,
              "code_loc": 0,
              "comment_loc": 0,
              "comment_pct": None,
              "max_file_loc": 0,
              "avg_file_loc": 0,
              "files_under_400_pct": None,
              "doc_tests": 0,
              "max_nesting_depth": None,
              "avg_fn_loc": None,
              "hazards_count": None,
              "latent_bugs_found": None,
          },
          "after": {
              "scanned": False,
              "files": 0,
              "code_loc": 0,
              "comment_loc": 0,
              "comment_pct": None,
              "max_file_loc": 0,
              "avg_file_loc": 0,
              "files_under_400_pct": None,
              "doc_tests": 0,
              "max_nesting_depth": None,
              "avg_fn_loc": None,
              "unsafe_blocks": None,
              "forbid_unsafe": False,
              "branch_coverage_pct": None,
              "clippy_warnings": None,
          },
      },
      "opportunities": [],
      "test_iterations": [],
      "parity_iterations": [],
      "benchmarks": [],
      "time_buckets": [],
      "scorecard": [],
      "roi": {},
      "spotlight": {
          "explanation": "",
          "legacy_file": "",
          "legacy_code": "",
          "rust_file": "",
          "rust_code": "",
      },
      "challenge": {},
      "components": [],
      "go_nogo": {},
  }
  save_telemetry(out_path, data)
  print(
      f"[telemetry] Initialized {out_path} for '{args.project_name}'"
      f" ({args.legacy_lang})."
  )


def cmd_start_bucket(args: argparse.Namespace) -> None:
  path = Path(args.telemetry)
  data = load_telemetry(path)
  now = time.time()
  close_active_bucket(data, now)
  data["_active_bucket"] = {"name": args.bucket, "started_at": now}
  save_telemetry(path, data)
  print(f"[telemetry] Started timer for bucket '{args.bucket}'.")


def cmd_end_bucket(args: argparse.Namespace) -> None:
  path = Path(args.telemetry)
  data = load_telemetry(path)
  now = time.time()
  close_active_bucket(data, now)
  if args.minutes is not None:
    data.setdefault("_bucket_seconds", {})[args.bucket] = (
        float(args.minutes) * 60.0
    )
  save_telemetry(path, data)
  print(f"[telemetry] Ended timer for bucket '{args.bucket}'.")


def analyze_directory(root_dir: Path, is_rust: bool) -> dict:
  if not root_dir.exists():
    raise TelemetryError(
        f"Directory to scan does not exist: '{root_dir}'. Pass a valid"
        " source directory to 'scan-codebase --dir'."
    )
  exts = RUST_EXTS if is_rust else LEGACY_EXTS
  skip_dirs = {
      ".git",
      "target",
      "build",
      "node_modules",
      ".venv",
      "__pycache__",
  }

  files_loc = []
  total_code = 0
  total_comments = 0
  doc_tests = 0
  max_nesting = 0
  fn_count = 0
  hazards = 0
  unsafe_blocks = 0
  forbid_unsafe = False

  fn_pattern_rust = re.compile(
      r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:const\s+|async\s+)?fn\s+\w+"
  )
  fn_pattern_legacy = re.compile(
      r"^\s*(?:[\w:<>~*&\s]+)\s+\w+\s*\([^;]*\)\s*(?:const)?\s*\{|"
      r"^\s*def\s+\w+\s*\(|"
      r"^\s*(?:subroutine|function)\s+\w+",
      re.IGNORECASE,
  )
  hazard_pattern = re.compile(
      r"\b(?:malloc|calloc|realloc|free|new|delete|memcpy|memset|goto|COMMON|EQUIVALENCE)\b|"
      r"\*\s*\w+\s*=|->\w+|\bstatic\s+(?!const\b)\w+",
  )
  unsafe_pattern = re.compile(r"\bunsafe\s*(?:\{|fn\b|impl\b|trait\b)")

  for dirpath, dirnames, filenames in os.walk(root_dir):
    dirnames[:] = [d for d in dirnames if d not in skip_dirs]
    for fname in filenames:
      fpath = Path(dirpath) / fname
      if fpath.suffix.lower() not in exts:
        continue
      try:
        lines = fpath.read_text(encoding="utf-8", errors="ignore").splitlines()
      except OSError:
        continue

      file_code = 0
      file_comment = 0
      in_block_comment = False
      in_doctest = False
      brace_depth = 0

      for line in lines:
        stripped = line.strip()
        if not stripped:
          continue

        if is_rust and "#![forbid(unsafe_code)]" in stripped:
          forbid_unsafe = True

        # Block comment handling
        if in_block_comment:
          file_comment += 1
          if "*/" in stripped:
            in_block_comment = False
          continue

        if stripped.startswith("/*"):
          file_comment += 1
          if "*/" not in stripped[2:]:
            in_block_comment = True
          continue

        if is_rust:
          if stripped.startswith("///") or stripped.startswith("//!"):
            file_comment += 1
            if "```" in stripped:
              if not in_doctest:
                doc_tests += 1
                in_doctest = True
              else:
                in_doctest = False
            continue
          if stripped.startswith("//"):
            file_comment += 1
            continue
        else:
          if (
              stripped.startswith("//")
              or stripped.startswith("#")
              or (
                  fpath.suffix.lower() in {".f", ".f90", ".f95", ".for"}
                  and stripped.startswith("!")
              )
          ):
            file_comment += 1
            continue

        # Count code line
        file_code += 1
        if "//" in stripped:
          file_comment += 1

        # Nesting depth estimation
        if fpath.suffix.lower() == ".py":
          indent = len(line) - len(line.lstrip(" "))
          depth = indent // 4
          max_nesting = max(max_nesting, depth)
        else:
          brace_depth += stripped.count("{") - stripped.count("}")
          brace_depth = max(0, brace_depth)
          max_nesting = max(max_nesting, brace_depth)

        if is_rust:
          if fn_pattern_rust.match(line):
            fn_count += 1
          if unsafe_pattern.search(stripped):
            unsafe_blocks += 1
        else:
          if fn_pattern_legacy.match(line):
            fn_count += 1
          hazards += len(hazard_pattern.findall(stripped))

      file_total_loc = file_code + file_comment
      if file_total_loc > 0:
        files_loc.append(file_total_loc)
        total_code += file_code
        total_comments += file_comment

  num_files = len(files_loc)
  max_loc = max(files_loc) if files_loc else 0
  avg_loc = int(round(sum(files_loc) / num_files)) if num_files else 0
  under_400 = (
      round((sum(1 for x in files_loc if x <= 400) / num_files) * 100.0, 1)
      if num_files
      else None
  )
  comment_pct = (
      round((total_comments / max(1, total_code)) * 100.0, 1)
      if total_code > 0
      else None
  )
  avg_fn_loc = (
      int(round(total_code / max(1, fn_count))) if total_code > 0 else None
  )
  measured_nesting = (
      max(1, min(max_nesting, 12 if is_rust else 15)) if num_files > 0 else None
  )

  if is_rust:
    return {
        "scanned": num_files > 0,
        "files": num_files,
        "code_loc": total_code,
        "comment_loc": total_comments,
        "comment_pct": comment_pct,
        "max_file_loc": max_loc,
        "avg_file_loc": avg_loc,
        "files_under_400_pct": under_400,
        "doc_tests": doc_tests,
        "max_nesting_depth": measured_nesting,
        "avg_fn_loc": avg_fn_loc,
        "unsafe_blocks": unsafe_blocks if num_files > 0 else None,
        "forbid_unsafe": forbid_unsafe,
    }
  return {
      "scanned": num_files > 0,
      "files": num_files,
      "code_loc": total_code,
      "comment_loc": total_comments,
      "comment_pct": comment_pct,
      "max_file_loc": max_loc,
      "avg_file_loc": avg_loc,
      "files_under_400_pct": under_400,
      "doc_tests": 0,
      "max_nesting_depth": measured_nesting,
      "avg_fn_loc": avg_fn_loc,
      "hazards_count": hazards if num_files > 0 else None,
  }


def cmd_scan_codebase(args: argparse.Namespace) -> None:
  path = Path(args.telemetry)
  data = load_telemetry(path)
  target_dir = Path(args.dir)
  is_rust = args.phase == "after"
  stats = analyze_directory(target_dir, is_rust=is_rust)

  census = data.setdefault("census", {})
  before_c = census.setdefault("before", {})
  after_c = census.setdefault("after", {})

  if is_rust:
    if args.coverage_pct is not None:
      stats["branch_coverage_pct"] = round(float(args.coverage_pct), 1)
    else:
      stats["branch_coverage_pct"] = after_c.get("branch_coverage_pct")
    if args.clippy_warnings is not None:
      stats["clippy_warnings"] = int(args.clippy_warnings)
    else:
      stats["clippy_warnings"] = after_c.get("clippy_warnings")
    after_c.update(stats)
  else:
    existing_latent = before_c.get("latent_bugs_found")
    if existing_latent is None:
      existing_latent = sum(
          1
          for o in data.get("opportunities", [])
          if o.get("category") == "latent_bug"
      )
    stats["latent_bugs_found"] = existing_latent
    before_c.update(stats)

  save_telemetry(path, data)
  print(
      f"[telemetry] Scanned '{args.phase}' codebase at {target_dir}:"
      f" {json.dumps(stats)}"
  )


def cmd_log_opportunity(args: argparse.Namespace) -> None:
  path = Path(args.telemetry)
  data = load_telemetry(path)
  entry = {
      "category": args.category,
      "title": args.title,
      "file": args.file or "",
      "description": args.description,
  }
  data.setdefault("opportunities", []).append(entry)
  if args.category == "latent_bug":
    latent = sum(
        1 for o in data["opportunities"] if o.get("category") == "latent_bug"
    )
    data.setdefault("census", {}).setdefault("before", {})[
        "latent_bugs_found"
    ] = latent
  save_telemetry(path, data)
  print(f"[telemetry] Logged {args.category}: {args.title}")


def cmd_log_test_run(args: argparse.Namespace) -> None:
  path = Path(args.telemetry)
  data = load_telemetry(path)
  cov_val = (
      round(float(args.coverage_pct), 1)
      if args.coverage_pct is not None
      else None
  )
  clippy_val = (
      int(args.clippy_warnings) if args.clippy_warnings is not None else None
  )
  entry = {
      "iteration": args.iteration,
      "total": args.total,
      "passed": args.passed,
      "failed": args.failed,
      "coverage_pct": cov_val,
      "clippy_warnings": clippy_val,
      "failures_summary": args.failures_summary,
      "fix_applied": args.fix_applied,
  }
  runs = data.setdefault("test_iterations", [])
  runs = [r for r in runs if r.get("iteration") != args.iteration]
  runs.append(entry)
  runs.sort(key=lambda r: r["iteration"])
  data["test_iterations"] = runs
  after_c = data.setdefault("census", {}).setdefault("after", {})
  if cov_val is not None:
    after_c["branch_coverage_pct"] = cov_val
  if clippy_val is not None:
    after_c["clippy_warnings"] = clippy_val
  save_telemetry(path, data)
  print(
      f"[telemetry] Logged test iteration #{args.iteration}:"
      f" {args.passed}/{args.total} passed."
  )


def cmd_log_parity_run(args: argparse.Namespace) -> None:
  path = Path(args.telemetry)
  data = load_telemetry(path)
  entry = {
      "iteration": args.iteration,
      "seeds_tested": args.seeds_tested,
      "seeds_passed": args.seeds_passed,
      "max_abs_error": args.max_abs_error,
      "divergence_cause": args.divergence_cause,
      "fix_applied": args.fix_applied,
  }
  runs = data.setdefault("parity_iterations", [])
  runs = [r for r in runs if r.get("iteration") != args.iteration]
  runs.append(entry)
  runs.sort(key=lambda r: r["iteration"])
  data["parity_iterations"] = runs
  save_telemetry(path, data)
  print(
      f"[telemetry] Logged parity iteration #{args.iteration}:"
      f" {args.seeds_passed}/{args.seeds_tested} seeds matched."
  )


def _optional_float(value):
  if value is None:
    return None
  return round(float(value), 2)


def cmd_log_benchmark(args: argparse.Namespace) -> None:
  path = Path(args.telemetry)
  data = load_telemetry(path)
  benches = data.setdefault("benchmarks", [])
  key_stage = args.stage
  key_component = getattr(args, "component", None) or ""
  benches = [
      b
      for b in benches
      if not (
          b.get("stage") == key_stage
          and (b.get("component") or "") == key_component
      )
  ]

  entry = {
      "stage": args.stage,
      "component": key_component,
      "label": args.label or STAGE_LABELS.get(args.stage, args.stage),
      "wall_time_ms": round(float(args.wall_time_ms), 2),
      "peak_rss_mb": round(float(args.peak_rss_mb), 2),
      "idle_rss_mb": _optional_float(getattr(args, "idle_rss_mb", None)),
      "rps": _optional_float(getattr(args, "rps", None)),
      "p50_ms": _optional_float(getattr(args, "p50_ms", None)),
      "p95_ms": _optional_float(getattr(args, "p95_ms", None)),
      "p99_ms": _optional_float(getattr(args, "p99_ms", None)),
      "cpu_pct": _optional_float(getattr(args, "cpu_pct", None)),
      "speedup": None,
      "rps_speedup": None,
      "notes": args.notes or "",
  }
  benches.append(entry)
  benches.sort(
      key=lambda b: (
          BENCHMARK_STAGE_ORDER.index(b["stage"])
          if b["stage"] in BENCHMARK_STAGE_ORDER
          else 99,
          b.get("component") or "",
      )
  )

  def _first(field):
    for b in benches:
      val = b.get(field)
      if val not in (None, ""):
        return float(val)
    return None

  first_ms = _first("wall_time_ms")
  first_rps = _first("rps")
  for b in benches:
    if first_ms:
      b["speedup"] = round(first_ms / max(0.001, float(b["wall_time_ms"])), 2)
    if first_rps and b.get("rps"):
      b["rps_speedup"] = round(float(b["rps"]) / max(0.001, first_rps), 2)

  data["benchmarks"] = benches
  save_telemetry(path, data)
  extras = []
  if entry["rps"] is not None:
    extras.append(f"{entry['rps']} rps")
  if entry["p95_ms"] is not None:
    extras.append(f"p95={entry['p95_ms']} ms")
  extra = f" ({', '.join(extras)})" if extras else ""
  print(
      f"[telemetry] Logged benchmark '{args.stage}': {entry['wall_time_ms']} ms"
      f"{extra}."
  )


def cmd_log_spotlight(args: argparse.Namespace) -> None:
  path = Path(args.telemetry)
  data = load_telemetry(path)
  legacy_code = args.legacy_code or ""
  if args.legacy_code_file:
    lpath = Path(args.legacy_code_file)
    if not lpath.exists():
      raise TelemetryError(f"Legacy spotlight code file not found: '{lpath}'")
    legacy_code = lpath.read_text(encoding="utf-8", errors="ignore")
  rust_code = args.rust_code or ""
  if args.rust_code_file:
    rpath = Path(args.rust_code_file)
    if not rpath.exists():
      raise TelemetryError(f"Rust spotlight code file not found: '{rpath}'")
    rust_code = rpath.read_text(encoding="utf-8", errors="ignore")

  data["spotlight"] = {
      "explanation": args.explanation,
      "legacy_file": args.legacy_file,
      "legacy_code": legacy_code,
      "rust_file": args.rust_file,
      "rust_code": rust_code,
  }
  save_telemetry(path, data)
  print("[telemetry] Updated Before/After code spotlight.")


def cmd_set_story(args: argparse.Namespace) -> None:
  path = Path(args.telemetry)
  data = load_telemetry(path)
  story = data.setdefault("story", {})
  for field in [
      "headline",
      "intro",
      "ch1_narrative",
      "ch2_narrative",
      "ch3_narrative",
      "ch4_narrative",
      "ch5_narrative",
  ]:
    val = getattr(args, field, None)
    if val:
      story[field] = val
  save_telemetry(path, data)
  print("[telemetry] Updated first-person AI narrative chapters.")


def compute_derived_metrics(data: dict) -> None:
  now = time.time()
  close_active_bucket(data, now)
  after_scanned = bool(
      ((data.get("census") or {}).get("after") or {}).get("scanned")
  )
  if after_scanned:
    data["completed_at"] = datetime.datetime.now(
        datetime.timezone.utc
    ).strftime("%Y-%m-%d %H:%M UTC")
  else:
    data.setdefault("completed_at", None)

  # 1. Time buckets (measured wall-clock time; 0 minutes when a bucket was not run)
  sec_map = data.get("_bucket_seconds", {})
  time_buckets = []
  total_minutes = 0
  active_buckets_count = 0
  for bkey, (blabel, bcolor) in BUCKET_META.items():
    secs = float(sec_map.get(bkey, 0.0))
    if secs > 0.0:
      mins = max(1, int(round(secs / 60.0)))
      active_buckets_count += 1
    else:
      mins = 0
    total_minutes += mins
    time_buckets.append({
        "bucket": bkey,
        "label": blabel,
        "minutes": mins,
        "color": bcolor,
    })
  data["time_buckets"] = time_buckets

  # 2. Measured Agent Execution Time (no synthetic human-effort multiplier)
  total_ai_hours = round(total_minutes / 60.0, 2)
  data["roi"] = {
      "total_ai_minutes": total_minutes,
      "total_ai_hours": total_ai_hours,
      "active_buckets_count": active_buckets_count,
  }

  # 3. Compute the 8 Scorecard Dimensions strictly from measured values
  census = data.get("census") or {}
  before_c = census.get("before") or {}
  after_c = census.get("after") or {}

  benches = data.get("benchmarks") or []
  has_benches = len(benches) >= 2
  if has_benches:
    base_b = benches[0]
    final_b = benches[-1]
    base_ms = max(0.001, float(base_b.get("wall_time_ms", 0.0)))
    final_ms = max(0.001, float(final_b.get("wall_time_ms", 0.0)))
    speedup = round(base_ms / final_ms, 2)
    speed_before_score = clamp_score(100.0 / max(1.0, speedup), 0, 100)
    speed_after_score = clamp_score(
        60.0 * speedup
        if speedup < 1.0
        else 60.0 + min(40.0, (speedup - 1.0) * 15.0),
        0,
        100,
    )
    speed_before_label = f"{base_b['wall_time_ms']} ms (1.0x)"
    speed_after_label = f"{final_b['wall_time_ms']} ms ({speedup:.2f}x)"
    speed_delta = (
        f"{speedup:.2f}x Faster" if speedup >= 1.0 else f"{speedup:.2f}x Slower"
    )

    rss_before = max(0.001, float(base_b.get("peak_rss_mb", 0.0)))
    rss_after = max(0.001, float(final_b.get("peak_rss_mb", 0.0)))
    rss_drop_pct = round((1.0 - rss_after / rss_before) * 100.0, 1)
    mem_before_score = clamp_score(100.0 - max(0.0, rss_drop_pct), 0, 100)
    mem_after_score = clamp_score(70.0 + rss_drop_pct * 0.3, 0, 100)
    mem_before_label = f"{base_b['peak_rss_mb']} MB Peak RSS"
    mem_after_label = f"{final_b['peak_rss_mb']} MB Peak RSS"
    mem_delta = (
        f"-{rss_drop_pct:.1f}% RAM"
        if rss_drop_pct >= 0
        else f"+{abs(rss_drop_pct):.1f}% RAM"
    )

    compute_saved_pct = int(round((1.0 - final_ms / base_ms) * 100.0))
    cost_before_score = None
    cost_after_score = clamp_score(50.0 + compute_saved_pct * 0.5, 0, 100)
    cost_before_label = "Not measured"
    cost_after_label = f"{speedup:.2f}x Throughput / Node"
    cost_delta = (
        f"-{compute_saved_pct}% Compute Hrs"
        if compute_saved_pct >= 0
        else f"+{abs(compute_saved_pct)}% Compute Hrs"
    )
  else:
    speedup = None
    speed_before_score = None
    speed_after_score = None
    speed_before_label = (
        f"{benches[0]['wall_time_ms']} ms" if benches else "Not measured"
    )
    speed_after_label = "Not measured"
    speed_delta = "Not measured"

    mem_before_score = None
    mem_after_score = None
    mem_before_label = (
        f"{benches[0]['peak_rss_mb']} MB" if benches else "Not measured"
    )
    mem_after_label = "Not measured"
    mem_delta = "Not measured"

    cost_before_score = None
    cost_after_score = None
    cost_before_label = "Not measured"
    cost_after_label = "Not measured"
    cost_delta = "Not measured"

  hazards = before_c.get("hazards_count")
  unsafe_cnt = after_c.get("unsafe_blocks")
  if hazards is not None:
    safety_before_score = clamp_score(80.0 - float(hazards) * 2.5, 0, 100)
    safety_before_label = f"{int(hazards)} Pointer/State Hazards"
  else:
    safety_before_score = None
    safety_before_label = "Not measured"

  if unsafe_cnt is not None:
    unsafe_int = int(unsafe_cnt)
    safety_after_score = (
        100
        if unsafe_int == 0
        else clamp_score(90.0 - unsafe_int * 10.0, 0, 100)
    )
    safety_after_label = f"{unsafe_int} Unsafe Blocks"
    safety_delta = (
        "100% Safe Rust" if unsafe_int == 0 else f"{unsafe_int} Unsafe"
    )
  else:
    safety_after_score = None
    safety_after_label = "Not measured"
    safety_delta = "Not measured"

  parity_runs = data.get("parity_iterations") or []
  if parity_runs:
    last_p = parity_runs[-1]
    seeds_t = max(1, int(last_p.get("seeds_tested", 0)))
    seeds_p = int(last_p.get("seeds_passed", 0))
    parity_pct = round((seeds_p / seeds_t) * 100.0, 1)
    parity_before_score = None
    parity_after_score = clamp_score(parity_pct, 0, 100)
    parity_before_label = "Not measured"
    parity_after_label = f"{parity_pct}% across {seeds_t} Seeds"
    parity_delta = f"{parity_pct}% Verified"
    parity_expl = (
        "Automated A/B differential harness verified output equivalence"
        f" across {seeds_t} deterministic seeds."
    )
  else:
    parity_before_score = None
    parity_after_score = None
    parity_before_label = "Not measured"
    parity_after_label = "Not measured"
    parity_delta = "Not measured"
    parity_expl = (
        "No A/B parity runs were logged. Run 'telemetry.py log-parity-run' to"
        " record seed comparisons."
    )

  cov_raw = after_c.get("branch_coverage_pct")
  clippy_raw = after_c.get("clippy_warnings")
  if cov_raw is not None and clippy_raw is not None:
    cov_pct = round(float(cov_raw), 1)
    clippy_w = int(clippy_raw)
    qual_before_score = None
    qual_after_score = clamp_score(cov_pct - clippy_w * 3.0, 0, 100)
    qual_before_label = "Not measured"
    qual_after_label = f"{cov_pct}% Coverage"
    qual_delta = f"{clippy_w} Warnings • {cov_pct}% Cov"
  else:
    qual_before_score = None
    qual_after_score = None
    qual_before_label = "Not measured"
    qual_after_label = "Not measured"
    qual_delta = "Not measured"

  doc_before = before_c.get("comment_pct")
  doc_after = after_c.get("comment_pct")
  u400_before = before_c.get("files_under_400_pct")
  u400_after = after_c.get("files_under_400_pct")
  if doc_before is not None and u400_before is not None:
    hygiene_before_score = clamp_score(
        float(doc_before) * 2.0 + float(u400_before) * 0.4, 0, 100
    )
    hygiene_before_label = (
        f"{doc_before}% Comments • {before_c.get('max_file_loc', 0)} Max LOC"
    )
  else:
    hygiene_before_score = None
    hygiene_before_label = "Not measured"

  if doc_after is not None and u400_after is not None:
    hygiene_after_score = clamp_score(
        float(u400_after) * 0.6 + min(40.0, float(doc_after) * 1.8), 0, 100
    )
    hygiene_after_label = (
        f"{doc_after}% Docs • {after_c.get('max_file_loc', 0)} Max LOC"
    )
    if doc_before is not None and float(doc_before) > 0:
      doc_inc = int(
          round(
              ((float(doc_after) - float(doc_before)) / float(doc_before))
              * 100.0
          )
      )
      hygiene_delta = (
          f"+{doc_inc}% Docs" if doc_inc >= 0 else f"{doc_inc}% Docs"
      )
    else:
      hygiene_delta = f"{doc_after}% Docs"
  else:
    hygiene_after_score = None
    hygiene_after_label = "Not measured"
    hygiene_delta = "Not measured"

  nest_b = before_c.get("max_nesting_depth")
  fn_b = before_c.get("avg_fn_loc")
  nest_a = after_c.get("max_nesting_depth")
  fn_a = after_c.get("avg_fn_loc")

  if nest_b is not None and fn_b is not None:
    simp_before_score = clamp_score(
        100.0 - int(nest_b) * 5.0 - int(fn_b) * 0.3, 0, 100
    )
    simp_before_label = f"Depth {int(nest_b)} • {int(fn_b)} LOC/Fn"
  else:
    simp_before_score = None
    simp_before_label = "Not measured"

  if nest_a is not None and fn_a is not None:
    simp_after_score = clamp_score(
        100.0 - max(0, int(nest_a) - 2) * 4.0 - max(0, int(fn_a) - 20) * 0.4,
        0,
        100,
    )
    simp_after_label = f"Depth {int(nest_a)} • {int(fn_a)} LOC/Fn"
    if fn_b is not None and int(fn_b) > 0:
      fn_drop = int(round(((int(fn_b) - int(fn_a)) / int(fn_b)) * 100.0))
      simp_delta = (
          f"-{fn_drop}% Fn Size"
          if fn_drop >= 0
          else f"+{abs(fn_drop)}% Fn Size"
      )
    else:
      simp_delta = f"{int(fn_a)} LOC/Fn"
  else:
    simp_after_score = None
    simp_after_label = "Not measured"
    simp_delta = "Not measured"

  data["scorecard"] = [
      {
          "id": "speed",
          "title": "Speed & PGO Throughput",
          "icon": "⚡",
          "before_score": speed_before_score,
          "before_grade": grade_from_score(speed_before_score),
          "before_label": speed_before_label,
          "after_score": speed_after_score,
          "after_grade": grade_from_score(speed_after_score),
          "after_label": speed_after_label,
          "delta_badge": speed_delta,
          "explanation": (
              "Wall-clock runtime comparison across baseline, Struct-of-Arrays"
              " (SoA) layout, and LLVM Profile-Guided Optimization (PGO)."
          ),
      },
      {
          "id": "memory",
          "title": "Memory Efficiency (RSS)",
          "icon": "💾",
          "before_score": mem_before_score,
          "before_grade": grade_from_score(mem_before_score),
          "before_label": mem_before_label,
          "after_score": mem_after_score,
          "after_grade": grade_from_score(mem_after_score),
          "after_label": mem_after_label,
          "delta_badge": mem_delta,
          "explanation": (
              "Peak resident memory footprint with pre-allocated workspace"
              " buffers and zero hot-loop heap allocations."
          ),
      },
      {
          "id": "safety",
          "title": "Memory Safety (Unsafe Audit)",
          "icon": "🛡️",
          "before_score": safety_before_score,
          "before_grade": grade_from_score(safety_before_score),
          "before_label": safety_before_label,
          "after_score": safety_after_score,
          "after_grade": grade_from_score(safety_after_score),
          "after_label": safety_after_label,
          "delta_badge": safety_delta,
          "explanation": (
              "Compile-time memory safety enforced via #![forbid(unsafe_code)],"
              " eliminating raw pointer and buffer hazards."
          ),
      },
      {
          "id": "parity",
          "title": "Output Parity & Determinism",
          "icon": "🎯",
          "before_score": parity_before_score,
          "before_grade": grade_from_score(parity_before_score),
          "before_label": parity_before_label,
          "after_score": parity_after_score,
          "after_grade": grade_from_score(parity_after_score),
          "after_label": parity_after_label,
          "delta_badge": parity_delta,
          "explanation": parity_expl,
      },
      {
          "id": "quality",
          "title": "Code Quality & Test Coverage",
          "icon": "✅",
          "before_score": qual_before_score,
          "before_grade": grade_from_score(qual_before_score),
          "before_label": qual_before_label,
          "after_score": qual_after_score,
          "after_grade": grade_from_score(qual_after_score),
          "after_label": qual_after_label,
          "delta_badge": qual_delta,
          "explanation": (
              "Unit, integration, doc-tests, and property-based proptest suites"
              " with clippy -D warnings verification."
          ),
      },
      {
          "id": "hygiene",
          "title": "Code Hygiene & Documentation",
          "icon": "📚",
          "before_score": hygiene_before_score,
          "before_grade": grade_from_score(hygiene_before_score),
          "before_label": hygiene_before_label,
          "after_score": hygiene_after_score,
          "after_grade": grade_from_score(hygiene_after_score),
          "after_label": hygiene_after_label,
          "delta_badge": hygiene_delta,
          "explanation": (
              "Public types and functions documented with rustdoc and runnable"
              " doc-tests, targeting <=400 LOC per file."
          ),
      },
      {
          "id": "simplicity",
          "title": "Cognitive Simplicity",
          "icon": "🧩",
          "before_score": simp_before_score,
          "before_grade": grade_from_score(simp_before_score),
          "before_label": simp_before_label,
          "after_score": simp_after_score,
          "after_grade": grade_from_score(simp_after_score),
          "after_label": simp_after_label,
          "delta_badge": simp_delta,
          "explanation": (
              "Decomposed deeply nested monolithic functions and mutable"
              " globals into small, composable functions."
          ),
      },
      {
          "id": "cost",
          "title": "Compute Throughput Efficiency",
          "icon": "☁️",
          "before_score": cost_before_score,
          "before_grade": grade_from_score(cost_before_score),
          "before_label": cost_before_label,
          "after_score": cost_after_score,
          "after_grade": grade_from_score(cost_after_score),
          "after_label": cost_after_label,
          "delta_badge": cost_delta,
          "explanation": (
              "Measured execution speedup and memory reduction per node"
              " across benchmark stages."
          ),
      },
  ]


def render_infographic_from_template(tpl_path: Path, data: dict) -> str:
  """Render an interactive HTML infographic from infographic_template.html and telemetry dict."""
  try:
    html = tpl_path.read_text(encoding="utf-8")
  except OSError as exc:
    raise TelemetryError(
        f"Unable to read infographic template '{tpl_path}': {exc}"
    ) from exc
  json_payload = json.dumps(data, indent=2).replace("</", "<\\/")
  return html.replace('"__TELEMETRY_JSON_PLACEHOLDER__"', json_payload)


def cmd_render_infographic(args: argparse.Namespace) -> None:
  tpath = Path(args.telemetry)
  data = load_telemetry(tpath)
  if getattr(args, "user", None):
    data["user"] = args.user
  data["model"] = resolve_effective_model(
      getattr(args, "model", None), data.get("model")
  )
  if getattr(args, "source_url", None):
    data["source_url"] = args.source_url
  if getattr(args, "scope_summary", None):
    data["scope_summary"] = args.scope_summary
  if getattr(args, "run_id", None):
    data["run_id"] = args.run_id

  compute_derived_metrics(data)
  save_telemetry(tpath, data)

  script_dir = Path(__file__).parent.resolve()
  default_tpl = script_dir.parent / "references" / "infographic_template.html"
  tpl_path = Path(args.template) if args.template else default_tpl

  if not tpl_path.exists():
    raise TelemetryError(
        f"Infographic template not found at '{tpl_path}'. Pass a valid path"
        " via '--template'."
    )

  html_out = render_infographic_from_template(tpl_path, data)

  out_path = Path(args.out)
  try:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")
  except OSError as exc:
    raise TelemetryError(
        f"Unable to write HTML infographic to '{out_path}': {exc}"
    ) from exc
  print(f"[telemetry] Rendered interactive HTML infographic to {out_path}")



def cmd_log_challenge(args: argparse.Namespace) -> None:
  path = Path(args.telemetry)
  data = load_telemetry(path)
  data["challenge"] = {
      "migration_needed": args.migration_needed,
      "bottleneck": args.bottleneck,
      "do_nothing": args.do_nothing,
      "benefit_worth_cost": args.benefit_worth_cost,
      "benchmarks_representative": args.benchmarks_representative,
      "hidden_costs": args.hidden_costs,
      "cheaper_fix": args.cheaper_fix,
      "assumption_challenged": args.assumption_challenged,
      "hypothesis": args.hypothesis,
      "decision": args.decision,
  }
  save_telemetry(path, data)
  print(
      f"[telemetry] Logged Challenge write-up "
      f"(decision={args.decision})."
  )


def cmd_log_component(args: argparse.Namespace) -> None:
  if args.verdict not in VALID_VERDICTS:
    raise TelemetryError(
        f"Invalid verdict '{args.verdict}'. "
        f"Expected one of: {', '.join(sorted(VALID_VERDICTS))}."
    )
  path = Path(args.telemetry)
  data = load_telemetry(path)
  entry = {
      "name": args.name,
      "verdict": args.verdict,
      "scores": args.scores,
      "justification": args.justification,
      "counter_argument": args.counter_argument,
  }
  rows = data.setdefault("components", [])
  rows = [r for r in rows if r.get("name") != args.name]
  rows.append(entry)
  rows.sort(key=lambda r: r["name"])
  data["components"] = rows
  save_telemetry(path, data)
  print(
      f"[telemetry] Logged component '{args.name}' "
      f"verdict={args.verdict}."
  )


def cmd_log_go_nogo(args: argparse.Namespace) -> None:
  if args.decision not in VALID_GO_NOGO:
    raise TelemetryError(
        f"Invalid go/no-go decision '{args.decision}'. "
        f"Expected one of: {', '.join(sorted(VALID_GO_NOGO))}."
    )
  path = Path(args.telemetry)
  data = load_telemetry(path)
  data["go_nogo"] = {
      "decision": args.decision,
      "reason": args.reason,
  }
  save_telemetry(path, data)
  print(f"[telemetry] Logged go/no-go decision: {args.decision}.")


def _md_cell(value) -> str:
  if value is None or value == "":
    return "—"
  text = str(value).replace("|", "\\|").replace("\n", " ")
  return text


def cmd_render_report(args: argparse.Namespace) -> None:
  path = Path(args.telemetry)
  data = load_telemetry(path)
  compute_derived_metrics(data)
  save_telemetry(path, data)

  project = data.get("project_name") or "project"
  lang = data.get("legacy_language") or "unknown"
  challenge = data.get("challenge") or {}
  components = data.get("components") or []
  benches = data.get("benchmarks") or []
  tests = data.get("test_iterations") or []
  parity = data.get("parity_iterations") or []
  go = data.get("go_nogo") or {}
  story = data.get("story") or {}
  census = data.get("census") or {}

  lines = [
      f"# Modernization report: {project}",
      "",
      f"- Legacy language / framework: {lang}",
      f"- Source: {data.get('source_url') or '—'}",
      f"- Completed: {data.get('completed_at') or 'in progress'}",
      f"- Scope: {data.get('scope_summary') or '—'}",
      "",
      "## Challenge (devil's advocate)",
      "",
  ]
  if not challenge:
    lines.append("No Challenge write-up was logged. This stage is mandatory.")
    lines.append("")
  else:
    labels = [
        ("migration_needed", "Is a migration needed?"),
        ("bottleneck", "Real bottleneck"),
        ("do_nothing", "If we do nothing"),
        ("benefit_worth_cost", "Benefit vs cost"),
        ("benchmarks_representative", "Are benchmarks representative?"),
        ("hidden_costs", "Hidden costs"),
        ("cheaper_fix", "Cheaper fix"),
        ("assumption_challenged", "Premise / bias challenged"),
        ("hypothesis", "Falsifiable hypothesis"),
        ("decision", "Challenge decision"),
    ]
    for key, label in labels:
      lines.append(f"- **{label}:** {_md_cell(challenge.get(key))}")
    lines.append("")

  lines.extend(["## Component verdicts", ""])
  if not components:
    lines.append("No per-component verdicts were logged.")
    lines.append("")
  else:
    lines.append(
        "| Component | Verdict | Scores | Justification | Counter-argument |"
    )
    lines.append("| :-------- | :------ | :----- | :------------ | :--------------- |")
    for row in components:
      lines.append(
          "| "
          + " | ".join(
              _md_cell(row.get(k))
              for k in (
                  "name",
                  "verdict",
                  "scores",
                  "justification",
                  "counter_argument",
              )
          )
          + " |"
      )
    lines.append("")

  lines.extend(["## Benchmarks", ""])
  if not benches:
    lines.append("No benchmarks were logged.")
    lines.append("")
  else:
    lines.append(
        "| Stage | Component | Wall (ms) | Peak RSS (MB) | Idle RSS (MB) "
        "| RPS | p50 | p95 | p99 | CPU % | Time × | RPS × | Notes |"
    )
    lines.append(
        "| :---- | :-------- | --------: | ------------: | ------------: "
        "| --: | --: | --: | --: | ---: | ----: | ---: | :---- |"
    )
    for b in benches:
      lines.append(
          "| "
          + " | ".join(
              [
                  _md_cell(b.get("label") or b.get("stage")),
                  _md_cell(b.get("component")),
                  _md_cell(b.get("wall_time_ms")),
                  _md_cell(b.get("peak_rss_mb")),
                  _md_cell(b.get("idle_rss_mb")),
                  _md_cell(b.get("rps")),
                  _md_cell(b.get("p50_ms")),
                  _md_cell(b.get("p95_ms")),
                  _md_cell(b.get("p99_ms")),
                  _md_cell(b.get("cpu_pct")),
                  _md_cell(b.get("speedup")),
                  _md_cell(b.get("rps_speedup")),
                  _md_cell(b.get("notes")),
              ]
          )
          + " |"
      )
    lines.append("")

  lines.extend(["## Tests and self-heal", ""])
  if not tests:
    lines.append("No test iterations were logged.")
    lines.append("")
  else:
    lines.append(
        "| Iter | Passed | Failed | Coverage % | Clippy | Failures | Fix |"
    )
    lines.append("| ---: | -----: | -----: | ---------: | -----: | :------- | :-- |")
    for t in tests:
      lines.append(
          f"| {t.get('iteration')} | {t.get('passed')}/{t.get('total')} | "
          f"{t.get('failed')} | {_md_cell(t.get('coverage_pct'))} | "
          f"{_md_cell(t.get('clippy_warnings'))} | "
          f"{_md_cell(t.get('failures_summary'))} | "
          f"{_md_cell(t.get('fix_applied'))} |"
      )
    lines.append("")

  lines.extend(["## A/B parity", ""])
  if not parity:
    lines.append("No parity iterations were logged.")
    lines.append("")
  else:
    lines.append("| Iter | Seeds passed | Max abs error | Divergence | Fix |")
    lines.append("| ---: | -----------: | :------------ | :--------- | :-- |")
    for r in parity:
      lines.append(
          f"| {r.get('iteration')} | {r.get('seeds_passed')}/{r.get('seeds_tested')} | "
          f"{_md_cell(r.get('max_abs_error'))} | "
          f"{_md_cell(r.get('divergence_cause'))} | "
          f"{_md_cell(r.get('fix_applied'))} |"
      )
    lines.append("")

  lines.extend(["## Go / no-go", ""])
  if not go:
    lines.append("No go/no-go decision was logged. This gate is mandatory before cutover.")
    lines.append("")
  else:
    lines.append(f"- **Decision:** {_md_cell(go.get('decision'))}")
    lines.append(f"- **Reason:** {_md_cell(go.get('reason'))}")
    lines.append("")

  before = (census.get("before") or {})
  after = (census.get("after") or {})
  lines.extend(
      [
          "## Code census",
          "",
          f"- Before: {before.get('files', '—')} files, "
          f"{before.get('code_loc', '—')} LOC, "
          f"comment density { _md_cell(before.get('comment_pct')) }%.",
          f"- After: {after.get('files', '—')} files, "
          f"{after.get('code_loc', '—')} LOC, "
          f"clippy warnings {_md_cell(after.get('clippy_warnings'))}, "
          f"coverage {_md_cell(after.get('branch_coverage_pct'))}%.",
          "",
      ]
  )

  if any(story.get(k) for k in ("headline", "intro", "ch1_narrative")):
    lines.extend(["## Narrative", ""])
    if story.get("headline"):
      lines.append(f"**{story['headline']}**")
      lines.append("")
    if story.get("intro"):
      lines.append(story["intro"])
      lines.append("")
    for i, key in enumerate(
        [
            "ch1_narrative",
            "ch2_narrative",
            "ch3_narrative",
            "ch4_narrative",
            "ch5_narrative",
        ],
        start=1,
    ):
      if story.get(key):
        lines.append(f"### Chapter {i}")
        lines.append("")
        lines.append(story[key])
        lines.append("")

  spotlight = data.get("spotlight") or {}
  if spotlight.get("explanation"):
    lines.extend(
        [
            "## Spotlight",
            "",
            spotlight.get("explanation", ""),
            "",
            f"- Before: `{_md_cell(spotlight.get('legacy_file'))}`",
            f"- After: `{_md_cell(spotlight.get('rust_file'))}`",
            "",
        ]
    )

  lines.extend(
      [
          "---",
          "",
          "Derived in part from Google's migrate-to-rust skill (Apache-2.0).",
          "",
      ]
  )

  out_path = Path(args.out)
  try:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
  except OSError as exc:
    raise TelemetryError(
        f"Unable to write markdown report to '{out_path}': {exc}"
    ) from exc
  print(f"[telemetry] Wrote modernization report to {out_path}")



# Example A from references/cost_model.md. Dollar figures are examples only.
COST_ESTIMATE_EXAMPLE = {
    "instances_before": 4,
    "ram_gb_before": 8.0,
    "vcpu_before": 2.0,
    "instances_after": 2,
    "ram_gb_after": 2.0,
    "vcpu_after": 2.0,
    "usd_per_gb_ram_month": 8.0,
    "usd_per_vcpu_month": 15.0,
    "usd_per_instance_month": 0.0,
    "ongoing_monthly": 40.0,
    "engineering_hours": 160.0,
    "hourly_rate": 125.0,
}


def _tier_monthly(
    instances,
    ram_gb,
    vcpu,
    usd_per_gb_ram_month,
    usd_per_vcpu_month,
    usd_per_instance_month,
):
  needed = (
      instances,
      ram_gb,
      vcpu,
      usd_per_gb_ram_month,
      usd_per_vcpu_month,
  )
  if any(v is None for v in needed):
    return None
  inst_fee = 0.0 if usd_per_instance_month is None else usd_per_instance_month
  return instances * (
      ram_gb * usd_per_gb_ram_month
      + vcpu * usd_per_vcpu_month
      + inst_fee
  )


def compute_cost_estimate(
    *,
    instances_before=None,
    ram_gb_before=None,
    vcpu_before=None,
    instances_after=None,
    ram_gb_after=None,
    vcpu_after=None,
    usd_per_gb_ram_month=None,
    usd_per_vcpu_month=None,
    usd_per_instance_month=None,
    monthly_infra_before=None,
    monthly_infra_after=None,
    ongoing_monthly=0.0,
    engineering_hours=None,
    hourly_rate=None,
    non_money_goal="",
    example=False,
) -> dict:
  """Return a cost-model dict. Money is rounded to cents; payback to 1 decimal."""
  if monthly_infra_before is None:
    monthly_infra_before = _tier_monthly(
        instances_before,
        ram_gb_before,
        vcpu_before,
        usd_per_gb_ram_month,
        usd_per_vcpu_month,
        usd_per_instance_month,
    )
  if monthly_infra_after is None:
    monthly_infra_after = _tier_monthly(
        instances_after,
        ram_gb_after,
        vcpu_after,
        usd_per_gb_ram_month,
        usd_per_vcpu_month,
        usd_per_instance_month,
    )
  if monthly_infra_before is None or monthly_infra_after is None:
    raise TelemetryError(
        "Need --monthly-infra-before and --monthly-infra-after, or instances,"
        " RAM, vCPU, and unit prices for both sides (or pass --example)."
    )
  if engineering_hours is None or hourly_rate is None:
    raise TelemetryError("Need --engineering-hours and --hourly-rate.")
  if ongoing_monthly is None:
    ongoing_monthly = 0.0

  infra_delta = monthly_infra_before - monthly_infra_after
  net = infra_delta - ongoing_monthly
  engineering_cost = engineering_hours * hourly_rate
  if net > 0:
    payback_months = engineering_cost / net
    payback_display: float | str = round(payback_months, 1)
  else:
    payback_months = None
    payback_display = "does not pay back on infra"

  return {
      "example": bool(example),
      "instances_before": instances_before,
      "ram_gb_before": ram_gb_before,
      "vcpu_before": vcpu_before,
      "instances_after": instances_after,
      "ram_gb_after": ram_gb_after,
      "vcpu_after": vcpu_after,
      "usd_per_gb_ram_month": usd_per_gb_ram_month,
      "usd_per_vcpu_month": usd_per_vcpu_month,
      "usd_per_instance_month": usd_per_instance_month,
      "monthly_infra_before": round(monthly_infra_before, 2),
      "monthly_infra_after": round(monthly_infra_after, 2),
      "ongoing_monthly": round(ongoing_monthly, 2),
      "infra_delta_per_month": round(infra_delta, 2),
      "net_monthly_savings": round(net, 2),
      "engineering_hours": engineering_hours,
      "hourly_rate": hourly_rate,
      "engineering_cost": round(engineering_cost, 2),
      "payback_months": (
          None if payback_months is None else round(payback_months, 1)
      ),
      "payback_display": payback_display,
      "non_money_goal": non_money_goal or "",
  }


def format_cost_estimate_markdown(result: dict) -> str:
  flag = " (EXAMPLE NUMBERS — replace with your invoice)" if result.get("example") else ""
  unit = []
  if result.get("usd_per_gb_ram_month") is not None:
    unit.append(f"${result['usd_per_gb_ram_month']}/GB-RAM-month")
  if result.get("usd_per_vcpu_month") is not None:
    unit.append(f"${result['usd_per_vcpu_month']}/vCPU-month")
  if result.get("usd_per_instance_month"):
    unit.append(f"${result['usd_per_instance_month']}/instance-month")
  unit_s = ", ".join(unit) if unit else "—"

  def _n(v):
    return "—" if v is None else v

  def _money(v):
    if v is None:
      return "—"
    return f"${v:,.2f}"

  lines = [
      f"## Cost model{flag}",
      "",
      "| Item | Before | After | Notes |",
      "| :--- | :----- | :---- | :---- |",
      f"| Instances | {_n(result['instances_before'])} | {_n(result['instances_after'])} | App tier |",
      f"| RAM per instance (GB) | {_n(result['ram_gb_before'])} | {_n(result['ram_gb_after'])} | |",
      f"| vCPU per instance | {_n(result['vcpu_before'])} | {_n(result['vcpu_after'])} | |",
      f"| Unit prices | {unit_s} | {unit_s} | |",
      f"| Monthly infra | {_money(result['monthly_infra_before'])} | {_money(result['monthly_infra_after'])} | |",
      f"| Ongoing extra ops / month | — | {_money(result['ongoing_monthly'])} | Two stacks, CI, on-call |",
      f"| Engineering hours | — | {result['engineering_hours']} | Through parity and canary |",
      f"| Fully loaded hourly rate | — | {_money(result['hourly_rate'])} | |",
      f"| Engineering cost | — | {_money(result['engineering_cost'])} | hours × rate |",
      f"| Net monthly savings | {_money(result['net_monthly_savings'])} |  | infra delta − ongoing |",
      f"| Payback months | {result['payback_display']} |  | |",
      f"| Non-money goal | {result['non_money_goal'] or 'none'} |  | |",
      "",
  ]
  return "\n".join(lines)


def cmd_cost_estimate(args: argparse.Namespace) -> None:
  fields = [
      "instances_before",
      "ram_gb_before",
      "vcpu_before",
      "instances_after",
      "ram_gb_after",
      "vcpu_after",
      "usd_per_gb_ram_month",
      "usd_per_vcpu_month",
      "usd_per_instance_month",
      "monthly_infra_before",
      "monthly_infra_after",
      "ongoing_monthly",
      "engineering_hours",
      "hourly_rate",
  ]
  kwargs = {name: getattr(args, name, None) for name in fields}
  if args.example:
    for key, value in COST_ESTIMATE_EXAMPLE.items():
      if kwargs.get(key) is None:
        kwargs[key] = value
    kwargs["example"] = True
  else:
    kwargs["example"] = False
  if kwargs.get("ongoing_monthly") is None:
    kwargs["ongoing_monthly"] = 0.0
  kwargs["non_money_goal"] = args.non_money_goal or ""
  result = compute_cost_estimate(**kwargs)
  md = format_cost_estimate_markdown(result)
  print(md, end="")
  if args.out:
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(f"[telemetry] Wrote cost estimate to {out}", file=sys.stderr)
  if args.telemetry:
    tpath = Path(args.telemetry)
    data = load_telemetry(tpath)
    estimates = data.setdefault("cost_estimates", [])
    estimates.append({"logged_at": time.time(), **result})
    save_telemetry(tpath, data)
    print(f"[telemetry] Logged cost estimate to {tpath}", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
  p = argparse.ArgumentParser(
      description="modernize-backend telemetry, report, and infographic CLI"
  )
  sub = p.add_subparsers(dest="cmd", required=True)

  p_init = sub.add_parser("init", help="Initialize migration_telemetry.json")
  p_init.add_argument(
      "--telemetry", required=True, help="Path to migration_telemetry.json"
  )
  p_init.add_argument(
      "--project-name", required=True, help="Human-readable project name"
  )
  p_init.add_argument(
      "--legacy-lang",
      required=True,
      help="Detected legacy language (e.g. C++14, Fortran90, Python)",
  )
  p_init.add_argument(
      "--model",
      default=None,
      help="Optional AI model identifier",
  )
  p_init.add_argument("--user", default=None, help="Developer username")
  p_init.add_argument(
      "--source-url", default=None, help="Source GitHub URL or repository path"
  )
  p_init.add_argument(
      "--scope-summary", default=None, help="Brief summary of migrated scope"
  )
  p_init.set_defaults(func=cmd_init)

  p_sb = sub.add_parser(
      "start-bucket", help="Start wall-clock timer for a task bucket"
  )
  p_sb.add_argument("--telemetry", required=True)
  p_sb.add_argument("--bucket", required=True, choices=list(BUCKET_META.keys()))
  p_sb.set_defaults(func=cmd_start_bucket)

  p_eb = sub.add_parser(
      "end-bucket", help="End wall-clock timer for a task bucket"
  )
  p_eb.add_argument("--telemetry", required=True)
  p_eb.add_argument("--bucket", required=True, choices=list(BUCKET_META.keys()))
  p_eb.add_argument(
      "--minutes",
      type=float,
      default=None,
      help="Optional explicit minutes override",
  )
  p_eb.set_defaults(func=cmd_end_bucket)

  p_scan = sub.add_parser(
      "scan-codebase",
      help="Scan Before (legacy) or After (Rust) codebase metrics",
  )
  p_scan.add_argument("--telemetry", required=True)
  p_scan.add_argument("--phase", required=True, choices=["before", "after"])
  p_scan.add_argument("--dir", required=True, help="Directory to scan")
  p_scan.add_argument("--coverage-pct", type=float, default=None)
  p_scan.add_argument("--clippy-warnings", type=int, default=None)
  p_scan.set_defaults(func=cmd_scan_codebase)

  p_opp = sub.add_parser(
      "log-opportunity",
      help="Log an architectural opportunity or latent legacy bug",
  )
  p_opp.add_argument("--telemetry", required=True)
  p_opp.add_argument(
      "--category",
      required=True,
      choices=[
          "latent_bug",
          "performance",
          "safety",
          "hygiene",
          "architecture",
      ],
  )
  p_opp.add_argument("--title", required=True)
  p_opp.add_argument("--file", default="")
  p_opp.add_argument("--description", required=True)
  p_opp.set_defaults(func=cmd_log_opportunity)

  p_tr = sub.add_parser(
      "log-test-run", help="Log a test execution & self-healing iteration"
  )
  p_tr.add_argument("--telemetry", required=True)
  p_tr.add_argument("--iteration", type=int, required=True)
  p_tr.add_argument("--total", type=int, required=True)
  p_tr.add_argument("--passed", type=int, required=True)
  p_tr.add_argument("--failed", type=int, required=True)
  p_tr.add_argument("--coverage-pct", type=float, default=None)
  p_tr.add_argument("--clippy-warnings", type=int, default=None)
  p_tr.add_argument("--failures-summary", required=True)
  p_tr.add_argument("--fix-applied", required=True)
  p_tr.set_defaults(func=cmd_log_test_run)

  p_pr = sub.add_parser(
      "log-parity-run", help="Log an A/B differential parity iteration"
  )
  p_pr.add_argument("--telemetry", required=True)
  p_pr.add_argument("--iteration", type=int, required=True)
  p_pr.add_argument("--seeds-tested", type=int, required=True)
  p_pr.add_argument("--seeds-passed", type=int, required=True)
  p_pr.add_argument("--max-abs-error", required=True)
  p_pr.add_argument("--divergence-cause", required=True)
  p_pr.add_argument("--fix-applied", required=True)
  p_pr.set_defaults(func=cmd_log_parity_run)

  p_bm = sub.add_parser(
      "log-benchmark",
      help="Log a benchmark (baseline, optimized legacy, Rust, or other)",
  )
  p_bm.add_argument("--telemetry", required=True)
  p_bm.add_argument(
      "--stage",
      required=True,
      help=(
          "Recommended: legacy_baseline, optimized_legacy, safe_rust, "
          "soa_simd, pgo_lto, keep_optimize, hybrid, pyo3, other — or a "
          "component-specific name"
      ),
  )
  p_bm.add_argument("--label", default="")
  p_bm.add_argument("--component", default="", help="Optional component name")
  p_bm.add_argument("--wall-time-ms", type=float, required=True)
  p_bm.add_argument("--peak-rss-mb", type=float, required=True)
  p_bm.add_argument("--idle-rss-mb", type=float, default=None)
  p_bm.add_argument("--rps", type=float, default=None)
  p_bm.add_argument("--p50-ms", dest="p50_ms", type=float, default=None)
  p_bm.add_argument("--p95-ms", dest="p95_ms", type=float, default=None)
  p_bm.add_argument("--p99-ms", dest="p99_ms", type=float, default=None)
  p_bm.add_argument("--cpu-pct", dest="cpu_pct", type=float, default=None)
  p_bm.add_argument("--notes", default="")
  p_bm.set_defaults(func=cmd_log_benchmark)

  p_sp = sub.add_parser(
      "log-spotlight", help="Record Before/After code snippet spotlight"
  )
  p_sp.add_argument("--telemetry", required=True)
  p_sp.add_argument("--explanation", required=True)
  p_sp.add_argument("--legacy-file", required=True)
  p_sp.add_argument("--legacy-code", default="")
  p_sp.add_argument("--legacy-code-file", default="")
  p_sp.add_argument("--rust-file", required=True)
  p_sp.add_argument("--rust-code", default="")
  p_sp.add_argument("--rust-code-file", default="")
  p_sp.set_defaults(func=cmd_log_spotlight)

  p_st = sub.add_parser(
      "set-story", help="Set first-person AI story narrative fields"
  )
  p_st.add_argument("--telemetry", required=True)
  p_st.add_argument("--headline", default=None)
  p_st.add_argument("--intro", default=None)
  p_st.add_argument("--ch1-narrative", dest="ch1_narrative", default=None)
  p_st.add_argument("--ch2-narrative", dest="ch2_narrative", default=None)
  p_st.add_argument("--ch3-narrative", dest="ch3_narrative", default=None)
  p_st.add_argument("--ch4-narrative", dest="ch4_narrative", default=None)
  p_st.add_argument("--ch5-narrative", dest="ch5_narrative", default=None)
  p_st.set_defaults(func=cmd_set_story)

  p_ri = sub.add_parser(
      "render-infographic",
      help="Compute final scorecard and render HTML infographic",
  )
  p_ri.add_argument("--telemetry", required=True)
  p_ri.add_argument(
      "--out",
      required=True,
      help="Output HTML file path",
  )
  p_ri.add_argument(
      "--template", default=None, help="Optional custom template path"
  )
  p_ri.add_argument(
      "--model",
      default=None,
      help="Optional AI model identifier",
  )
  p_ri.add_argument("--user", default=None, help="Developer username")
  p_ri.add_argument(
      "--source-url", default=None, help="Source GitHub URL or repository path"
  )
  p_ri.add_argument(
      "--scope-summary", default=None, help="Brief summary of migrated scope"
  )
  p_ri.add_argument(
      "--run-id", default=None, help="Optional explicit run ID slug"
  )
  p_ri.set_defaults(func=cmd_render_infographic)

  p_ch = sub.add_parser(
      "log-challenge", help="Log the mandatory devil's-advocate Challenge write-up"
  )
  p_ch.add_argument("--telemetry", required=True)
  p_ch.add_argument("--migration-needed", required=True)
  p_ch.add_argument("--bottleneck", required=True)
  p_ch.add_argument("--do-nothing", required=True)
  p_ch.add_argument("--benefit-worth-cost", required=True)
  p_ch.add_argument("--benchmarks-representative", required=True)
  p_ch.add_argument("--hidden-costs", required=True)
  p_ch.add_argument("--cheaper-fix", required=True)
  p_ch.add_argument("--assumption-challenged", required=True)
  p_ch.add_argument("--hypothesis", required=True)
  p_ch.add_argument(
      "--decision",
      required=True,
      help="stop, measure_more, or proceed_to_blueprint",
  )
  p_ch.set_defaults(func=cmd_log_challenge)

  p_co = sub.add_parser(
      "log-component", help="Log a per-component verdict and counter-argument"
  )
  p_co.add_argument("--telemetry", required=True)
  p_co.add_argument("--name", required=True)
  p_co.add_argument("--verdict", required=True, choices=sorted(VALID_VERDICTS))
  p_co.add_argument("--scores", required=True, help="Dimension scores as text")
  p_co.add_argument("--justification", required=True)
  p_co.add_argument("--counter-argument", required=True)
  p_co.set_defaults(func=cmd_log_component)

  p_gn = sub.add_parser(
      "log-go-nogo",
      help="Log the post-measurement go/no-go decision",
  )
  p_gn.add_argument("--telemetry", required=True)
  p_gn.add_argument(
      "--decision", required=True, choices=sorted(VALID_GO_NOGO)
  )
  p_gn.add_argument("--reason", required=True)
  p_gn.set_defaults(func=cmd_log_go_nogo)

  p_rr = sub.add_parser(
      "render-report",
      help="Render a markdown modernization report",
  )
  p_rr.add_argument("--telemetry", required=True)
  p_rr.add_argument("--out", required=True, help="Output Markdown file path")
  p_rr.set_defaults(func=cmd_render_report)

  p_ce = sub.add_parser(
      "cost-estimate",
      help="Estimate infra vs engineering payback (see references/cost_model.md)",
  )
  p_ce.add_argument(
      "--example",
      action="store_true",
      help="Fill worked example A from cost_model.md (numbers are examples)",
  )
  p_ce.add_argument("--instances-before", type=int, default=None)
  p_ce.add_argument("--ram-gb-before", type=float, default=None)
  p_ce.add_argument("--vcpu-before", type=float, default=None)
  p_ce.add_argument("--instances-after", type=int, default=None)
  p_ce.add_argument("--ram-gb-after", type=float, default=None)
  p_ce.add_argument("--vcpu-after", type=float, default=None)
  p_ce.add_argument("--usd-per-gb-ram-month", type=float, default=None)
  p_ce.add_argument("--usd-per-vcpu-month", type=float, default=None)
  p_ce.add_argument("--usd-per-instance-month", type=float, default=None)
  p_ce.add_argument("--monthly-infra-before", type=float, default=None)
  p_ce.add_argument("--monthly-infra-after", type=float, default=None)
  p_ce.add_argument("--ongoing-monthly", type=float, default=None)
  p_ce.add_argument("--engineering-hours", type=float, default=None)
  p_ce.add_argument("--hourly-rate", type=float, default=None)
  p_ce.add_argument("--non-money-goal", default="")
  p_ce.add_argument(
      "--telemetry",
      default=None,
      help="Optional migration_telemetry.json to append the estimate to",
  )
  p_ce.add_argument("--out", default=None, help="Optional markdown output path")
  p_ce.set_defaults(func=cmd_cost_estimate)

  return p


def main(argv: list[str] | None = None) -> int:
  parser = build_parser()
  args = parser.parse_args(argv)
  try:
    args.func(args)
  except TelemetryError as exc:
    print(f"[telemetry] ERROR: {exc}", file=sys.stderr)
    return 1
  except KeyError as exc:
    print(
        f"[telemetry] ERROR: Missing required telemetry key {exc}. Ensure"
        " 'telemetry.py init' was run on this file.",
        file=sys.stderr,
    )
    return 1
  return 0


if __name__ == "__main__":
  sys.exit(main())
