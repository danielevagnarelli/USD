"""
build.py - Master build pipeline for Umbra Spire USD project.

Usage:
    python build.py               # Full rebuild
    python build.py --only cauldron   # Run only scripts matching 'cauldron'
    python build.py --dry-run         # Preview what would run without executing
"""

import subprocess
import sys
import time
import argparse
from pathlib import Path
# =============================================================================
# SCRIPT REGISTRY
# Add new scripts here in the order they should run.
# Stages are for readability — execution is strictly top-to-bottom.
# =============================================================================

SCRIPTS = [

    # -------------------------------------------------------------------------
    # Stage 1 - Props
    # Individual asset generators. Order matters if assets reference each other.
    # -------------------------------------------------------------------------
    "scripts/generators/lantern.py",
    "scripts/generators/cauldron.py",

    # -------------------------------------------------------------------------
    # Stage 2 - Assembly
    # Composes everything into the final scene. Always runs last.
    # -------------------------------------------------------------------------
    "scripts/assembly/room.py",

]

# =============================================================================
# BUILD RUNNER - No need to edit below this line
# =============================================================================

RESET  = "\033[0m"
BOLD   = "\033[1m"
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
DIM    = "\033[2m"


def parse_args():
    parser = argparse.ArgumentParser(description="Umbra Spire - USD Build Pipeline")
    parser.add_argument(
        "--only",
        metavar="KEYWORD",
        help="Run only scripts whose path contains KEYWORD (case-insensitive)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would run without executing anything"
    )
    return parser.parse_args()


def filter_scripts(scripts, keyword):
    return [s for s in scripts if keyword.lower() in s.lower()]


def run_script(script_path):
    """Run a single script and return (success, duration, error_output)."""
    start = time.time()
    result = subprocess.run(
        [sys.executable, script_path],
        capture_output=True,
        text=True
    )
    duration = time.time() - start
    return result.returncode == 0, duration, result.stderr.strip()


def print_header(scripts, dry_run, only):
    print(f"\n{BOLD}{'='*60}{RESET}")
    print(f"{BOLD}  Umbra Spire — USD Build Pipeline{RESET}")
    print(f"{BOLD}{'='*60}{RESET}")
    if dry_run:
        print(f"  {YELLOW}DRY RUN — nothing will be executed{RESET}")
    if only:
        print(f"  {CYAN}Filter: '{only}'{RESET}")
    print(f"  Scripts queued: {len(scripts)}")
    print(f"{BOLD}{'='*60}{RESET}\n")


def main():
    args = parse_args()

    scripts = SCRIPTS

    # Warn if registry is empty
    if not scripts:
        print(f"\n{YELLOW}Warning: No scripts registered in SCRIPTS list.{RESET}")
        print(f"{DIM}Add script paths to the SCRIPTS list in build.py to get started.{RESET}\n")
        sys.exit(0)

    # Apply --only filter
    if args.only:
        scripts = filter_scripts(scripts, args.only)
        if not scripts:
            print(f"\n{RED}No scripts matched '{args.only}'.{RESET}\n")
            sys.exit(1)

    print_header(scripts, args.dry_run, args.only)

    results = []

    for script in scripts:
        path = Path(script)
        label = f"  {path.name:<35} {DIM}({script}){RESET}"

        if args.dry_run:
            print(f"{CYAN}  [DRY RUN]{RESET}  {script}")
            continue

        if not path.exists():
            print(f"{label}  {RED}MISSING{RESET}")
            results.append((script, False, 0.0, "File not found"))
            continue

        print(f"  Running  {script} ...", end="", flush=True)
        success, duration, error = run_script(script)

        if success:
            print(f"\r{GREEN}  ✓ OK    {RESET} {script:<45} {DIM}{duration:.2f}s{RESET}")
        else:
            print(f"\r{RED}  ✗ FAIL  {RESET} {script:<45} {DIM}{duration:.2f}s{RESET}")
            if error:
                for line in error.splitlines():
                    print(f"           {DIM}{line}{RESET}")

        results.append((script, success, duration, error))

    if args.dry_run:
        print(f"\n{DIM}Dry run complete. {len(scripts)} script(s) would have run.{RESET}\n")
        return

    # Summary
    total     = len(results)
    succeeded = sum(1 for _, ok, _, _ in results if ok)
    failed    = total - succeeded
    total_time = sum(d for _, _, d, _ in results)

    print(f"\n{BOLD}{'='*60}{RESET}")
    print(f"  {GREEN}Passed: {succeeded}{RESET}   {RED}Failed: {failed}{RESET}   Total: {total}   Time: {total_time:.2f}s")
    print(f"{BOLD}{'='*60}{RESET}\n")

    if failed:
        print(f"{RED}Build finished with errors.{RESET}\n")
        sys.exit(1)
    else:
        print(f"{GREEN}Build complete.{RESET}\n")


if __name__ == "__main__":
    main()