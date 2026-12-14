# Install Project Hardware and Workflow Skills

| Field | Value |
| --- | --- |
| **Session ID** | `antigravity:b01a2cb6-fec0-4e69-8770-6a999b18373f` |
| **Agent / Model** | `antigravity` / `gemini-4-neon` |
| **Started (UTC)** | `2026-12-14T02:44:47.906433Z` |
| **Ended (UTC)** | `2026-12-14T03:28:33Z` |
| **Messages** | 18 visible (9 user, 58 total stored) |
| **Tokens** | 10,668 output / 70,109 peak context |
| **Health** | A (100) |
| **Raw Export** | [`../raw/01-install-project-hardware-and-workflow-skills.jsonl`](../raw/01-install-project-hardware-and-workflow-skills.jsonl) |

**Tool Calls:** Bash: 30, Read: 2, Task: 9, Tool: 3

---

## 1. User (ordinal 0 — 2026-12-14 02:44:47Z)

/find-skills domesticmouse/skills hardware pack

## 2. User (ordinal 16 — 2026-12-14 02:45:49Z)

/find-skills domesticmouse/skills rename-tab

## 3. User (ordinal 20 — 2026-12-14 02:45:59Z)

/find-skills  mattpocock/skills main skills

## 4. Assistant (ordinal 34 — 2026-12-14 02:47:31Z)

Found the **Domesticmouse Hardware Pack** at https://github.com/domesticmouse/skills/tree/main/packs/hardware (8 skills covering circuit design, schematic PDF extraction, SKiDL, KiCad 10 layout/silkscreen, JLCPCB PCBA, and 3U Eurorack front panels).

### Included Skills
- **`describe-schematic-pdf`** *(macOS)* — Extract a rebuild-ready Markdown circuit spec (signal flow, panel I/O, functional blocks, BOM, verified pin-to-pin netlist) from a vector schematic PDF.
- **`eurorack-brutalist-panel`** *(VectorCraft)* — Design, audit, and KiCad-integrate Matte Black, ENIG Gold, and White Silkscreen 3U Eurorack front panels.
- **`eurorack-panel`** *(KiCad 10)* — Generate mated Doepfer A-100 3U Eurorack front panels from a main PCB with offset compensation, mounting slots, SVG clearance checks, DRC, and JLCPCB Gerbers.
- **`extract-pdf-schematic`** *(macOS)* — Extract a schematic from a PDF manual page into a cropped, upright, lossless vector PDF with PNG preview.
- **`kicad-pcbnew-layout`** *(KiCad 10)* — Programmatically place, route, and `GND`-copper-pour 2-layer KiCad 10 boards from `.net` netlists via `pcbnew`.
- **`kicad-schematic-layout`** *(KiCad 10)* — Generate wired single-sheet A3 KiCad 10 schematics from a SKiDL circuit or `.net` netlist with ERC and BOM/netlist verification.
- **`kicad-silkscreen-markup`** *(KiCad 10)* — Apply collision-free Reference/Value silkscreen labels, polarity markers, fabrication notes, layout syncing, and 3D previews.
- **`skidl`** — Design circuits in Python with SKiDL to produce KiCad netlists, hierarchical subcircuits, ERC checks, schematic verification, and JLCPCB/LCSC PCBA BOMs.

### How to Install

**Skills-only (`skills.sh`):**
```bash
# All 8 skills
npx skills add domesticmouse/skills/packs/hardware

# Or a single skill
npx skills add domesticmouse/skills/packs/hardware --skill <skill-name>
```

**Antigravity Plugin (recommended for toggling the pack as a unit):**
```bash
git clone https://github.com/domesticmouse/skills.git
agy plugin install ./skills/packs/hardware
```

*(The pack README also recommends pairing it with `npx skills add aklofas/kicad-happy` for schematic, PCB, and Gerber analysis.)*

Would you like me to install the hardware pack for you now—and if so, via `npx skills add` (globally or just in this project) or as an Antigravity plugin?

## 5. User (ordinal 40 — 2026-12-14 02:48:19Z)

> install the hardware pack for you now

for the project

## 6. Assistant (ordinal 42 — 2026-12-14 02:48:26Z)

Found **`rename-tab`** in `domesticmouse/skills`:

- **What it does:** Renames the current Antigravity conversation tab to a concise summary of the conversation (triggered via `/rename-tab` or when asking to rename/title the current tab).
- **Source & installs:** `domesticmouse/skills@rename-tab` (4 installs)
- **Learn more:** https://skills.sh/domesticmouse/skills/rename-tab

**To install:**
```bash
npx skills add domesticmouse/skills@rename-tab
```

Would you like me to install `rename-tab` globally (`-g -y`) for you now?

## 7. User (ordinal 45 — 2026-12-14 02:48:40Z)

> pairing it with npx skills add aklofas/kicad-happy for schematic

for the project

## 8. Assistant (ordinal 50 — 2026-12-14 02:48:54Z)

Found **40 skills** in `mattpocock/skills` (https://github.com/mattpocock/skills, https://skills.sh/mattpocock/skills), split into **27 main ("Mattpocock Skills")** and **13 General** skills.

### Main Skills (`Mattpocock Skills`)

**Planning, Discovery & Architecture**
- **`ask-matt`** — Router that recommends which skill or flow fits your situation.
- **`setup-matt-pocock-skills`** — Configure a repo's issue tracker, triage labels, and domain doc layout (run once before other engineering skills).
- **`grill-me`** — Relentless interview to sharpen a plan or design.
- **`grilling`** — Stress-test a plan, decision, or idea.
- **`grill-with-docs`** — Relentless interview that also creates ADRs and a glossary as you go.
- **`wayfinder`** — Plan multi-session work as a shared map of decision tickets on your issue tracker.
- **`to-spec`** — Synthesize the current conversation into a spec and publish it to the issue tracker.
- **`to-tickets`** — Break a plan/spec/conversation into tracer-bullet tickets with blocking edges.
- **`to-questionnaire`** — Turn an open decision into a questionnaire for someone else to fill in.
- **`domain-modeling`** — Build/sharpen a project's domain model (`GLOSSARY.md`, ADRs).
- **`codebase-design`** — Shared vocabulary for designing deep modules and testable seams.
- **`improve-codebase-architecture`** — Scan a codebase for deepening opportunities and present an HTML report.
- **`research`** — Investigate a question against primary sources and capture findings in Markdown.
- **`prototype`** — Build a throwaway prototype to sanity-check a state model, logic, or UI.

**Implementation, Review & Maintenance**
- **`implement`** — Implement work based on a spec or set of tickets.
- **`implement-spec`** — Implement the result of `/to-spec` and `/to-tickets` in code.
- **`tdd`** — Test-driven development (red-green-refactor, integration tests).
- **`diagnosing-bugs`** — Diagnosis loop for hard bugs and performance regressions.
- **`code-review`** — Parallel two-axis review (Standards + Spec) of changes since a commit/branch/tag.
- **`pr`** — Write a PR body.
- **`triage`** — Move issues and external PRs through triage roles and write agent-ready briefs.
- **`wizard`** — Generate an interactive bash wizard for human-only steps (infra, credentials, cutovers).
- **`retro`** — Conduct a retrospective on a coding session.

**Communication, Handoff & Meta**
- **`handoff`** — Compact the current conversation into a handoff document for another agent.
- **`teach`** — Teach a new skill or concept within the workspace.
- **`wait-what`** — Re-pitch a message that didn't land.
- **`writing-for-agents`** — Guidelines for creating/editing skills, `AGENTS.md`, or `CLAUDE.md`.

*(The repo also includes 13 **General** skills: `chief-of-staff`, `claude-handoff`, `loop-me`, `perfect-docs`, `setup-ts-deep-modules`, `software-factory`, `writing-beats`, `writing-fragments`, `writing-shape`, `git-guardrails-claude-code`, `migrate-to-shoehorn`, `scaffold-exercises`, `setup-pre-commit`.)*

### How to Install
```bash
# Install specific skill(s)
npx skills add mattpocock/skills --skill grill-me --skill tdd

# Or install interactively / all skills
npx skills add mattpocock/skills
```

Would you like me to install the main skills (or a specific subset of them) for you now—and if so, globally or into this project?

## 9. User (ordinal 51 — 2026-12-14 02:49:05Z)

> install rename-tab

for the project

## 10. User (ordinal 57 — 2026-12-14 02:49:33Z)

> install the main skills

for the project

## 11. Assistant (ordinal 59 — 2026-12-14 02:49:41Z)

Installed all 8 skills from `domesticmouse/skills/packs/hardware` into [.agents/skills](file:…cer/.agents/skills):

- [describe-schematic-pdf](file:…cer/.agents/skills/describe-schematic-pdf/SKILL.md)
- [eurorack-brutalist-panel](file:…cer/.agents/skills/eurorack-brutalist-panel/SKILL.md)
- [eurorack-panel](file:…cer/.agents/skills/eurorack-panel/SKILL.md)
- [extract-pdf-schematic](file:…cer/.agents/skills/extract-pdf-schematic/SKILL.md)
- [kicad-pcbnew-layout](file:…cer/.agents/skills/kicad-pcbnew-layout/SKILL.md)
- [kicad-schematic-layout](file:…cer/.agents/skills/kicad-schematic-layout/SKILL.md)
- [kicad-silkscreen-markup](file:…cer/.agents/skills/kicad-silkscreen-markup/SKILL.md)
- [skidl](file:…cer/.agents/skills/skidl/SKILL.md)

Let me know if you also want to install `rename-tab`, any of the `mattpocock/skills` skills, or `aklofas/kicad-happy`.

## 12. Assistant (ordinal 66 — 2026-12-14 02:51:03Z)

Installed all 11 skills from `aklofas/kicad-happy` into [.agents/skills](file:…cer/.agents/skills):

- [bom](file:…cer/.agents/skills/bom/SKILL.md)
- [datasheets](file:…cer/.agents/skills/datasheets/SKILL.md)
- [digikey](file:…cer/.agents/skills/digikey/SKILL.md)
- [element14](file:…cer/.agents/skills/element14/SKILL.md)
- [emc](file:…cer/.agents/skills/emc/SKILL.md)
- [jlcpcb](file:…cer/.agents/skills/jlcpcb/SKILL.md)
- [kicad](file:…cer/.agents/skills/kicad/SKILL.md)
- [lcsc](file:…cer/.agents/skills/lcsc/SKILL.md)
- [mouser](file:…cer/.agents/skills/mouser/SKILL.md)
- [pcbway](file:…cer/.agents/skills/pcbway/SKILL.md)
- [spice](file:…cer/.agents/skills/spice/SKILL.md)

## 13. Assistant (ordinal 73 — 2026-12-14 02:52:07Z)

Installed **`rename-tab`** into [SKILL.md](file:…cer/.agents/skills/rename-tab/SKILL.md).

## 14. Assistant (ordinal 80 — 2026-12-14 02:52:58Z)

Installed all 27 main skills from `mattpocock/skills` into [.agents/skills](file:…cer/.agents/skills):

- `ask-matt`, `code-review`, `codebase-design`, `diagnosing-bugs`, `domain-modeling`, `grill-me`, `grill-with-docs`, `grilling`, `handoff`, `implement`, `implement-spec`, `improve-codebase-architecture`, `pr`, `prototype`, `research`, `retro`, `setup-matt-pocock-skills`, `tdd`, `teach`, `to-questionnaire`, `to-spec`, `to-tickets`, `triage`, `wait-what`, `wayfinder`, `wizard`, `writing-for-agents`

*(Tip: `setup-matt-pocock-skills` is designed to be run once to configure the repo's issue tracker, triage labels, and domain doc layout for the engineering skills.)*

## 15. User (ordinal 81 — 2026-12-14 02:59:25Z)

/rename-tab

## 16. Assistant (ordinal 91 — 2026-12-14 02:59:58Z)

Renamed this tab to **Install Project Hardware and Workflow Skills**.

## 17. User (ordinal 92 — 2026-12-14 03:00:37Z)

git commit

## 18. Assistant (ordinal 101 — 2026-12-14 03:00:59Z)

Committed as `824c3e1` on `main` (387 files: `.agents/`, [AGENTS.md](file:…ENTS.md), `docs/agents/`, and [skills-lock.json](file:…lock.json)).
