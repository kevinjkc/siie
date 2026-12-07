#!/usr/bin/env python3
"""Prove a missing binary is a rejection reason, using a synthetic catalog.

X1 is declared as skip=not catalog_ok, and every CI runner has gh installed, so on
CI the check never exercises its subject: it reports SKIP and proves nothing. This
fixture supplies a catalog of 90 skills (the threshold is 85), empties PATH so no
tool is installed, clears the tool_available cache, and requires
"missing dependency gh" from the provider of diagnose-ci-failures.

Capabilities and dependencies come from data/curation.json, not from SKILL.md, so
the fixture seeds a curated catalog rather than parsing fixtures nobody curates.
The cache clear is what makes it honest: without it the engine reports gh as
present and the plan reads the wrong branch.
"""

import json
import os
import sys
from pathlib import Path

here = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(here / "scripts"))
import siie  # noqa: E402

SKILLS_DIR = Path(os.environ.get("SIEE_SKILLS_DIR") or (siie.HOME / ".agents" / "skills"))
DATA_DIR = Path(os.environ.get("SIEE_HOME") or (siie.HOME / ".agents" / "siie")) / "data"
COUNT = 90
CAPS = ("debugging", "cicd", "research", "review_code", "testing")
PROVIDER = "fixture-diagnose-ci"


def write_catalog():
    """A curated catalog: SKILL.md on disk, capabilities and deps in curation.json."""
    SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    curation = {}
    for i in range(COUNT):
        name = "fixture-skill-%02d" % i
        d = SKILLS_DIR / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "SKILL.md").write_text(
            "---\nname: %s\ndescription: synthetic skill %d for the missing-dependency fixture.\n---\n\n# %s\n"
            % (name, i, name), encoding="utf-8")
        caps = [CAPS[i % len(CAPS)]]
        if i % 7 == 0:
            caps.append("debugging")
        curation[name] = {"category": "fixture", "capabilities": sorted(set(caps)), "risk": "low"}

    d = SKILLS_DIR / PROVIDER
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(
        "---\nname: %s\ndescription: diagnose CI failures needing the gh binary.\n---\n\n# %s\n"
        % (PROVIDER, PROVIDER), encoding="utf-8")
    curation[PROVIDER] = {"category": "infra", "capabilities": ["cicd", "debugging"],
                          "risk": "low", "deps": ["gh"]}
    (DATA_DIR / "curation.json").write_text(json.dumps(curation, indent=2), encoding="utf-8")
    return len(curation)


def main():
    total = write_catalog()
    print("catalog: %d curated skills under %s" % (total, SKILLS_DIR))
    if total < 85:
        print("FAIL catalog below the 85-skill threshold")
        return 1

    reg = siie.build_registry(write=False)
    print("registry built: %d skills, catalog_ok=%s"
          % (reg["counts"]["total"], reg["counts"]["total"] >= 85))

    saved = os.environ.get("PATH", "")
    os.environ["PATH"] = ""
    siie.tool_available.cache_clear()
    try:
        pci = siie.plan("diagnose the failing CI run on my PR")
        reasons = [r["reason"] for st in pci["steps"] for r in st["rejected"]]
    finally:
        os.environ["PATH"] = saved
        siie.tool_available.cache_clear()

    hits = [r for r in reasons if r == "missing dependency gh"]
    print("rejections: %d, naming the missing binary: %d" % (len(reasons), len(hits)))
    for r in sorted(set(reasons))[:5]:
        print("  " + r)
    if not hits:
        print("FAIL no rejection names the missing gh binary")
        return 1
    print("ok: %d step(s) rejected because gh is missing" % len(hits))

    pci2 = siie.plan("diagnose the failing CI run on my PR")
    reasons2 = [r["reason"] for st in pci2["steps"] for r in st["rejected"]]
    print("with the host PATH restored: %d rejection(s) %r" % (len(reasons2), sorted(set(reasons2))[:2]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
