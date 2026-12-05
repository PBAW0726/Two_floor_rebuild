"""Figures for the CDT501 report: system flowchart, results bars, game shots."""

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib import image as mpimg

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE
SHOTS = os.path.join(HERE, "shots")

INK = "#1b2430"
BLUE = "#2f5d8a"
PALE = "#eef2f7"
GREY = "#6b7a8c"
WARM = "#c8732f"


def flowchart():
    fig, ax = plt.subplots(figsize=(9.0, 5.2), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 60)
    ax.axis("off")

    def box(x, y, w, h, text, face=PALE, edge=BLUE, size=8.2, weight="normal"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.5,rounding_size=1.2",
                                    linewidth=1.1, edgecolor=edge, facecolor=face))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size,
                color=INK, weight=weight, linespacing=1.45)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=11, linewidth=1.1, color=GREY))

    ax.text(2, 57, "PatchGuard v2: how one patch is judged", fontsize=12.5,
            weight="bold", color=INK)
    ax.text(2, 53.6, "no gate reads the patch author's own tests; each gate re-derives a property",
            fontsize=8, color=GREY)

    box(2, 42, 19, 8.5, "A. agent patch\n(rules.py / level.json)", face="#fdf6e8", edge=WARM)
    box(24, 42, 19, 8.5, "B. sandbox copy\n+ apply patch")
    box(46, 42, 19, 8.5, "C. loader\nimport target rules")
    box(68, 42, 30, 8.5, "D. gate runner\n16 families, 4 gates", face="#eef7f0",
        edge="#3d7a4a", weight="bold")
    for x in (21, 43, 65):
        arrow(x, 46.2, x + 2.6, 46.2)

    ax.add_patch(FancyBboxPatch((2, 13), 96, 23, boxstyle="round,pad=0.5,rounding_size=1.4",
                                linewidth=1.0, edgecolor="#b9c6d6", facecolor="#f7f9fc"))
    ax.text(3.6, 32.6, "D. the four gates and their families", fontsize=8.4,
            weight="bold", color=BLUE)
    arrow(83, 41.8, 83, 36.4)

    cols = [
        (4, "GATE 1  static",
         ["META  schema, no wall clock", "DATA  spawn, gaps, keys,", "       3-phase boss"]),
        (28, "GATE 2  replay",
         ["GOLD  trajectory digest", "DET  two runs agree", "CONS  reset and state"]),
        (52, "GATE 3  state",
         ["SPEC  score identity, lives", "TIME  fixed 1/60 s clock", "CAP  bounds   CARRY  floors"]),
        (76, "GATE 4  mechanics",
         ["CP  checkpoint respawn", "CRUMB  hold / respawn", "DOOR  gate, BOSS  stomps",
          "MOVE  SPRING  COMBO"]),
    ]
    for x, head, lines in cols:
        ax.text(x + 2, 29.4, head, fontsize=7.8, weight="bold", color=BLUE)
        for k, line in enumerate(lines):
            ax.text(x + 2, 25.6 - k * 2.9, line, fontsize=6.9, color=INK)

    ax.text(3.6, 14.8, "all gates run on a temp copy; about 0.22 s per patch, no GPU",
            fontsize=6.8, color=GREY)
    box(2, 3.2, 46, 5.6, "E. verdict: pass, or fail + first failing family",
        face="#eef7f0", edge="#3d7a4a", weight="bold", size=8)
    box(52, 3.2, 46, 5.6, "F. reason: family, measured value, expected value", size=8)
    arrow(25, 12.8, 25, 9)
    arrow(48.6, 6, 51.4, 6)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT, "fig1_flowchart.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def bars():
    data = json.load(open(os.path.join(OUT, "results.json"), encoding="utf-8"))
    order = ["B0", "B1", "B2", "B3", "Ours"]
    labels = ["B0\nno gate", "B1\nunit tests", "B2\nv1 rules", "B3\nv2 - mechanics", "Ours\nv2"]
    dev = [data["summary"][k]["recall"] * 100 for k in order]
    hold = [data["summary"][k]["heldout_recall"] * 100 for k in order]
    blind = [100 * data["summary"][k]["blind_caught"] / max(1, data["summary"][k]["blind"])
             for k in order]

    fig, ax = plt.subplots(figsize=(7.2, 3.5), dpi=300)
    width = 0.26
    xs = range(len(order))
    ax.bar([x - width for x in xs], dev, width, label="tuning set (36 faults)", color=BLUE)
    ax.bar(list(xs), hold, width, label="held out (8 faults)", color="#7fa8c9")
    ax.bar([x + width for x in xs], blind, width, label="blind (5 faults)", color=WARM)
    for x, v in zip([x - width for x in xs], dev):
        ax.text(x, v + 2, "%d" % round(v), ha="center", fontsize=7, color=INK)
    for x, v in zip(xs, hold):
        ax.text(x, v + 2, "%d" % round(v), ha="center", fontsize=7, color=INK)
    for x, v in zip([x + width for x in xs], blind):
        ax.text(x, v + 2, "%d" % round(v), ha="center", fontsize=7, color=INK)
    ax.set_xticks(list(xs))
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylabel("defects rejected (%)", fontsize=8)
    ax.set_ylim(0, 112)
    ax.tick_params(axis="y", labelsize=7)
    ax.legend(fontsize=7, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.28))
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.grid(axis="y", color="#dfe6ee", linewidth=0.6)
    ax.set_axisbelow(True)
    plt.tight_layout()
    fig.savefig(os.path.join(OUT, "fig2_results.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def montage():
    names = ["01_floor1.png", "03_crumble.png", "05_boss.png"]
    caps = ["floor 1: rooftops and a walker", "floor 1: crumble slab over a spiked pit", "floor 3: the boss guards the flag"]
    fig, axes = plt.subplots(1, 3, figsize=(9.0, 4.9), dpi=300)
    for ax, name, cap in zip(axes, names, caps):
        img = mpimg.imread(os.path.join(SHOTS, name))
        ax.imshow(img)
        ax.set_title(cap, fontsize=7.5, color=INK, pad=4)
        ax.axis("off")
    plt.tight_layout()
    fig.savefig(os.path.join(OUT, "fig3_game.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    flowchart()
    bars()
    montage()
    print("figures written")
