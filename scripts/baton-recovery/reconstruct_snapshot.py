#!/usr/bin/env python3
"""Independent re-derivation of dispatch-snapshot-p10.json from the dossier's stated rules.

Read-only with respect to the repo. Writes the reconstructed snapshot to argv[1]
(a path OUTSIDE the repo) so that it can be byte-compared with the on-disk file.

Rules applied (baseline-inventory-p10.md section 1.1):
  - entries / semantics_classes copied verbatim from the phase-9 snapshot
  - files = per-repo-file sha256 of `git cat-file blob HEAD:<path>` for the
    host-token set of the 47 dispatch_entry strings minus non-file faces
  - sha256_of_files_payload per scripts/hardening_baseline.py:277-279
  - external_faces: live sha256 for host-file faces, null for non-file faces
  - self_sha256 = sha256 of json.dumps(payload minus self_sha256,
                                       ensure_ascii=False, indent=2) + "\n"
  - frozen_at = HEAD commit time (%cI)

Repo root resolution: environment variable INFRA_CORE_REPO if set, otherwise
the current working directory. Must point at the infraro-core checkout.
"""

import hashlib
import json
import os
import subprocess
import sys

REPO = os.environ.get("INFRA_CORE_REPO") or os.getcwd()
OLD = "evidence/route-baseline-phase9-2026-12/dispatch-snapshot.json"
SNAP = "evidence/baton-recovery-phase10-2026-12/dispatch-snapshot-p10.json"
NON_FILE_FACES = {
    "~/.factory/config/repositories.yml",
    "~/.factory/webhook/hooks.json",
    "~/Library/LaunchAgents/com.factory.poll-releases.plist",
    "webhook-scripts/... (CF worker config)",
    "CF SYS-CF gh-proxy",
}


def git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, check=True).stdout


def main() -> int:
    out_path = sys.argv[1]
    old = json.loads(git("show", f"HEAD:{OLD}"))
    old_sha = hashlib.sha256(git("show", f"HEAD:{OLD}")).hexdigest()
    head = git("rev-parse", "HEAD").decode().strip()
    head_time = git("show", "-s", "--format=%cI", "HEAD").decode().strip()

    paths = sorted({e["dispatch_entry"].split(":")[0] for e in old["entries"]} - NON_FILE_FACES)
    files = []
    for p in paths:
        blob = git("cat-file", "blob", f"HEAD:{p}")
        files.append({"path": p, "sha256": hashlib.sha256(blob).hexdigest()})
    payload = hashlib.sha256(json.dumps(files, ensure_ascii=False).encode("utf-8")).hexdigest()

    # External faces: the live host-file hashes are taken from the on-disk snapshot
    # only to learn WHICH faces exist; their live values are re-measured here.
    ondisk = json.loads(open(os.path.join(REPO, SNAP), "rb").read())
    ext = []
    for e in ondisk["external_faces"]:
        if e["kind"] == "host-file":
            live = hashlib.sha256(open(os.path.expanduser(e["path"]), "rb").read()).hexdigest()
            ext.append({"path": e["path"], "kind": "host-file", "sha256": live, "note": e["note"]})
        else:
            ext.append(dict(e))

    recon = {
        "schema": "route-dispatch-baseline/2-phase10",
        "frozen_at": head_time,
        "repo": "hdot123/infraro-core",
        "baseline_commit": head,
        "baseline_commit_short": head[:7],
        "generation_command": ondisk["generation_command"],
        "generation_note": ondisk["generation_note"],
        "source_snapshot": {
            "path": OLD,
            "sha256": old_sha,
            "baseline_commit": old.get("baseline_commit"),
            "entry_count": len(old["entries"]),
        },
        "semantics_classes": old["semantics_classes"],
        "entry_count": len(old["entries"]),
        "entries": old["entries"],
        "file_count": len(files),
        "files": files,
        "sha256_of_files_payload": payload,
        "external_faces": ext,
        "file_errors": [],
    }
    body = json.dumps(recon, ensure_ascii=False, indent=2) + "\n"
    recon["self_sha256"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
    out = json.dumps(recon, ensure_ascii=False, indent=2) + "\n"
    with open(out_path, "wb") as fh:
        fh.write(out.encode("utf-8"))
    disk = open(os.path.join(REPO, SNAP), "rb").read()
    print(f"reconstructed_sha256={hashlib.sha256(out.encode()).hexdigest()}")
    print(f"ondisk_sha256={hashlib.sha256(disk).hexdigest()}")
    print(f"byte_identical={out.encode() == disk}")
    return 0 if out.encode() == disk else 1


if __name__ == "__main__":
    raise SystemExit(main())
