"""Deterministically copy solver-visible AutoMat claims without reference leakage."""
import hashlib
import json
import re
import shutil
from pathlib import Path

TEMPLATE = Path(__file__).parent / "task-template"
CLAIM = re.compile(r"AUTOMAT-\d{4}\Z")
OVERLAY_ROOTS = {"task.toml", "instruction.md", "environment", "tests", "solution"}


def ignored(path):
    return "__pycache__" in path.parts or path.suffix in {".pyc", ".pyo"}


def files(root):
    """Reject links and special files before copying any tree into a task."""
    if root.is_symlink():
        raise ValueError(f"Symlinks are not allowed: {root.name}")
    found = []
    for p in sorted(root.rglob("*")):
        if ignored(p.relative_to(root)):
            continue
        if p.is_symlink() or not (p.is_dir() or p.is_file()):
            raise ValueError(f"Links/special files are not allowed: {p.relative_to(root)}")
        if p.is_file():
            found.append(p)
    return found


def copy_files(root, target):
    for p in files(root):
        dest = target / p.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(p.read_bytes())


class Adapter:
    def __init__(self, output_dir, source_dir, limit=None, overwrite=False,
                 task_ids=None, overrides_dir=None, **kwargs):
        self.output_dir, self.source_dir = Path(output_dir), Path(source_dir)
        self.limit, self.overwrite, self.task_ids = limit, overwrite, task_ids
        self.overrides_dir = Path(overrides_dir) if overrides_dir else self.source_dir / "harbor-overrides"

    def run(self):
        if self.limit is not None and self.limit < 0:
            raise ValueError("limit must be nonnegative")
        source = self.source_dir.resolve()
        output = self.output_dir.resolve()
        if source == output or source in output.parents or output in source.parents:
            raise ValueError("Source and output directories must not overlap")
        root = self.source_dir / "claims" if (self.source_dir / "claims").is_dir() else self.source_dir
        claims = [root] if CLAIM.fullmatch(root.name) else sorted(
            p for p in root.iterdir() if CLAIM.fullmatch(p.name) and p.is_dir())
        wanted = {v.upper() for v in self.task_ids} if self.task_ids is not None else None
        if wanted is not None:
            available = {p.name for p in claims}
            if wanted - available:
                raise ValueError(f"Unknown task IDs: {', '.join(sorted(wanted - available))}")
            claims = [p for p in claims if p.name in wanted]
        excluded = []
        complete = []
        for claim in claims:
            if claim.is_symlink():
                raise ValueError("Claim directory must not be a symlink")
            provenance = claim / "meta" / "provenance.json"
            reason = "missing meta/provenance.json"
            if provenance.is_symlink() or (claim / "meta").is_symlink():
                raise ValueError(f"{claim.name}: provenance must not be a symlink")
            if provenance.is_file():
                try:
                    value = json.loads(provenance.read_text())
                    if not isinstance(value, dict):
                        raise ValueError("provenance must be a JSON object")
                    if value.get("problem_id", claim.name) != claim.name:
                        raise ValueError("provenance problem_id does not match directory")
                    complete.append(claim)
                    continue
                except (ValueError, UnicodeError) as err:
                    reason = f"invalid meta/provenance.json: {err}"
            if wanted is not None:
                raise ValueError(f"Incomplete task {claim.name}: {reason}; obtain the complete released claim")
            excluded.append({"claim_id": claim.name, "reason": reason})
        claims = complete
        if self.limit is not None:
            claims = claims[:self.limit]
        if not claims and self.limit != 0:
            raise ValueError("No AutoMat claim directories found")
        prepared = []
        for claim in claims:
            if claim.is_symlink():
                raise ValueError("Claim directory must not be a symlink")
            visible = claim / "agent_view"
            if not visible.is_dir() or not (visible / "claim.txt").is_file():
                raise ValueError(f"{claim.name}: missing agent_view/claim.txt")
            visible_files = files(visible)
            text = (visible / "claim.txt").read_text()
            if not text.strip():
                raise ValueError(f"{claim.name}: empty claim")
            target = self.output_dir / claim.name.lower()
            if target.exists() and not self.overwrite:
                raise FileExistsError(target)
            if target.is_symlink():
                raise ValueError("Output task must not be a symlink")
            overlay = self.overrides_dir / claim.name
            if overlay.exists():
                if not overlay.is_dir():
                    raise ValueError("Override must be a directory")
                files(overlay)
                unexpected = {p.name for p in overlay.iterdir() if not ignored(p.relative_to(overlay))} - OVERLAY_ROOTS
                if unexpected:
                    raise ValueError(f"Unexpected override paths: {sorted(unexpected)}")
                # An overlay is a complete explicit alternative evaluator contract.
                for required in ("task.toml", "instruction.md", "environment/Dockerfile", "tests/test.sh"):
                    if not (overlay / required).is_file():
                        raise ValueError(f"{claim.name}: incomplete override, missing {required}")
            prepared.append((claim, visible, visible_files, text, target, overlay))
        for claim, visible, visible_files, text, target, overlay in prepared:
            if target.exists():
                shutil.rmtree(target)
            target.mkdir(parents=True)
            copy_files(TEMPLATE, target)
            # The template solve.sh is structural only, not an executable oracle.
            (target / "solution" / "solve.sh").unlink()
            copy_files(visible, target / "environment" / "agent_view")
            for rel in ("task.toml", "instruction.md"):
                path = target / rel
                path.write_text(path.read_text().replace("__CLAIM_ID__", claim.name)
                                .replace("__TASK_NAME__", claim.name.lower()).replace("__CLAIM_TEXT__", text))
            if overlay.exists():
                copy_files(overlay, target)
            manifest = {
                "adapter_schema": 1,
                "claim_id": claim.name,
                "evaluation_status": "curated-diagnostic-overlay" if overlay.exists() else "blocked-evaluator-unavailable",
                "upstream_parity_established": False,
                "provenance_sha256": hashlib.sha256((claim / "meta" / "provenance.json").read_bytes()).hexdigest(),
                "agent_view_sha256": {p.relative_to(visible).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                                       for p in visible_files},
                "overlay_sha256": {p.relative_to(overlay).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in files(overlay)} if overlay.exists() else {},
            }
            (target / "adaptation.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        inventory = {"adapter_schema": 1, "selected_claim_ids": [p.name for p in claims],
                     "excluded_incomplete_claims": excluded,
                     "complete_claim_count_before_limit": len(complete)}
        (self.output_dir / "adaptation-inventory.json").write_text(
            json.dumps(inventory, sort_keys=True, indent=2) + "\n")
