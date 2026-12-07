#!/usr/bin/env python3
"""Install SIEE the way a user receives it and run every suite there.

A clone is not an installation: the 1.6.1 defect passed in a clone and failed on
an installed skill, because the test looked for data/ beside scripts/. This builds
the installed layout -- a package directory holding SKILL.md, scripts/, data/,
workflows/ and VERSION, with SIEE_HOME and HOME isolated -- and runs the suites
from that tree, so every command must exit 0.

It also proves the version comes from the bundled file: with VERSION = 9.9.9 in
the copy, --version must answer 9.9.9. A duplicated literal already drifted once.

--skill <dir> copies a real skill tree (the public repository checkout).
Without it, the tree is synthesised from this repository.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SUITES = ("selftest", "selftest15", "selftest16", "verify")
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")


def build_layout(tmp, source):
    """Package a skill the way an installer lays it out, never as a clone."""
    pkg = tmp / "skills" / "siie"
    pkg.mkdir(parents=True)
    for name in ("SKILL.md", "VERSION", "LICENSE", "NOTICE", "README.md"):
        src = source / name
        if src.is_file():
            shutil.copy2(src, pkg / name)
    shutil.copytree(source / "scripts", pkg / "scripts", ignore=IGNORE)
    for name in ("data", "workflows"):
        if not (source / name).is_dir():
            raise SystemExit("source tree lacks %s/" % name)
        shutil.copytree(source / name, pkg / name, ignore=IGNORE)
    return pkg


def run(engine, args, env, label):
    proc = subprocess.run([sys.executable, str(engine)] + args,
                          capture_output=True, text=True, env=env)
    out = (proc.stdout or "") + (proc.stderr or "")
    tail = [l for l in out.splitlines() if l.startswith(("SELFTEST", "{")) or "passed" in l]
    print("[%s] exit=%d %s" % (label, proc.returncode, tail[-1] if tail else out.strip()[-120:]))
    return proc.returncode, out

def npx_variant(tmp):
    """Install the way the README says, then assert the same things there.

    This is the only evidence that survives a different installer: the tests above
    pack the skill themselves, so they cannot prove that `npx skills add` lays it
    out the way the engine expects. Missing npx is a SKIP with a reason, never
    silence, and a failed install is a failure -- it is never waved through.
    """
    npx = shutil.which("npx")
    if not npx:
        print("[npx] SKIP no npx on PATH; the installer path is unverified here")
        return []
    home = tmp / "npx-home"
    home.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update(SIEE_HOME=str(tmp / "npx-siie"), HOME=str(home), USERPROFILE=str(home))
    env.pop("PYTHONPATH", None)
    cmd = [npx, "--yes", "skills", "add", "kevinjkc/siie", "--yes"]
    print("[npx] %s" % " ".join(cmd))
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=str(home))
    out = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        print(out.strip()[-400:])
        return ["npx skills add exited %d" % proc.returncode]

    found = sorted(home.glob("**/skills/siie/scripts/siie.py"))
    if not found:
        found = sorted(home.glob("**/siie/scripts/siie.py"))
    if not found:
        print(out.strip()[-400:])
        return ["npx skills add installed nothing where expected"]
    engine = found[0]
    print("[npx] installed at %s" % engine.parent.parent)
    failures = []
    for suite in SUITES:
        code, _ = run(engine, [suite], env, "npx " + suite)
        if code != 0:
            failures.append("npx %s exited %d" % (suite, code))
    code, out = run(engine, ["--version"], env, "npx --version")
    got = out.strip().splitlines()[-1] if out.strip() else ""
    declared = (engine.parent.parent / "VERSION")
    want = declared.read_text(encoding="utf-8").strip() if declared.is_file() else ""
    print("   npx reports=%s bundled VERSION=%s" % (got, want or "<absent>"))
    if not want:
        failures.append("npx install shipped no VERSION file")
    elif got != want:
        failures.append("npx --version said %r, VERSION file says %r" % (got, want))
    return failures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", default=None,
                    help="skill tree to install from (default: this repository)")
    ap.add_argument("--keep", action="store_true", help="keep the temp layout")
    ap.add_argument("--npx", action="store_true",
                    help="also install with `npx skills add`, the path the docs use")
    args = ap.parse_args()

    here = Path(__file__).resolve().parent.parent
    source = Path(args.skill).resolve() if args.skill else here
    tmp = Path(tempfile.mkdtemp(prefix="siie-install-"))
    failures = []
    try:
        pkg = build_layout(tmp, source)
        engine = pkg / "scripts" / "siie.py"
        env = dict(os.environ)
        env.update(SIEE_HOME=str(tmp / "siie"), HOME=str(tmp), USERPROFILE=str(tmp),
                   SIEE_SKILLS_DIR=str(tmp / "skills"))
        env.pop("PYTHONPATH", None)
        print("layout: %s" % pkg)
        for suite in SUITES:
            code, _ = run(engine, [suite], env, suite)
            if code != 0:
                failures.append("%s exited %d" % (suite, code))

        declared = (pkg / "VERSION").read_text(encoding="utf-8").strip()
        code, out = run(engine, ["--version"], env, "--version")
        got = out.strip().splitlines()[-1] if out.strip() else ""
        print("   bundled VERSION=%s reported=%s" % (declared, got))
        if code != 0 or got != declared:
            failures.append("--version said %r, VERSION file says %r" % (got, declared))

        (pkg / "VERSION").write_text("9.9.9\n", encoding="utf-8")
        code, out = run(engine, ["--version"], env, "--version (mutated)")
        got = out.strip().splitlines()[-1] if out.strip() else ""
        if code != 0 or got != "9.9.9":
            failures.append("--version ignored the bundled VERSION (said %r)" % got)
        if args.npx:
            failures.extend(npx_variant(tmp))
    finally:
        if args.keep:
            print("kept: %s" % tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        for f in failures:
            print("FAIL " + f)
        return 1
    print("installed layout: every suite green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
