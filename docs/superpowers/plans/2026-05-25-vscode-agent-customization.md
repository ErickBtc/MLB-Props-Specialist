# VS Code Agent Customization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Configure VS Code Copilot with separate development and daily-operations agents for MLB Props Specialist, backed by accurate shared instructions and a loadable workflow skill.

**Architecture:** Keep stable repository constraints in always-on instructions, keep Python implementation guidance in file-scoped instructions, and put role-specific behavior into two custom agents. Reuse one operations skill for the stateful daily workflow so commands and safety gates have one maintained source.

**Tech Stack:** VS Code Copilot custom instructions, custom agents, Agent Skills Markdown/YAML frontmatter, Python repository commands.

---

### Task 1: Correct Shared Instructions

**Files:**
- Modify: `.github/copilot-instructions.md`
- Modify: `.github/instructions/src-code.instructions.md`

- [ ] **Step 1: Replace global instructions with repository-wide facts and safety rules**

Write `.github/copilot-instructions.md` as a concise always-on instructions file. It must state that:

```markdown
- Run project Python commands through `.venv/bin/python` and tests through `.venv/bin/pytest`.
- Bovada is the official source for available betting lines and odds; do not fabricate operational data.
- Treat `props_tracker.csv`, `outputs/`, `reports/`, and `data/` as operational artifacts and write to them only when the requested workflow requires it.
- Use `config.json` for active stakes, caps, and freshness settings.
```

It must not claim to be a selected agent and must not contain an absolute workspace path.

- [ ] **Step 2: Replace Python-scoped instructions with codebase-accurate guidance**

Write `.github/instructions/src-code.instructions.md` with YAML `applyTo: "src/**/*.py"` and instructions that identify these modules and contracts:

```markdown
- `src/models.py` defines `PropCandidate`, `SourceRecord`, and tracker columns.
- `src/pipeline.py` builds candidates and applies pitcher/batter guardrails and exposure caps.
- `src/main.py` runs fetch, report generation, optional tracker append, and candidate snapshots.
- Project dependencies in `requirements.txt` include `pandas`, `requests`, `python-dateutil`, and `pytest`.
- Run focused `.venv/bin/pytest tests/test_<area>.py` after a local change and `.venv/bin/pytest` for shared pipeline behavior.
```

- [ ] **Step 3: Check shared instruction content**

Run:

```bash
rg -n "/Users/|src/models/|No imports:|NO tiene dependencias|pandas" .github/copilot-instructions.md .github/instructions/src-code.instructions.md
```

Expected: no obsolete absolute path or false `pandas` prohibition; `pandas` may occur only as an allowed dependency statement.

### Task 2: Add Role-Specific Agents

**Files:**
- Create: `.github/agents/mlb-developer.agent.md`
- Create: `.github/agents/mlb-daily-operator.agent.md`

- [ ] **Step 1: Add the development agent**

Create an `.agent.md` file with valid frontmatter:

```yaml
---
name: MLB Developer
description: Implement, debug, and verify the MLB Props Specialist Python codebase without performing live slate operations by default.
argument-hint: Describe the code change, bug, or test task.
---
```

Its body must direct the agent to inspect existing implementation and tests, use `.venv/bin/pytest`, read methodology documents before changing model behavior, and avoid live fetches or `props_tracker.csv` writes unless explicitly requested.

- [ ] **Step 2: Add the daily operator agent**

Create an `.agent.md` file with valid frontmatter:

```yaml
---
name: MLB Daily Operator
description: Run and interpret the daily Bovada slate workflow with explicit dates and guarded tracker updates.
argument-hint: Provide a slate date in YYYY-MM-DD and the operation to run.
---
```

Its body must direct the agent to read `config.json`, fetch current data before slate recommendations, confirm before adding `--append-tracker`, run grade/review only at the appropriate post-game stage, and hand code defects to `MLB Developer`.

- [ ] **Step 3: Confirm both agent files are discoverable paths**

Run:

```bash
find .github/agents -maxdepth 1 -name '*.agent.md' -print | sort
```

Expected:

```text
.github/agents/mlb-daily-operator.agent.md
.github/agents/mlb-developer.agent.md
```

### Task 3: Repair The Daily Workflow Skill

**Files:**
- Modify: `.github/skills/daily-workflow/SKILL.md`

- [ ] **Step 1: Align the skill identifier and workflow commands**

Replace the skill frontmatter and content so it begins with:

```yaml
---
name: daily-workflow
description: Run the MLB Props Specialist daily slate workflow for an explicit date, including fetch/report, optional confirmed tracker append, post-game grade, and daily review.
argument-hint: "--date YYYY-MM-DD [fetch|track|grade|review]"
---
```

Include these operational commands and constraints:

```bash
.venv/bin/python src/main.py --date YYYY-MM-DD --fetch --book bovada
.venv/bin/python src/main.py --date YYYY-MM-DD --fetch --book bovada --append-tracker
.venv/bin/python src/grade.py --date YYYY-MM-DD --auto
.venv/bin/python src/review.py --daily YYYY-MM-DD
```

The tracker command requires confirmation before execution. Grade and review occur only after games are final or when the user explicitly requests a result check.

- [ ] **Step 2: Validate the skill folder-name contract**

Run:

```bash
rg -n "^name: daily-workflow$|^name:" .github/skills/daily-workflow/SKILL.md
```

Expected: the only `name` header value is `daily-workflow`, matching the `daily-workflow` directory.

### Task 4: Verify And Commit The Customization

**Files:**
- Verify: `.github/copilot-instructions.md`
- Verify: `.github/instructions/src-code.instructions.md`
- Verify: `.github/agents/mlb-developer.agent.md`
- Verify: `.github/agents/mlb-daily-operator.agent.md`
- Verify: `.github/skills/daily-workflow/SKILL.md`

- [ ] **Step 1: Stage only the intended customization scope**

Run:

```bash
git add docs/superpowers/plans/2026-05-25-vscode-agent-customization.md .github/copilot-instructions.md .github/instructions/src-code.instructions.md .github/agents/mlb-developer.agent.md .github/agents/mlb-daily-operator.agent.md .github/skills/daily-workflow/SKILL.md
```

Expected: the staged set contains the plan plus the five customization files, and does not contain `props_tracker.csv`.

- [ ] **Step 2: Validate Markdown changes and prohibited content**

Run:

```bash
git diff --cached --check
rg -n "/Users/|src/models/|No imports:|NO tiene dependencias externas|never PRIME|Nunca PRIME" .github
git diff --cached --name-only
```

Expected: `git diff --cached --check` exits successfully; the prohibited-content search returns no matches; the staged changed-file list contains only the plan and five customization files.

- [ ] **Step 3: Confirm operational data was not staged or overwritten**

Run:

```bash
git status --short
```

Expected: the preexisting `props_tracker.csv` modification remains unstaged and separate from staged customization changes.

- [ ] **Step 4: Commit the customization files and this plan**

Run:

```bash
git commit -m "feat: configure VS Code MLB agents"
```

Expected: a commit containing the plan and five customization files; `props_tracker.csv` remains uncommitted.

- [ ] **Step 5: Perform the VS Code UI discovery check**

In VS Code, run `Chat: Open Customizations` and confirm `MLB Developer`, `MLB Daily Operator`, the instruction files, and `daily-workflow` are shown. Open the Chat diagnostics view and confirm no loading errors; this final discovery check requires the active VS Code UI.
