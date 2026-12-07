#!/usr/bin/env python3
"""Prove that what the CI judges is what build-public.py publishes.

The 1.6.1 defects and the out-of-reach tag shared one root cause: evidence came
from a tree that was not the published one. The suite job runs in the checkout;
the installed-layout job packs a skill the way an installer does. Neither of them
says the checkout *is* the published artifact.

This runs the real builder over the checkout, compares its output file by file with
the tree under test, and then validates that very bundle with the same script the
installed-layout job uses (--skill), so the published content is what passed.

Paths the allowlist excludes by design (docs/, state/, telemetry/, tools/, data/
outside the seed list) are reported as excluded, never silently skipped.
"""

import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_builder():
    spec = importlib.util.spec_from_file_location("builder", ROOT / "tools" / "build-public.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def inventory(root):
    return {p.relative_to(root).as_posix() for p in root.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}


def main():
    tree = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT
    builder = load_builder()
    tmp = Path(tempfile.mkdtemp(prefix="siie-parity-"))
    try:
        produced = builder.assemble(tmp / "bundle")
        published = inventory(produced)
        present = inventory(tree)
        print("bundle: %d files in %s" % (len(published), tree.name))

        missing = sorted(published - present)
        extra = sorted(present - published)
        changed = sorted(rel for rel in published & present
                         if (produced / rel).read_bytes() != (tree / rel).read_bytes())
        for rel in missing:
            print("FAIL missing from the published tree: " + rel)
        for rel in changed:
            print("FAIL differs from what build-public.py produces: " + rel)
        for rel in extra:
            top = rel.split("/")[0]
            why = {
                "docs": "engineering documentation, not product",
                "state": "runtime state, machine-specific",
                "telemetry": "runtime telemetry, machine-specific",
                "tools": "engineering tooling, not deployed",
                "tests": "development tree only",
            }.get(top, "outside the allowlist")
            if top in ("data", "workflows"):
                why = "outside the seed list"
            print("excluded by design (%s): %s" % (why, rel))

        if missing or changed:
            print("parity: FAIL (%d missing, %d different)" % (len(missing), len(changed)))
            return 1
        print("parity: the tree under test is exactly what build-public.py publishes")

        # The validator lives in the checkout, not in the bundle: it is CI tooling,
        # and --skill points it at the bundle instead of at the checkout.
        check = subprocess.run([sys.executable, str(ROOT / "tools" / "installed-layout-check.py"),
                                 "--skill", str(produced)], capture_output=True, text=True)
        tail = [l for l in ((check.stdout or "") + (check.stderr or "")).splitlines()
                if l.startswith(("SELFTEST", "installed layout", "FAIL", "[npx", "   "))]
        raw = ((check.stdout or "") + (check.stderr or ""))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for line in tail[-6:]:
        print("  " + line)
    if check.returncode != 0:
        print(raw[-800:])
        print("parity: FAIL the published bundle did not pass the installed-layout check")
        return 1
    print("parity: the bundle validated here is the bundle published")
    return 0


if __name__ == "__main__":
    sys.exit(main())