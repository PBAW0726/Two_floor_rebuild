"""Does the checker earn its keep?

Runs four acceptance policies over (a) a corpus of defect patches and (b) a set
of behaviour-preserving refactors, and reports escape rate, false-block rate and
runtime. Writes results.json + results.csv next to the report assets.

    python checker/experiment.py [--repo ..] [--assets ../report_assets]
"""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import benign  # noqa: E402
import faults  # noqa: E402
import probe  # noqa: E402

V1_FAMILIES = ["SPEC", "DATA", "GOLD", "TIME", "CONS", "CAP", "DET"]
NO_MECH_FAMILIES = ["META", "DATA", "SPEC", "TIME", "CONS", "CAP", "DET", "GOLD", "MOVE", "SPRING", "COMBO"]


def copy_repo(repo, root, name):
    dest = os.path.join(root, name)
    shutil.copytree(repo, dest)
    return dest


def apply_edit(repo, edit):
    path = os.path.join(repo, edit["file"])
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if text.count(edit["old"]) != 1:
        raise ValueError("%s: pattern count %d" % (edit["id"], text.count(edit["old"])))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace(edit["old"], edit["new"], 1))


def policy_skip(repo):
    return True, []


def policy_unit_tests(repo):
    started = time.time()
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover",
                           "-s", "tests", "-t", "."],
                          cwd=os.path.join(repo, "game"),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    ok = proc.returncode == 0
    failures = [] if ok else [{"family": "UNITTEST", "detail": "suite failed"}]
    return ok, failures


def make_policy(families):
    def policy(repo):
        result = probe.run(repo, ("A", "B"), families)
        return result["verdict"] == "pass", result["failures"]
    return policy


POLICIES = [
    {"id": "B0", "label": "no gate (merge on sight)", "fn": policy_skip},
    {"id": "B1", "label": "project unit tests (38)", "fn": policy_unit_tests},
    {"id": "B2", "label": "PatchGuard v1 rule set (7 families)", "fn": make_policy(V1_FAMILIES)},
    {"id": "B3", "label": "v2 without gate/checkpoint/boss/crumble families", "fn": make_policy(NO_MECH_FAMILIES)},
    {"id": "Ours", "label": "PatchGuard v2 (16 families)", "fn": make_policy(None)},
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=os.path.join(HERE, ".."))
    parser.add_argument("--assets", default=os.path.join(HERE, "..", "report_assets"))
    args = parser.parse_args()
    repo = os.path.abspath(args.repo)
    assets = os.path.abspath(args.assets)
    os.makedirs(assets, exist_ok=True)
    root = tempfile.mkdtemp(prefix="pg_exp_")

    cases = []
    clean = copy_repo(repo, root, "clean")
    cases.append(("clean", "clean build", clean, None))
    for f in faults.FAULTS:
        dest = copy_repo(repo, root, f["id"])
        apply_edit(dest, f)
        cases.append(("fault", f["id"], dest, f))
    for f in faults.HELDOUT:
        dest = copy_repo(repo, root, f["id"])
        apply_edit(dest, f)
        cases.append(("heldout", f["id"], dest, f))
    for f in faults.BLIND:
        dest = copy_repo(repo, root, f["id"])
        apply_edit(dest, f)
        cases.append(("blind", f["id"], dest, f))
    for b in benign.BENIGN:
        dest = copy_repo(repo, root, b["id"])
        apply_edit(dest, b)
        cases.append(("benign", b["id"], dest, b))

    rows = []
    for policy in POLICIES:
        for kind, name, path, meta in cases:
            started = time.time()
            try:
                passed, failures = policy["fn"](path)
                error = ""
            except Exception as exc:
                passed, failures, error = False, [], repr(exc)
            rows.append({
                "policy": policy["id"], "case": name, "kind": kind,
                "passed": passed, "failures": failures,
                "ms": int((time.time() - started) * 1000),
                "why": (meta or {}).get("why", ""), "error": error,
            })

    summary = {}
    for policy in POLICIES:
        own = [r for r in rows if r["policy"] == policy["id"]]
        fault_rows = [r for r in own if r["kind"] == "fault"]
        hold_rows = [r for r in own if r["kind"] == "heldout"]
        blind_rows = [r for r in own if r["kind"] == "blind"]
        benign_rows = [r for r in own if r["kind"] == "benign"]
        caught = [r for r in fault_rows if not r["passed"]]
        blocked_clean = any(not r["passed"] for r in own if r["kind"] == "clean")
        summary[policy["id"]] = {
            "label": policy["label"],
            "faults": len(fault_rows),
            "caught": len(caught),
            "escaped": len(fault_rows) - len(caught),
            "recall": round(len(caught) / max(1, len(fault_rows)), 3),
            "false_blocks": sum(1 for r in benign_rows if not r["passed"]),
            "benign": len(benign_rows),
            "clean_ok": not blocked_clean,
            "mean_ms": int(sum(r["ms"] for r in own) / max(1, len(own))),
            "heldout": len(hold_rows),
            "heldout_caught": sum(1 for r in hold_rows if not r["passed"]),
            "heldout_recall": round(sum(1 for r in hold_rows if not r["passed"])
                                    / max(1, len(hold_rows)), 3),
            "blind": len(blind_rows),
            "blind_caught": sum(1 for r in blind_rows if not r["passed"]),
        }

    hidden = {f["id"] for f in faults.FAULTS if f.get("hidden")}
    detail = {}
    for r in rows:
        if r["kind"] != "fault":
            continue
        detail.setdefault(r["case"], {})[r["policy"]] = "pass" if r["passed"] else "fail"
    hidden_recall = {}
    for pid in ["B1", "B2", "B3", "Ours"]:
        caught = [k for k, v in detail.items() if k in hidden and v.get(pid) == "fail"]
        hidden_recall[pid] = "%d/%d" % (len(caught), len(hidden))

    out = {"summary": summary, "hidden_recall": hidden_recall,
           "rows": rows, "detail": detail}
    with open(os.path.join(assets, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    with open(os.path.join(assets, "results.csv"), "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["policy", "case", "kind", "passed", "ms", "why"])
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r[k] for k in writer.fieldnames})
    print(json.dumps(summary, indent=2))
    print("hidden faults caught:", hidden_recall)
    shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
