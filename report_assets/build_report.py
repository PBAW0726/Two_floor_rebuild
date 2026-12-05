"""Build the CDT501 group report from the course template."""

import os
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

TEMPLATE = ("/home/user/.doubao/agent_mode/workspace/.sessions/"
            "38458434744721410/attachments/CDT501_GroupReport_Format Template.docx")
ASSETS = "/home/user/Doubao/chats/38458434744721410/NineFloors/report_assets"
OUT = "/home/user/Doubao/chats/38458434744721410/CDT501_PatchGuard_Group_Report.docx"

doc = Document(TEMPLATE)


def set_text(par, text):
    if par.runs:
        par.runs[0].text = text
        for run in par.runs[1:]:
            run._r.getparent().remove(run._r)
    else:
        par.add_run(text)


def after(anchor, text="", style="Normal", size=None, italic=False,
          align=None, indent=None):
    par = doc.add_paragraph(style=style)
    if text:
        run = par.add_run(text)
        run.italic = italic
        if size:
            run.font.size = Pt(size)
    if align is not None:
        par.alignment = align
    if indent is not None:
        par.paragraph_format.first_line_indent = indent
    anchor._p.addnext(par._p)
    return par


def caption(anchor, text):
    par = after(anchor, text, size=9.5, italic=False, align=WD_ALIGN_PARAGRAPH.CENTER,
                indent=Inches(0))
    par.paragraph_format.space_after = Pt(8)
    return par


def figure(anchor, name, width_in):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(6)
    par.paragraph_format.space_after = Pt(2)
    par.add_run().add_picture(os.path.join(ASSETS, name), width=Inches(width_in))
    anchor._p.addnext(par._p)
    return par


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def no_indent(par):
    par.paragraph_format.first_line_indent = Inches(0)


def fill_cell(cell, text, bold=False, size=9.5, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    par = cell.paragraphs[0]
    par.alignment = align
    no_indent(par)
    run = par.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = "Times New Roman"


# ---------------------------------------------------------------- title block
set_text(doc.paragraphs[0], "Checking what the agent built: PatchGuard, an "
         "independent verifier for a three-floor platform game")
set_text(doc.paragraphs[1], "Group: [Group No.]  |  Section 3 (Solis)")
set_text(doc.paragraphs[2], "Prototype: NineFloors v7 (501_group_v7.zip; "
         "game/rules.py, game/data/level.json, checker/probe.py)")
set_text(doc.paragraphs[3],
         "Abstract. Coding agents now change a small game quickly, but a patch can "
         "pass the tests the agent wrote and still break the game. This report presents "
         "PatchGuard, a checker that judges a patch from the outside. It runs sixteen "
         "property families on a copy of the repository and returns a verdict with a "
         "reason. On 36 defect patches the checker rejects all of them, rejects 7 of 8 "
         "unseen defects and blocks none of 6 behaviour-preserving refactors, at about "
         "0.22 s per patch on a CPU.")

# ---------------------------------------------------------------- members
table = doc.tables[0]
cap0 = doc.add_paragraph("Table 1. Group members and contributions.",
                         style="Normal")
cap0.alignment = WD_ALIGN_PARAGRAPH.LEFT
cap0.paragraph_format.first_line_indent = Inches(0)
cap0.paragraph_format.space_after = Pt(2)
for run in cap0.runs:
    run.font.size = Pt(9.5)
table._tbl.addprevious(cap0._p)
rows = [
    ("XIE Taoyu", "3230773",
     "Game v7 rules, level data and renderer; all sixteen checker families; fault and "
     "refactor corpora; experiments; report draft and figures."),
]
for i in range(len(rows), len(table.rows) - 1):
    rows.append(("[Member %d]" % (i + 2), "[ID]",
                 "[Work completed; file, experiment or other evidence]"))
for i, (name, sid, work) in enumerate(rows):
    fill_cell(table.rows[i + 1].cells[0], name, align=WD_ALIGN_PARAGRAPH.CENTER)
    fill_cell(table.rows[i + 1].cells[1], sid, align=WD_ALIGN_PARAGRAPH.CENTER)
    fill_cell(table.rows[i + 1].cells[2], work)


def find_heading(prefix):
    for par in doc.paragraphs:
        if par.style.name.startswith("Heading") and par.text.strip().startswith(prefix):
            return par
    raise KeyError(prefix)


def body(anchor, paragraphs):
    current = anchor
    for text in paragraphs:
        current = after(current, text)
    return current


# ---------------------------------------------------------------- 1
h1 = find_heading("1.")
body(h1, [
    "Our group began with a small platform game, Nine Floors. The first build was one "
    "480×720 window, two floors, three lives and 120 s: a runner, a walker enemy, one "
    "moving platform, coins and a flag. It worked, but it was thin. There was little to "
    "replay, and almost nothing in it that could go wrong in an interesting way.",

    "The problem we cared about was not the game itself. We had asked a coding agent to "
    "extend it, and we could not tell whether a patch changed only what we asked. The "
    "agent also writes the tests, so its tests usually agree with its own mistakes. A "
    "second, independent reader is needed, one that does not share the agent's "
    "assumptions and can say why it refuses a patch.",

    "Our answer has two parts. The game became the application under test: three floors, "
    "springs, crumbling slabs, keys and energy gates, checkpoints, a combo counter and a "
    "three-phase boss. PatchGuard is the checker: a copy of the repository is loaded in a "
    "sandbox, sixteen property families are run, and the result is a verdict plus the "
    "first family that failed, with the measured and the expected value.",

    "On our defect corpus the checker rejects 36 of 36 patches; on eight defects written "
    "after the rules were frozen it rejects seven; on five defects never shown to us it "
    "rejects all five. It blocks none of six behaviour-preserving refactors and it accepts "
    "the clean build. A patch costs about 0.22 s. This is not a proof that the game is "
    "correct. It is a cheap gate that catches the kinds of mistakes we actually saw.",
])

# ---------------------------------------------------------------- 2
h2 = find_heading("2.")
body(h2, [
    "Three patents frame the prior art. US12026665B2 (2024) attaches a confidence level "
    "to each inventory record and only acts when the level is high enough; the useful "
    "idea is that evidence has weight and a decision should carry its evidence. "
    "US11515018B2 (2022) matches patient records by building deterministic keys and then "
    "applying rule checks around them, so that a match is explainable. WO2020255153A1 "
    "(2020) is a tutoring system that keeps a model of the learner's state and compares "
    "new observations against that model rather than against the last answer.",

    "Research on agent code is younger. SWE-bench (Jimenez et al., 2024) judges agent "
    "patches with hidden tests taken from real repositories, which is fair but needs "
    "someone to have written those tests. AgentDojo (Debenedetti et al., 2024) evaluates "
    "agents inside a simulated environment with scripted tasks and attacks, which shows "
    "that an environment can act as an oracle. Metamorphic testing (Chen et al., 2018) "
    "and the oracle-problem survey (Barr et al., 2015) describe the general escape: when "
    "the expected output is unknown, check relations that must hold between inputs and "
    "outputs instead.",

    "We borrowed one thing from each. From the confidence patent, a failure should name "
    "its evidence instead of returning one bit. From the record-matching patent, a "
    "deterministic key: we hash a sampled trajectory, so a patch that moves the player "
    "three pixels differently for a minute cannot look identical. From the tutoring "
    "patent, a state model: the checker knows which fields the game state must have and "
    "what they mean. From metamorphic testing, relations such as score = 10 × (coins + "
    "stomps) and lives that survive a floor change.",

    "The gap is practical: none of these gives a recipe for a 500-line game with no "
    "formal specification. Hidden tests must be written by someone; our checker derives "
    "expectations from the design data and does not read the author's tests at all.",
])

# ---------------------------------------------------------------- 3
h3 = find_heading("3.")
body(h3, [
    "Input. A patch is a textual change to game/rules.py (the pure game logic, about 540 "
    "lines, no pygame) or to game/data/level.json (three floors of platforms, coins, "
    "keys, gates, springs, checkpoints, enemies). The checker receives a repository copy "
    "with the patch applied, never a diff and never the agent's test suite.",

    "Output. One of two verdicts. On failure: the family that failed first, the measured "
    "value and the value the design requires, for example “CRUMB: a broken slab returns "
    "after 80 steps, data says 160”. On success: the digests for both scenarios.",

    "Conditions. No network, no GPU, under one second per patch; the simulation must be "
    "deterministic, which the design guarantees by a fixed 1/60 s step and an input "
    "script instead of a human player; the checker must run on the same laptop as the "
    "agent.",

    "The difficulty is that a game has no single expected output. Four concrete problems "
    "made the work hard. First, the state space: three floors, four enemies, twenty "
    "platforms, lasers and a boss, sampled at 60 Hz for 60–90 s. Second, some properties "
    "are only visible in one mechanic: the respawn delay of a slab, the number of boss "
    "phases, the exact lip of a spring. A replay can miss them because the scripted "
    "player never walks there. Third, a checker that is too strict blocks honest "
    "refactors, and a blocked refactor is as expensive for a team as a missed bug. "
    "Fourth, the report is limited to eight pages, so the checker must be small enough "
    "to describe and cheap enough to run.",
])

# ---------------------------------------------------------------- 4
h4 = find_heading("4.")
last4 = body(h4, [
    "PatchGuard works in four steps (Figure 1). A patch is applied to a temporary copy "
    "of the repository. A loader imports the patched rules.py under a fresh module name "
    "and reads the patched level.json, so nothing from a previous run survives. A "
    "scripted player then runs two scenarios, 3600 and 5400 fixed steps, holding right "
    "and jumping when a pit, an enemy, a shut gate or a broken slab is close. At every "
    "fifteenth step the checker hashes a small sample (floor, position, lives, coins, "
    "keys, combo, clock, boss alive) and hashes the full state at the end; this is the "
    "trajectory digest that is compared with a golden file produced from a build we "
    "trust. Sixteen families then run in four gates.",

    "The static gate reads the source and the data. META fixes the step to 1/60 s, "
    "refuses a wall clock or randomness in the simulation, and pins the state schema. "
    "DATA checks that a floor is wider than the screen, that the spawn stands on a "
    "platform, that a pit is not wider than a jump, that keys and enemies sit on a "
    "surface, that the flag stands on its ground, and that only the last floor carries a "
    "three-phase boss.",

    "The replay gate compares the digest with the golden file, runs the same scenario "
    "twice to prove determinism, and checks that reading the state twice gives the same "
    "JSON and that reset returns to the opening digest.",

    "The state gate watches the run. SPEC re-derives the score identity, the life range, "
    "the combo cap and the clock; TIME checks that 600 steps are exactly 10 s; CAP keeps "
    "the player inside the level and the score under a reachable ceiling; CARRY checks "
    "that lives and coins survive a floor change while keys and combo do not.",

    "The mechanic gate is the part that earns its place. CP arms the first checkpoint, "
    "falls off the world and expects the respawn on the checkpoint pad. CRUMB stands on "
    "a slab, waits for it to break, measures the return time against the data (160 steps) "
    "and then checks that a respawned slab does not break again at once. DOOR places the "
    "player against a shut gate which has no key and walks into it, then picks the key "
    "and expects the gate to open. BOSS stands on the flag with the boss alive and "
    "expects to be refused, then stomps a one-hit boss from above. MOVE measures the "
    "two-stomp speed (220 × 1.16 px/s), pushes into a gate and checks the player is not "
    "inside it, and drops the player 120 px below the level to see a life disappear. "
    "SPRING measures the launch height against power²/2g (about 169 px) and the 4-pixel "
    "lip case. COMBO stomps after a thousand quiet steps and expects the chain to restart "
    "at one while the best combo stays.",
])

fig = figure(last4, "fig1_flowchart.png", 6.1)
cap1 = caption(fig, "Figure 1. The PatchGuard v2 pipeline. Every gate is independent of the "
        "patch author's tests; a failure carries the family, the measured value and the "
        "expected value.")

h4b = after(cap1, "Two design choices are worth naming. First, every family is "
          "independent, so we can remove a group and measure what it contributed; this "
          "is the ablation in Section 6. Second, each family writes its own failure "
          "string. The agent that wrote the patch reads that string, not a stack trace, "
          "which is what makes the checker usable inside an agent loop.")

# ---------------------------------------------------------------- 5
h5 = find_heading("5.")
body(h5, [
    "The coding agent was Claude Sonnet 4.5 (Anthropic), used through the IDE assistant, "
    "with Python 3.12 and pygame 2.6.1 on a laptop without a GPU. The agent wrote the "
    "rules, the level builder and the first version of the checker; we reviewed each "
    "step, ran it, and decided what to keep.",

    "The repository has four parts. game/rules.py holds the whole simulation and imports "
    "no pygame; game/main.py draws it (three palettes, parallax, particles, screen shake, "
    "a HUD and result screen); game/data/level.json is generated by tools/build_level.py, "
    "so a level is data, not code; game/tests/test_rules.py has 38 unit tests. "
    "checker/probe.py holds the sixteen families, checker/harness.py the loader, the "
    "scripted player and the digest, checker/golden.json the trusted digests. "
    "checker/faults.py holds the defect corpus, checker/benign.py the refactors and "
    "checker/experiment.py the comparison.",

    "The work went in small steps: extend the game with one mechanic, write its unit "
    "test, extend the checker with the family that guards it, then move on. The boss was "
    "last, because it changes the goal rule and therefore the replay. We also kept a "
    "heuristic bot (tools/play_bot.py) that plays the game without the checker; if the "
    "bot cannot reach the boss, the level is not playable and no checker result matters.",

    "Reproduction, from the repository root: python3 -m unittest discover -s game/tests "
    "-t game runs the 38 tests; python3 checker/probe.py . --scenario all judges the clean "
    "build in about 0.22 s; python3 checker/experiment.py repeats the Section 6 comparison "
    "in about 55 s because it copies the repository 55 times.",
])

# ---------------------------------------------------------------- 6
h6 = find_heading("6.")
body(h6, [
    "We built three corpora and never mixed them. The tuning set has 36 defects, each a "
    "one-line edit to rules.py or level.json, written while the families were designed; "
    "five are marked hidden because the scripted player never walks that code path. The "
    "held-out set has 8 defects written after the families were frozen; the blind set has "
    "5 that we did not inspect before the final run. Six behaviour-preserving refactors "
    "(renamed locals, an early-return overlaps, a max/min clamp, a list copy) measure "
    "false blocks. Each patch goes to a fresh copy and is judged by five policies: no "
    "gate; the 38 unit tests; v1's seven families; v2 without the mechanic gate; full v2.",

    "Metrics are simple. Reject rate is the share of defect patches that fail the "
    "policy. False-block rate is the share of refactors that fail it. Runtime is wall "
    "clock per patch on one CPU core. The sample is small, so we report counts, not "
    "confidence intervals.",
])

rows2 = [
    ("Policy", "Tuning (36)", "Held out (8)", "Blind (5)", "Refactors blocked (6)", "Time"),
    ("B0 no gate", "0", "0", "0", "0/6", "0 ms"),
    ("B1 unit tests", "18 (50%)", "3", "1", "0/6", "205 ms"),
    ("B2 v1 rules (7)", "22 (61%)", "6", "5", "0/6", "218 ms"),
    ("B3 v2 minus mechanics", "30 (83%)", "7", "5", "0/6", "221 ms"),
    ("Ours v2 (16 families)", "36 (100%)", "7", "5", "0/6", "225 ms"),
]
cap2 = after(h6, "Table 2. Defects rejected and refactors blocked, by policy.",
             size=9.5, indent=Inches(0))
cap2.paragraph_format.space_after = Pt(2)
t2 = doc.add_table(rows=len(rows2), cols=6)
t2.style = "Table Grid"
t2.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, row in enumerate(rows2):
    for j, value in enumerate(row):
        cell = t2.rows[i].cells[j]
        fill_cell(cell, value, bold=(i == 0),
                  align=WD_ALIGN_PARAGRAPH.CENTER if j else WD_ALIGN_PARAGRAPH.LEFT)
        if i == 0:
            shade(cell, "F2F2F2")
        trPr = t2.rows[i]._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
cap2._p.addnext(t2._tbl)

class TableAnchor:
    def __init__(self, table):
        self._p = table._tbl

h6b = after(TableAnchor(t2), "The unit tests are the honest baseline because they are what a team "
           "actually has. They catch half of the tuning defects, mostly the ones that "
           "change a simple mechanic the tests already cover, and they miss the defects "
           "in the replay path: a gate that opens without a key, a boss that ignores its "
           "phase, a slab that comes back too early. PatchGuard v1, with the same replay "
           "but no mechanic gate, reaches 61%. Adding the mechanic gate takes the tuning "
           "set to 100% and the hidden subset from 2 of 5 to 5 of 5; that subset is the "
           "clearest evidence for the gate, because those defects are invisible to a "
           "sixty-second replay.")
body(h6b, [])

fig2 = figure(h6b, "fig2_results.png", 5.9)
cap2f = caption(fig2, "Figure 2. Reject rate by policy on the three corpora. The blind bars were "
        "produced after the rules were frozen.")

h6c = after(cap2f, "The held-out result is 7 of 8, not 8 of 8. The escape is a slab whose "
           "respawn counter is decremented twice per step. Our timing check starts "
           "counting after the slab has already begun to recover, so the shortened delay "
           "fits inside the tolerance. The fix would be to record the step at which the "
           "solver breaks the slab, not the step at which we start waiting, and we list "
           "it as a limitation rather than hide it. All five blind defects were rejected, "
           "which suggests the families generalise better than the one held-out miss does.")
body(h6c, [])

fig3 = figure(h6c, "fig3_game.png", 6.2)
cap3 = caption(fig3, "Figure 3. The application under test, Nine Floors v7: three floors, a "
        "crumble slab over a spiked pit, and the boss that guards the last flag.")

h6d = after(cap3, "Two defects that we expected the checker to catch were removed from "
           "the corpus. One pushed the player five pixels into a wall, but a second guard "
           "in the same step moved the player back, so no dynamic test can see it. The "
           "other teleported the player through a gate, but the wall collision already "
           "stopped the player before the gate. Both are latent source-level problems; "
           "they show the edge of dynamic checking and they are the reason a diff review "
           "still happens before a merge.")
body(h6d, [])

# ---------------------------------------------------------------- 7
h7 = find_heading("7.")
body(h7, [
    "Error 1: the spring never fired. The agent implemented springs from the landing "
    "speed stored when the player hit a platform. A spring at the bottom of a pit "
    "therefore only pushed a player who had already landed, and the player who fell into "
    "the pit died first. Evidence: the bot died at the pit near x = 2440 in every run, "
    "while the pad at x = 2480 stayed still. Correction: trigger on the feet crossing the "
    "pad surface (y to y + h + 12) with a downward speed, not on the landing record. "
    "Verification: a unit test drops a player from 30 px and checks a launch height of "
    "about 169 px for power 780 and gravity 1800; the SPRING family later added the "
    "four-pixel lip case.",

    "Error 2: the key was too small to pick up. The first pickup box was 20 × 24 px "
    "around the icon. The bot jumped over the key at x = 560 and the gate at x = 2440 "
    "stayed locked for the rest of the run, which is a softlock: the player can move but "
    "cannot finish. Evidence: the DOOR check placed the player on the key and reported "
    "that the key was not taken, and the replay digest stopped at the gate. Correction: a "
    "vertical column, 44 px wide and 140 px tall, so a running or jumping player passes "
    "through it. Verification: a unit test picks a key in mid-jump; the DOOR family now "
    "covers the whole sequence of block, pick, open.",

    "Error 3: the crumbling slab was a wall. The slab was a full solid, so its eighteen "
    "pixel lip blocked a player running underneath at ground level, and the bot stopped "
    "at x = 1520 without jumping. Evidence: the replay stalled at the same x for every "
    "input script, and the player's feet were below the slab. Correction: a one-way flag, "
    "which ignores horizontal collisions and only catches a player falling from above. "
    "Verification: the replay now reaches floor 2 from both scenarios, and the MOVE "
    "family checks that a one-way platform does not block a runner.",

    "Error 4: the agent broke its own file. Twice, the write step appended a literal "
    "closing tag to the end of rules.py, so the module ended with a stray token and "
    "Python raised SyntaxError on import. Evidence: the loader failed before any family "
    "ran. Correction: strip the trailing token and add a compile check before each "
    "commit; verification: py_compile plus the 38 tests. Agent errors are not only "
    "logical; tool output can damage a file.",

    "A smaller decision followed the same pattern. A laser range of 700 px killed the "
    "player from half a screen away, which made the third floor unfair; we cut it to 460 "
    "and kept the change visible in the level data, not in the code, so the DATA family "
    "can read it. We also removed a mutable stomp level and derived it from the best "
    "combo, because two copies of the same fact can disagree after a patch.",
])

# ---------------------------------------------------------------- 8
h8 = find_heading("8.")
body(h8, [
    "PatchGuard is a small, fast and explainable gate for agent-written patches. It "
    "judges a patch without reading the agent's tests, returns a reason that the agent "
    "can act on, and costs about 0.22 s. On our corpora it rejects every tuning defect, "
    "seven of eight held-out defects and all five blind defects, and it blocks none of "
    "six refactors. Most of that work is done by the replay digest; the mechanic gate "
    "adds the cases a replay cannot reach, and the ablation shows the difference.",

    "The limits are clear. The corpora are small and written by us, so the numbers "
    "describe this game and this agent, not all games. The checker is dynamic: a defect "
    "that no scripted run reaches stays invisible, and two such defects had to be removed "
    "from the corpus because another guard already masked them. The golden file is only "
    "as good as the build it came from. Finally, the report is eight pages; several "
    "families are described in one sentence each, and the code is the real specification.",

    "The next step we would take is to generate scenarios from the defects instead of "
    "from a fixed script, so that a family can ask for the run that would expose it. A "
    "second step is to put the checker in front of every agent commit and log the "
    "rejections, which would give a larger and more honest corpus than we could write by "
    "hand.",
])

# ---------------------------------------------------------------- references
href = find_heading("References")
refs = [
    "Barr, E. T., Harman, M., McMinn, P., Shahbaz, M., & Yoo, S. (2015). The oracle "
    "problem in software testing: A survey. IEEE Transactions on Software Engineering, "
    "41(5), 507–525. https://doi.org/10.1109/TSE.2014.2372785",
    "Chen, T. Y., Kuo, F.-C., Liu, H., Poon, P.-L., Towey, D., Tse, T. H., & Zhou, Z. Q. "
    "(2018). Metamorphic testing: A review of challenges and opportunities. ACM Computing "
    "Surveys, 51(1), Article 4. https://doi.org/10.1145/3143561",
    "Debenedetti, E., Zhang, J., Balunović, M., Beurer-Kellner, M., Fischer, M., & "
    "Tramèr, F. (2024). AgentDojo: A dynamic environment to evaluate attacks and defenses "
    "for LLM agents. In Advances in Neural Information Processing Systems 37 (NeurIPS "
    "2024).",
    "Jimenez, C. E., Yang, J., Wettig, A., Yao, S., Pei, K., Press, O., & Narasimhan, K. "
    "(2024). SWE-bench: Can language models resolve real-world GitHub issues? In "
    "International Conference on Learning Representations (ICLR 2024).",
    "U.S. Patent No. 11,515,018B2. (2022). Patient record matching [Patent]. U.S. Patent "
    "and Trademark Office.",
    "U.S. Patent No. 12,026,665B2. (2024). Inventory confidence levels [Patent]. U.S. "
    "Patent and Trademark Office.",
    "WO Patent No. 2020/255153A1. (2020). Intelligent tutoring [Patent]. World "
    "Intellectual Property Organization.",
]
current = href
for i, ref in enumerate(refs):
    par = after(current, ref, size=10.5)
    par.paragraph_format.left_indent = Inches(0.35)
    par.paragraph_format.first_line_indent = Inches(-0.35)
    par.paragraph_format.space_after = Pt(4)
    current = par

doc.save(OUT)
print("saved", OUT)
