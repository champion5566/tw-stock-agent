"""Public, deterministic facts artifact; never an AI original or delivery receipt."""
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile
from zoneinfo import ZoneInfo

TW = ZoneInfo("Asia/Taipei")
SCHEMA = "mechanical-facts-v1"


def path_for(relative):
    return Path("facts") / relative.parts[1] / relative.name


def create(target, relative, body, report):
    """Called only for a newly selected, eligible canonical report."""
    from report_scenarios import render_markdown

    path = target / path_for(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    facts = {
        "schema_version": SCHEMA,
        "kind": "FACTS_ONLY",
        "source_path": relative.as_posix(),
        "source_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "source_generated_at_taipei": report["generated_at_taipei"],
        "rendered_at_taipei": datetime.now(TW).isoformat(),
        "scenario": report["scenario"],
        "publication_status": "PENDING_PUSH_AND_READBACK",
        "ai_original_status": "NOT_CERTIFIED",
        "delivery_ack": "UNKNOWN",
        "formal_sample_eligible": False,
        "markdown": render_markdown(report),
    }
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(facts, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
        # Create-only; a retry cannot replace an existing facts file.
        os.link(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.DEVNULL)


def inspect(ref, day, slot, timing, bundle):
    """Audit facts separately against exact canonical bytes and commit at a pinned ref."""
    relative = Path(f"reports/{day}/{slot}.json")
    fact_path = path_for(relative).as_posix()
    result = {"status": "NOT_EXPECTED", "path": fact_path}
    if timing.get("status") != "PASS":
        return {**result, "reason": "SOURCE_" + str(timing.get("status", "UNKNOWN"))}
    if bundle.get("mechanical_facts_expected") is not True:
        return {**result, "reason": "LEGACY_OR_INELIGIBLE_SOURCE"}
    try:
        fact_raw = _git("show", f"{ref}:{fact_path}")
    except subprocess.CalledProcessError:
        try:
            exists = bool(_git("ls-tree", "--name-only", ref, "--", fact_path).strip())
        except subprocess.CalledProcessError:
            return {**result, "status": "UNVERIFIED", "reason": "FACTS_TREE_LOOKUP_FAILED"}
        return {**result, "status": "UNVERIFIED" if exists else "MISSING",
                "reason": "FACTS_READ_FAILED" if exists else "FACTS_NOT_PUBLISHED"}
    try:
        source_path = relative.as_posix()
        raw = _git("show", f"{ref}:{source_path}")
        facts = json.loads(fact_raw)
        source_sha = hashlib.sha256(raw).hexdigest()
        source_commit = _git("log", "-1", "--first-parent", "--format=%H", ref, "--", source_path).decode().strip()
        fact_commit = _git("log", "-1", "--first-parent", "--format=%H", ref, "--", fact_path).decode().strip()
        if not (isinstance(facts, dict)
                and facts.get("schema_version") == SCHEMA
                and facts.get("kind") == "FACTS_ONLY"
                and facts.get("source_path") == source_path
                and facts.get("source_sha256") == source_sha
                and facts.get("source_generated_at_taipei") == bundle.get("generated_at_taipei")
                and facts.get("scenario") == slot
                and facts.get("formal_sample_eligible") is False
                and facts.get("ai_original_status") == "NOT_CERTIFIED"
                and facts.get("delivery_ack") == "UNKNOWN"
                and isinstance(facts.get("markdown"), str)
                and facts["markdown"].strip()
                and source_commit and fact_commit == source_commit):
            return {**result, "status": "INVALID", "reason": "FACTS_SOURCE_MISMATCH"}
        rendered = datetime.fromisoformat(facts["rendered_at_taipei"])
        if rendered.tzinfo is None or rendered.astimezone(TW).date().isoformat() != day:
            return {**result, "status": "INVALID", "reason": "FACTS_RENDER_CLOCK_MISMATCH"}
        return {**result, "status": "PASS", "published_commit": fact_commit,
                "source_sha256": source_sha, "rendered_at_taipei": rendered.isoformat()}
    except (ValueError, TypeError, KeyError, subprocess.CalledProcessError):
        return {**result, "status": "INVALID", "reason": "FACTS_READBACK_FAILED"}
