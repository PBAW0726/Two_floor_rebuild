"""Rebuild golden digests for the reference build.

    python checker/make_golden.py <repo>

Only run this on a build you trust; a golden file regenerated from a patched
repo silently blesses the patch.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import harness  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    repo = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..")
    module = harness.load_module(repo)
    golden = {}
    for name, scenario in harness.SCENARIOS.items():
        game, digest = harness.replay(module, repo, name)
        golden[name] = {"digest": digest, "steps": scenario["steps"],
                        "jump_every": scenario["jump_every"]}
        print("%s %s floor=%d lives=%d score=%d" % (name, digest, game.floor_index + 1,
                                                    game.lives, game.score))
    with open(os.path.join(HERE, "golden.json"), "w", encoding="utf-8") as f:
        json.dump(golden, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
