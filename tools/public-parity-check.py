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

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = "MANIFEST.json"


def load_builder():
    spec = importlib.util.spec_from_file_location("builder", ROOT / "tools" / "build-public.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def normalise(raw):
    """Compare content, not line endings.

    A clone with core.autocrlf=true writes CRLF, and every published file would
    read as edited when nothing was touched. The bundle ships .gitattributes, but
    a gate must not depend on the clone being configured the way CI configures it.
    """
    return raw.replace(b"\r\n", b"\n")


def kind_difference(tree_path, expected):
    """Say whether a file was edited or merely checked out with CRLF."""
    raw = tree_path.read_bytes()
    if hashlib.sha256(normalise(raw)).hexdigest() == expected:
        return "only the line endings differ from the manifest (CRLF checkout; content is identical)"
    return "content differs from the manifest"


def inventory(root):
    return {p.relative_to(root).as_posix() for p in root.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts}


def check_manifest(tree, hashes_only=False):
    """Verify the tree against the manifest it ships.

    This is the mode the published repository uses: it has no build-public.py,
    because engineering tooling is not product, so the artifact must be able to
    prove itself. Same verdicts, same messages.
    """
    path = tree / MANIFEST
    if not path.is_file():
        print("FAIL no %s in the tree: nothing proves what it published" % MANIFEST)
        return 1
    doc = json.loads(path.read_text(encoding="utf-8"))
    files = doc.get("files") or {}
    present = inventory(tree)
    present.discard(MANIFEST)
    print("bundle: %d files declared by %s in %s" % (len(files), MANIFEST, tree.name))
    missing = sorted(rel for rel in files if rel not in present)
    changed = sorted(rel for rel in files if rel in present
                     and hashlib.sha256(normalise((tree / rel).read_bytes())).hexdigest() != files[rel])
    extra = sorted(present - set(files))
    for rel in missing:
        print("FAIL declared but missing: " + rel)
    for rel in changed:
        print("FAIL differs from the published hash: %s :: %s" % (rel, kind_difference(tree / rel, files[rel])))
    for rel in extra:
        top = rel.split("/")[0]
        why = {
            "docs": "engineering documentation, not product",
            "state": "runtime state, machine-specific",
            "telemetry": "runtime telemetry, machine-specific",
            "tools": "engineering tooling, not deployed",
            "tests": "development tree only",
        }.get(top, "outside the published manifest")
        if top == ".github":
            why = "CI workflows added by the repository, not by the bundle"
        print("excluded by design (%s): %s" % (why, rel))
    if missing or changed:
        print("parity: FAIL (%d missing, %d different)" % (len(missing), len(changed)))
        return 1
    print("parity: every published file matches the hash it declares")
    if hashes_only:
        return 0
    return validate_bundle(tree)


def validate_bundle(bundle):
    check = subprocess.run([sys.executable, str(ROOT / "tools" / "installed-layout-check.py"),
                            "--skill", str(bundle)], capture_output=True, text=True)
    raw = (check.stdout or "") + (check.stderr or "")
    tail = [l for l in raw.splitlines()
            if l.startswith(("SELFTEST", "installed layout", "FAIL", "[npx", "   "))]
    for line in tail[-6:]:
        print("  " + line)
    if check.returncode != 0:
        print(raw[-800:])
        print("parity: FAIL the published bundle did not pass the installed-layout check")
        return 1
    print("parity: the bundle validated here is the bundle published")
    return 0


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    hashes_only = "--hashes-only" in sys.argv
    tree = Path(args[0]).resolve() if args else ROOT
    if not (ROOT / "tools" / "build-public.py").is_file():
        return check_manifest(tree, hashes_only)
    if hashes_only:
        return check_manifest(tree, True)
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
                         if normalise((produced / rel).read_bytes()) != normalise((tree / rel).read_bytes()))
        for rel in missing:
            print("FAIL missing from the published tree: " + rel)
        for rel in changed:
            same_as_built = normalise((produced / rel).read_bytes()) == normalise((tree / rel).read_bytes())
            why = ("only the line endings differ (CRLF checkout; content is identical)"
                   if same_as_built else "content differs from what build-public.py produces")
            print("FAIL differs: %s :: %s" % (rel, why))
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