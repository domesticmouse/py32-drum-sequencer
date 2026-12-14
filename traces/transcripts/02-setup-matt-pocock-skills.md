# Setup Matt Pocock Skills

| Field | Value |
| --- | --- |
| **Session ID** | `antigravity:cb69deb2-58fc-4aa7-8927-abe03fa70bf4` |
| **Agent / Model** | `antigravity` / `gemini-4-neon` |
| **Started (UTC)** | `2026-12-14T02:53:34.969115Z` |
| **Ended (UTC)** | `2026-12-14T03:28:42Z` |
| **Messages** | 10 visible (4 user, 20 total stored) |
| **Tokens** | 8,777 output / 47,796 peak context |
| **Health** | A (100) |
| **Raw Export** | [`../raw/02-setup-matt-pocock-skills.jsonl`](../raw/02-setup-matt-pocock-skills.jsonl) |

**Tool Calls:** Bash: 11, Read: 4, Tool: 3, Write: 4

---

## 1. User (ordinal 0 — 2026-12-14 02:53:34Z)

/setup-matt-pocock-skills

## 2. Assistant (ordinal 5 — 2026-12-14 02:53:45Z)

### Repo findings

- **Git remote**: GitHub (`domesticmouse/py32-drum-sequencer`)
- **Agent config**: neither `CLAUDE.md` nor `AGENTS.md` exists yet
- **Prior setup / domain docs**: no `docs/agents/`, `docs/adr/`, `GLOSSARY.md`, or `.scratch/` directory
- **Triage skill**: installed (`.agents/skills/triage`), so we'll configure triage labels next
- **Domain layout**: single-context repo, so I'll default to a single root `GLOSSARY.md` + `docs/adr/`

---

### Section A: Issue tracker

The issue tracker is where skills like `to-tickets`, `triage`, and `to-spec` read and write issues. Since `origin` points to GitHub, I recommend **GitHub**.

## 3. Assistant (ordinal 14 — 2026-12-14 02:54:22Z)

Verified `domesticmouse/py32-drum-sequencer` is reachable via `gh`.

### Section B: Triage label vocabulary

The default triage labels are:
- `needs-triage`
- `needs-info`
- `ready-for-agent`
- `ready-for-human`
- `wontfix`

Do you want to keep the default triage labels? (recommended: **yes**)

## 4. User (ordinal 15 — 2026-12-14 02:55:34Z)

yes

## 5. Assistant (ordinal 16 — 2026-12-14 02:55:34Z)

Here is the draft of the files to write.

### 1. `## Agent skills` block (for `AGENTS.md` or `CLAUDE.md`)

```markdown
## Agent skills

### Issue tracker

Issues are tracked in GitHub Issues (`domesticmouse/py32-drum-sequencer`) via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role triage label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` and `docs/adr/` at the repo root). See `docs/agents/domain.md`.
```

### 2. `docs/agents/issue-tracker.md`

Standard GitHub template from [issue-tracker-github.md](file:…cer/.agents/skills/setup-matt-pocock-skills/issue-tracker-github.md):
- `gh` CLI conventions for creating, reading, listing, sub-issues, blocking dependencies, commenting, labeling, and closing
- **PRs as a request surface: no**
- Wayfinding operations (`wayfinder:map`, `wayfinder:<type>`, frontier query, claim, resolve)

### 3. `docs/agents/triage-labels.md`

```markdown
# Triage Labels

The skills speak in terms of five canonical triage roles. This file maps those roles to the actual label strings used in this repo's issue tracker.

| Label in mattpocock/skills | Label in our tracker | Meaning                                  |
| -------------------------- | -------------------- | ---------------------------------------- |
| `needs-triage`             | `needs-triage`       | Maintainer needs to evaluate this issue  |
| `needs-info`               | `needs-info`         | Waiting on reporter for more information |
| `ready-for-agent`          | `ready-for-agent`    | Fully specified, ready for an AFK agent  |
| `ready-for-human`          | `ready-for-human`    | Requires human implementation            |
| `wontfix`                  | `wontfix`            | Will not be actioned                     |

When a skill mentions a role (e.g. "apply the AFK-ready triage label"), use the corresponding label string from this table.

Edit the "Label in our tracker" column to match whatever vocabulary you actually use.
```

### 4. `docs/agents/domain.md`

Standard domain docs template from [domain.md](file:…cer/.agents/skills/setup-matt-pocock-skills/domain.md):
- Read `GLOSSARY.md` / `GLOSSARY-MAP.md` and `docs/adr/` before exploring (proceed silently if absent)
- Single-context and multi-context structure reference
- Use glossary vocabulary and flag ADR conflicts

---

Once confirmed, I will also create any of the five triage labels that don't yet exist on `domesticmouse/py32-drum-sequencer`.

Neither `AGENTS.md` nor `CLAUDE.md` exists yet — which one should I create, and would you like any edits before I write these files?

## 6. User (ordinal 17 — 2026-12-14 02:59:14Z)

yes

## 7. Assistant (ordinal 31 — 2026-12-14 03:00:02Z)

Setup is complete.

### Files written
- [AGENTS.md](file:…ENTS.md) — added `## Agent skills` section
- [docs/agents/issue-tracker.md](file:…cker.md) — GitHub Issues via `gh` CLI (PRs as a triage surface: `no`)
- [docs/agents/triage-labels.md](file:…bels.md) — default five-role triage label vocabulary
- [docs/agents/domain.md](file:…main.md) — single-context domain docs rules (`GLOSSARY.md` + `docs/adr/`)

### GitHub labels (`domesticmouse/py32-drum-sequencer`)
- Created `needs-triage`, `needs-info`, `ready-for-agent`, and `ready-for-human` (`wontfix` already existed).

You can edit any file under `docs/agents/` directly later; you only need to re-run `/setup-matt-pocock-skills` if you want to switch issue trackers or restart from scratch.

## 8. User (ordinal 32 — 2026-12-14 03:00:15Z)

git commit

## 9. Assistant (ordinal 35 — 2026-12-14 03:00:19Z)

`git status` shows both the files we just created (`AGENTS.md`, `docs/agents/`) and the untracked skills directory (`.agents/`, `skills-lock.json`).

## 10. Assistant (ordinal 41 — 2026-12-14 03:00:58Z)

Committed as `7485acd`:

- [AGENTS.md](file:…ENTS.md)
- [docs/agents/domain.md](file:…main.md)
- [docs/agents/issue-tracker.md](file:…cker.md)
- [docs/agents/triage-labels.md](file:…bels.md)

`.agents/` and `skills-lock.json` remain untracked.
