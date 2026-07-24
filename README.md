# vmctl

[![ZKM](https://img.shields.io/badge/ZKM-Karlsruhe-blue)](https://zkm.de)
[![ZKM Open Source](https://img.shields.io/badge/ZKM-Open%20Source-blue)](https://github.com/zkmkarlsruhe)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A platform for the conservation of born-digital and media art — automated analysis, a research
workbench for reviving works on period virtual machines, and gallery-safe exhibition playback.
Developed at **ZKM | Center for Art and Media Karlsruhe**.

## Overview

VM-conservation platform for media art — the superproject wiring the family as
submodules. `git clone --recursive` gets the whole set co-located (the
`artwork-autopsy` / `research-vm-controller` → `vmctl-core` path deps resolve
because the submodules sit as siblings).

**This is a roadmap as much as a release.** The pieces sit at different maturity.
Take the status column below at face value: some parts are validated and ready to
run, one is built but not yet proven end-to-end. We would rather tell you that than
have you find out.

## The arc

Three stages carry **one** artwork through **one** system: **analysis → workbench →
exhibition**. `artwork-autopsy` tears an unknown born-digital work apart and works out
what it needs; `research-vm-controller` (rvmc — *roadmap, not in this clone*) turns that
into a revival on a period VM; `exhibition-vm-controller` (evmc) locks a verified result
into a gallery-safe playback. `vmctl-core` is the shared spine, `docs` the shared
knowledge, `wayback-mcp` the shared dead-server helper. A recursive clone brings the
five published members; rvmc is tracked on vmctl.org until its first revival is proven.

## Members

| submodule | role | status |
|---|---|---|
| `artwork-autopsy` | deterministic-static + agentic analysis brain | **usable** — validated on a benchmark (10/11 across six runtime families), EU-sovereign model stack |
| `vmctl-core` | shared lib — artwork-drive schema, base-image catalog, plugin spec, VM backends | **usable** — the shared foundation |
| `docs` | family docs — source for **docs.vmctl.org**; clone it and point an AI agent at it | **usable** — read it, or serve it |
| `exhibition-vm-controller` | evmc — the exhibition/playback controller | **published** — already public |
| `wayback-mcp` | shared MCP tool — web-archive resolution for dead-endpoint revival | **usable** — autopsy's archive side-car |
| `research-vm-controller` | rvmc — the analysis→revival workbench controller | **roadmap** — built, but no full autonomous revival has run against a real work yet; described on **vmctl.org**, code not yet published |

> **rvmc is honest roadmap.** Every piece it depends on works individually, and we are
> confident it will come together — but until a real artwork has been revived
> end-to-end and verified, we report it as pending rather than claim it early. Follow
> its progress on vmctl.org.

## Docs

Cross-cutting documentation lives in its own repo (`vmctl-docs`), wired here as
the [`docs/`](docs/) submodule so a recursive clone still gets it. It is the
source for **docs.vmctl.org** — generated from the repo with its own CI, separate
from the code's release cadence. Holds `getting-started/`, `guides/`,
`operations/`, `reference/`, and the `whitepaper/` source. Per-repo docs stay in
each code submodule.

## Clone

    git clone --recurse-submodules https://github.com/zkmkarlsruhe/vmctl.git

A recursive clone brings the five published members co-located, so autopsy's `../vmctl-core`
path-dep and the `../wayback-mcp` side-car build resolve. To try the analysis:
`cd vmctl/artwork-autopsy` and follow its [README](artwork-autopsy/README.md) Quickstart.
`research-vm-controller` (rvmc) is **roadmap-only** — tracked on vmctl.org, not part of this
release until its first end-to-end revival is proven.

## License

MIT — a **ZKM Open-Source project**, Center for Art and Media Karlsruhe.
Not affiliated with The Sleuth Kit's *Autopsy*; `artwork-autopsy` shares the
forensic-dissection metaphor, not the codebase.
