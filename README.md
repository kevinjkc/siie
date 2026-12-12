# SIEE — Skill Intelligence and Evolution Engine

SIEE turns the skills installed in your agent into a **capability registry** and
answers one question: *given this request, which capabilities are needed, and
which installed skill provides each one best?*

It plans multi-step work, explains every selection and rejection, records what
actually happened, and measures routing quality over time. It is a single
dependency-free Python file plus data — no packages, no network calls, no
service to run.

## What it does

- **Plan**: ordered steps with selected/rejected skills, score breakdown, risks,
  parallel lanes and dependencies.
- **Select**: a compact shortlist when you only need the picks.
- **Graph and gaps**: who provides, requires or precedes a capability; what has
  zero or one provider.
- **Outcomes and quality**: plan vs. execution vs. result vs. quality are kept
  separate; quality needs evidence and stays `not_evaluable` without it.
- **Routing metrics**: precision@k, recall@k, MRR, archetype accuracy, unknown
  rate and routing regret on a labelled benchmark.
- **Workflows**: turn a repeated plan into a versioned, reusable workflow.

## Requirements

- Python 3.9+ (standard library only; CI validates 3.9 and 3.12).
- An agent that loads `SKILL.md` files (Claude Code, Codex, Cursor, Gemini CLI,
  Copilot, OpenCode, or any compatible runner).
- No API keys, no network access, no external services.

## Install

The easiest path is the skills CLI:

```bash
npx skills add kevinjkc/siee
```

Manual install: clone the repository into your agent's skills directory, for
example `~/.agents/skills/siee` or `~/.claude/skills/siee`:

```bash
git clone https://github.com/kevinjkc/siee.git ~/.agents/skills/siee
```

## First run

Run from the installed skill directory:

```bash
cd ~/.agents/skills/siee
python scripts/siie.py build
python scripts/siie.py plan "review this pull request for security"
python scripts/siie.py verify
```

`build` scans your installed skills and writes `registry.json` and `graph.json`
to the state directory. Data and workflow templates are seeded automatically on
first run; nothing needs a separate installer. Commands that only answer
questions about the program itself (`--version`, `--help`) create no state at all.

## Catalog availability

The skill as installed carries no prebuilt catalog. On a fresh install the
`library` commands answer with an actionable diagnostic — `LIBRARY: no catalog at
<state>/state/library or <skill>/state/library`, exit code 3 — and `build --global`
is how you create one for this machine. A catalog describes the roots of the host
it was scanned on, so it is never shipped here and never shared.

## Configuration

| variable | default | purpose |
|---|---|---|
| `SIEE_HOME` | `~/.agents/siie` | state root (registry, graph, telemetry, workflows) |
| `SIEE_SKILLS_DIR` | `~/.agents/skills`, else the first detected agent root | skills to scan for the local registry |

Without `SIEE_SKILLS_DIR`, SIEE keeps `~/.agents/skills` when it exists;
otherwise it looks in common roots such as `~/.claude/skills`, `~/.codex/skills`,
`~/.cursor/skills`, `~/.gemini/skills`, `~/.copilot/skills` and
`~/.config/opencode/skills`.

## Privacy

- All state stays on your machine; SIEE makes no network requests.
- `state/`, `telemetry/` and `registry.json` are runtime data, not shipped here.
- Nothing is published or shared automatically.

## Tests

```bash
python scripts/siie.py selftest
python scripts/siie.py selftest15
python scripts/siie.py selftest16
python scripts/siie.py verify
```

The suites run entirely on temporary fixtures and pass on a machine with zero
installed skills, both in a repository checkout and in an installed skill where
only `SKILL.md` and `scripts/` live beside the agent.

## Changes

Release history and the exact behaviour of each version are in
[`CHANGELOG.md`](CHANGELOG.md).

## Development

SIEE is developed with AI assistance (open-source coding AI, via DeepAI Code
Desktop), with direction, review and testing by the author. Every release is
reviewed and verified by hand before publishing.

## License

SIEE is licensed under the **Apache License, Version 2.0**.

Copyright (c) 2026 **Kevin Richard Jose Vilarim Cavalcanti**.

The full text is in [`LICENSE`](LICENSE); attribution and third-party scope are in
[`NOTICE`](NOTICE). Apache-2.0 allows commercial use, modification and
incorporation into proprietary products, provided `LICENSE`/`NOTICE` are
preserved, modified files are marked, and the patent grant is respected. It does
not grant trademark rights and comes without warranty.

## Author

Kevin Richard Jose Vilarim Cavalcanti — [@kevinjkc](https://github.com/kevinjkc).

## Resumo em português

O SIEE transforma as skills instaladas no seu agente em um registro de
capacidades: ele planeja o trabalho passo a passo, explica cada escolha (e
cada rejeição), registra o que realmente aconteceu e mede a qualidade do
roteamento ao longo do tempo. É um único arquivo Python da biblioteca padrão,
sem dependências, sem rede e sem serviços para rodar. Desenvolvido com apoio
de IA, com direção, revisão e testes por Kevin Richard.
