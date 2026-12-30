---
name: seams-init
description: Set up the seams framework in a new or existing project in two stages, the agent layer (constitution, skills, reference docs) and the gates (decision files, stack profile, tool configs, test tooling, CI). Use when the user asks to add, install, adopt or initialize seams in a project, to install the gates once a brief or a migration plan is approved, or to choose the foundations (stack, hosting, libraries, outside services) of a new project.
---

# Init

**Purpose:** install seams into a target project.
**Input:** the target project, the path to the seams repository, and for stage 2 a stack profile (for example `stacks/typescript`).
**Output:** stage 1, the agent layer; stage 2, the human decision files, test tooling and gates, adapted to the stack and to the approved brief or, in an existing application, migration plan.
**Never:** overwrite an existing file without showing the difference and asking. In an existing application, never move or change application code.

## Which stages, in which order

| Project | Order |
|---|---|
| New (greenfield) | Stage 1 → `seams-brief` → the human approves the brief → stage 2: the foundations, the human approves them, the gates → first use case with `seams-specify` |
| Existing (brownfield) | Stage 1 → `seams-assess` → the human approves the plan → stage 2 → first slice with `seams-migrate` |

In an existing application, the gate configs depend on what the assessment finds (how the framework maps onto the module tree, which gates legacy code can meet, what test tooling is missing), so stage 2 waits for the approved plan. Stage 1 needs no decisions and makes the skills available, so `seams-assess` runs from the installed skill. In a new project, stage 2 waits for the approved brief, because the brief says what the stack has to run: pages, background work, outside services.

Each stage ends in its own commit (or pull request), so the installation can be reviewed.

## Stage 1: agent layer

1. **Inspect the target.** Language, framework, package manager, existing `AGENTS.md` / `CLAUDE.md` and other agent rules files, existing tests and CI. Say whether the project is new or existing.
2. **Copy the agent layer** from the seams repository:
   - `core/AGENTS.md` → `AGENTS.md`
   - `core/CLAUDE.md` → `CLAUDE.md` (it imports `AGENTS.md`)
   - `core/skills/*` → `.agents/skills/`, plus one relative link per skill in `.claude/skills/` for Claude Code, which reads only that folder: `ln -s ../../.agents/skills/<name> .claude/skills/<name>`. On Windows, Git needs `core.symlinks` on to make links; if the team can't turn it on, copy the skills to both folders and say in the report that there are two copies to keep equal
   - `core/reference/*` → `docs/seams/`
   If the project already has an `AGENTS.md` or `CLAUDE.md`, merge: keep the project's content, put the seams sections in `AGENTS.md`, and make `CLAUDE.md` import it. Show the merge before writing. Leave the `Commands` table with its `TODO` entries; stage 2 fills it.
3. **Stop here and hand over** to `seams-brief` in a new project, or to `seams-assess` in an existing application. Report what was installed and that no gates run yet. End the session with the closing block of `docs/seams/workflow.md`.

## Stage 2, first part: foundations

Only in a new project. An existing one already has its foundations, and its plan covers them.

The brief says what the application does. The foundations say what it is built on, before anyone writes by hand what already exists. **We write what makes this application different. For what almost every application needs, we use a library or a service,** unless the table gives a reason not to.

**Talk about the options first, and write the table after.** The human chooses knowing what each option gives and costs.

1. **Ask what matters in this project,** in one batch, only what the brief doesn't say: what it is for (to learn, a proof of concept, a client, certain to reach production), how many people will use it, what it may cost now and later, what the human already knows or pays for, and how much they want to operate themselves.
2. **List what the application needs, from every slice of the brief,** not only the first: the language and framework, the database and how the code reaches it, sign-in, hosting, background work, protection from floods and bots, backups, errors and logs, and each outside service. Leave out what it doesn't need, and add what the brief asks for. A later slice can rule out a choice that looks fine today, such as a search by meaning that the database can't do.
3. **Compare two or three complete options,** and recommend one. An option is a whole set that works together: where it runs, the database, the background work and the rest.
   - For each one, say what it makes easy, what it makes hard, if it covers every slice, what it costs now, and what would change that cost later. Cost is one more trade-off: how much it weighs depends on the answers of step 1.
   - Size the options for this application: a first version doesn't need the infrastructure of a bank. If only one is reasonable, say why.
   - Check that each part is maintained, and take limits and prices from the provider's current documentation. Say what you couldn't confirm.
   - For the language and framework, match `detect` in the `stack.json` manifests of the seams repository; in an empty folder nothing matches, so propose a profile and overlay that fit the brief.
   - Plan one real adapter for each need. Its interface already leaves the door open to change it, so a second one needs a reason today.
4. **Decide now only what is expensive to change later, or what the first slice needs.** The other rows say when to decide: before a slice, before real data, before going public.
5. **Once the human has chosen an option, present the table for approval,** once, in full. Say which row you are least sure of, and the closest alternative. When the human approves it, save it as `docs/seams/foundations.md` and commit it on its own.

````markdown
# Foundations: <application>

**Status:** approved <date>

**What matters here:** <what the project is for, its size, and what it may cost>

| What we need | Who does it | Choice | Why | When |
|---|---|---|---|---|
| Language and framework | a framework | <name> | <one line, with the option left out> | now |
| Sign-in and sessions | a library | <name> | <one line> | now, for slice 1 |
| Stop floods and bots | a service | to decide, such as a firewall in front of the application | <one line> | before going public |
| <The rules of the business> | us | our own code | it is what makes this application different | always |

**Left out:** <each option that wasn't chosen, and why, in one line>
````

If the gates are already installed, the options keep what is already chosen and built, and compare only what is still open. After the approval, stop here: end with the closing block of `docs/seams/workflow.md`, and next is `seams-specify`. Code that already does the job of a row stays, and its row says so. Replacing it is a change of its own, only if the human asks.

## Stage 2, second part: gates

Input in an existing application: the approved `docs/seams/migration-plan.md`. Install exactly the gates of its section 2b with their tools, scopes and legacy handling, and apply its setup decisions (2c) and framework mapping. In a new project, start from the approved `docs/seams/brief.md` and `docs/seams/foundations.md`, which names the stack. Ask the standard questions of `docs/seams/stacks.md` and of the chosen manifests before installing, and save the answers in `docs/seams/setup-decisions.md`: for each one, its ID, the question, the answer, the date and one line of reasoning.

Install one gate at a time, in the order of `docs/seams/gates.md`: the tool, its config, its step in the gates command and in CI. In a new project, all the gates go in one pull request, with one commit for each gate. In an existing application, each gate has its own pull request, because legacy code can fail it. Prove each rule with a deliberate, uncommitted violation before calling the gate done.

1. **Pick the profile and overlay** from `stacks/` in the seams repository (the plan or the foundations name them). If it fits only partly, adapt its configs to the framework mapping and record each adaptation in the report; if none fits, install only the stack-neutral parts.
2. **Human decision files and gates.** Copy:
   - `core/decisions/fakeable.json`, `fakeable.schema.json`, `journeys.yml` → project root; ask the human to replace the example entries (an empty list is valid; in a migration, start from the plan's proposal for `fakeable.json`)
   - `core/decisions/CODEOWNERS` → `.github/CODEOWNERS`, with `@OWNER` set to the human who approves specs; add `docs/seams/migration-plan.md` in an existing application
   - `core/scripts/` → `scripts/` (the conventions gate, the architecture map and the branch protection script); leave out the `tests/` folders
   - `core/pull_request_template.md` → `.github/pull_request_template.md`; if the project has one, add its sections instead
   - the stack profile's `seams.json`, tool configs, scripts, hooks and CI workflow, as described in `stacks/<profile>/README.md`; append the profile's config paths to CODEOWNERS
3. **Fill the commands.** Replace the `TODO` entries in the `Commands` table of `AGENTS.md` with the stack profile's gates command and test commands.
4. **Existing application:** do not move code. Keep legacy folders out of the module rules (list them in `notModules` in `seams.json`), put legacy code on the relaxed configs the plan names, and install the test tooling the first slice needs (test runners, a database for use case tests). A formatter applied to legacy code for the first time is its own mechanical commit.
5. **Reference module.** Agents need a finished module to imitate. Don't copy the stack profile's example into the project: it would be dead code that someone has to delete. Fill in its line in `AGENTS.md` instead. New project: where to read the example in the seams repository. Existing application: none yet, because the first slice of the plan becomes the reference module.
6. **The architecture map.** Check that this machine has what the map needs: `gh` 2.99 or later, logged in, and Chrome or Chromium (see `scripts/README.md`).
7. **Repository settings.** Show the command that enables branch protection, and the one that makes GitHub delete a branch when its pull request is merged (`gh api -X PATCH repos/<owner>/<repo> -F delete_branch_on_merge=true`). Run them only after the human confirms.
8. **Verify.** Run the gates command once and report the result. In an existing application it must be green on the legacy code as it is.

## Report

For each stage: every file created or changed, every legacy violation a gate relaxed or baselined (in an existing application, also appended to `docs/seams/FINDINGS.md` with the gate that caught it), every merge decision, the commands filled in, every adaptation of the stack profile, and anything skipped and why. A new project has no `FINDINGS.md`: its choices are in `docs/seams/foundations.md` and `docs/seams/setup-decisions.md`, and what is left for later goes in an issue.

Once the pull requests of stage 2 are merged, end with the closing block of `docs/seams/workflow.md` too: next is `seams-specify` for the first use case or, in an existing application, `seams-migrate` for the first slice.
