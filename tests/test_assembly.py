"""Assembly checks for the recursive vmctl checkout.

The family members each have their own test suite, but nothing tested the layout they are
assembled INTO. Every finding of the 2026-09-08 installation review lived exactly there:

* `artwork-autopsy` poetry.lock pointed a directory dependency at `../vmctl/vmctl-core`
  while pyproject declared `../vmctl-core` — `poetry install --extras drive` aborted.
* `exhibition-vm-controller/host-controller` declared no `packages`, so Poetry looked for a
  directory named after the distribution and every build failed before installing anything.
* `artwork-autopsy/docker/Dockerfile` COPYs `vmctl-core`, which is a SIBLING of the Compose
  build context — the documented `docker compose up --build` could not work from a clean clone.

These are static checks over the checked-out tree: no builds, no network, no Docker daemon.
Run them from the superproject root with the submodules checked out.
"""

import shlex
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]

def _tracked(sub: Path, path: Path) -> bool:
    """Is `path` tracked by the submodule's git?

    The only honest definition of "part of this repo". A working checkout also carries
    gitignored trees that look exactly like the real thing — a vendored copy of a sibling
    (docker/vendor-core.sh writes one), stale agent worktrees under .claude/, virtualenvs —
    and walking those makes the suite test copies instead of the family.
    """
    r = subprocess.run(
        ["git", "-C", str(sub), "ls-files", "--error-unmatch", str(path.relative_to(sub))],
        capture_output=True,
    )
    return r.returncode == 0


def _submodules() -> list[Path]:
    """Submodule paths declared in .gitmodules that are actually checked out."""
    text = (ROOT / ".gitmodules").read_text(encoding="utf-8")
    paths = [
        line.split("=", 1)[1].strip() for line in text.splitlines() if line.strip().startswith("path")
    ]
    return [ROOT / p for p in paths if (ROOT / p).is_dir() and any((ROOT / p).iterdir())]


def _find(pattern: str) -> list[Path]:
    """Tracked files matching `pattern` inside the checked-out submodules."""
    out = []
    for sub in _submodules():
        for p in sub.rglob(pattern):
            if _tracked(sub, p):
                out.append(p)
    return sorted(out)


def _poetry_projects() -> list[Path]:
    """pyproject.toml files that Poetry builds (i.e. carry a [tool.poetry] table)."""
    keep = []
    for p in _find("pyproject.toml"):
        cfg = tomllib.loads(p.read_text(encoding="utf-8"))
        if "poetry" in cfg.get("tool", {}):
            keep.append(p)
    return keep


def _ids(paths: list[Path]) -> list[str]:
    return [str(p.relative_to(ROOT)) for p in paths]


PROJECTS = _poetry_projects()


def test_the_checkout_is_populated():
    # Guards every parametrised test below: an empty submodule tree would make them all vacuous.
    assert len(_submodules()) >= 4, "run with the submodules checked out (git submodule update --init)"
    assert PROJECTS, "no Poetry projects found in the checkout"


@pytest.mark.parametrize("pyproject", PROJECTS, ids=_ids(PROJECTS))
def test_path_dependencies_resolve(pyproject: Path):
    """A declared `{ path = ... }` dependency must exist in the assembled checkout."""
    cfg = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    deps = cfg["tool"]["poetry"].get("dependencies", {})
    for name, spec in deps.items():
        if isinstance(spec, dict) and "path" in spec:
            target = (pyproject.parent / spec["path"]).resolve()
            assert (target / "pyproject.toml").is_file(), (
                f"{name}: path dependency {spec['path']!r} does not resolve to a project "
                f"({target}) — the sibling layout the superproject provides is the supported one"
            )


@pytest.mark.parametrize("pyproject", PROJECTS, ids=_ids(PROJECTS))
def test_lock_directory_paths_match_pyproject(pyproject: Path):
    """poetry.lock's directory sources must agree with pyproject's declared paths.

    `poetry check --lock` does NOT compare them, so a regenerated lock can point one level
    off and only fail at install time — and only for the extra that carries the dependency.
    """
    lockfile = pyproject.parent / "poetry.lock"
    if not lockfile.is_file():
        pytest.skip("no lockfile")
    cfg = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    declared = {
        n: s["path"]
        for n, s in cfg["tool"]["poetry"].get("dependencies", {}).items()
        if isinstance(s, dict) and "path" in s
    }
    lock = tomllib.loads(lockfile.read_text(encoding="utf-8"))
    locked = {
        p["name"]: p["source"]["url"]
        for p in lock["package"]
        if p.get("source", {}).get("type") == "directory"
    }
    for name, path in declared.items():
        if name in locked:
            assert locked[name] == path, (
                f"{name}: lock says {locked[name]!r}, pyproject says {path!r} — "
                f"regenerate the lock from the sibling-checkout layout"
            )


@pytest.mark.parametrize("pyproject", PROJECTS, ids=_ids(PROJECTS))
def test_poetry_can_discover_the_source_package(pyproject: Path):
    """Poetry derives the package dir from the distribution NAME unless `packages` says otherwise.

    When the two differ (distribution `exhibition-vm-controller`, package `vm_controller`) every
    build fails in the masonry backend with ModuleOrPackageNotFoundError — including the
    documented `pip install -e .`.
    """
    poetry = tomllib.loads(pyproject.read_text(encoding="utf-8"))["tool"]["poetry"]
    root = pyproject.parent
    if "packages" in poetry:
        for entry in poetry["packages"]:
            base = root / entry.get("from", "")
            inc = entry["include"]
            assert (base / inc).exists() or list(base.glob(inc)), f"packages: {inc!r} not found"
        return
    name = poetry.get("name")
    if name is None:
        pytest.skip("no [tool.poetry] name (PEP 621 metadata)")
    module = name.replace("-", "_").replace(".", "_")
    candidates = [root / module, root / "src" / module, root / f"{module}.py", root / "src" / f"{module}.py"]
    assert any(c.exists() for c in candidates), (
        f"{name}: no {module}/ (or src/{module}/) and no explicit `packages` — "
        f"Poetry cannot find the source package and every build fails"
    )


def _compose_build_targets() -> list[tuple[Path, Path, Path]]:
    """(compose file, build context dir, Dockerfile) for every service that builds an image."""
    targets = []
    for compose in _find("docker-compose*.yml") + _find("compose*.yml"):
        try:
            doc = yaml.safe_load(compose.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            continue
        for svc in (doc.get("services") or {}).values():
            build = svc.get("build")
            if not isinstance(build, dict):
                continue
            ctx = (compose.parent / build.get("context", ".")).resolve()
            dockerfile = (ctx / build.get("dockerfile", "Dockerfile")).resolve()
            if dockerfile.is_file():
                targets.append((compose, ctx, dockerfile))
    # de-duplicate: several services usually build the same image
    return sorted(set(targets))


BUILD_TARGETS = _compose_build_targets()

#: Documented preparation steps a component ships for its own build context (a build context
#: cannot reach a sibling checkout, so the pinned dependency has to be copied in first — CI does
#: the same thing in its prepare job). The checks below run these before looking at the context,
#: so they test the DOCUMENTED path, not a hand-prepared tree.
PREPARE_SCRIPTS = ("docker/vendor-core.sh",)


def _prepare(context: Path) -> None:
    for rel in PREPARE_SCRIPTS:
        script = context / rel
        if script.is_file():
            subprocess.run([str(script)], cwd=context, check=True, capture_output=True)


@pytest.mark.parametrize(
    "compose,context,dockerfile",
    BUILD_TARGETS,
    ids=[f"{c.parent.name}:{d.name}" for c, _, d in BUILD_TARGETS],
)
def test_dockerfile_copies_stay_inside_the_build_context(compose: Path, context: Path, dockerfile: Path):
    """Every `COPY <src>` must resolve inside the context Compose declares.

    A source that only exists as a SIBLING of the context (`../vmctl-core`) builds in CI, where
    the pipeline vendors it in, and fails for everyone following the documented quickstart. The
    component's own preparation script runs first (see PREPARE_SCRIPTS), so what is checked is
    the documented sequence rather than a tree somebody prepared by hand.
    """
    _prepare(context)
    stages = set()
    missing = []
    for raw in dockerfile.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        upper = line.upper()
        if upper.startswith("FROM "):
            parts = line.split()
            if len(parts) >= 4 and parts[-2].upper() == "AS":
                stages.add(parts[-1].lower())
            continue
        if not upper.startswith("COPY "):
            continue
        try:
            tokens = shlex.split(line)[1:]
        except ValueError:
            continue
        # `COPY --from=<stage|image>` reads from another stage, not from the context.
        if any(t.startswith("--from=") for t in tokens):
            continue
        srcs = [t for t in tokens if not t.startswith("--")][:-1]
        for src in srcs:
            if "$" in src:  # ARG/ENV interpolated — not statically resolvable
                continue
            cleaned = src.rstrip("/") or "."
            if cleaned in (".", "./"):  # the whole context
                continue
            if not list(context.glob(cleaned)):
                missing.append(src)
    assert not missing, (
        f"{dockerfile.relative_to(ROOT)} COPYs {missing} which are not in the build context "
        f"{context.relative_to(ROOT)} declared by {compose.relative_to(ROOT)} — a clean "
        f"recursive clone cannot run the documented build"
    )
