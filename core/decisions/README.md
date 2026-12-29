# Human decision files

Three decisions stay human. Each lives in one file, protected by CODEOWNERS, and the gates enforce it on every change.

| File | Decision | Copied to | Enforced by |
|---|---|---|---|
| `fakeable.json` | What may be faked in tests | project root | Conventions gate: only listed interfaces may have a `Fake*` implementation, and every fake runs its contract suite. If an AI model answers the need, it must have an eval |
| `journeys.yml` | Which user journeys are critical | project root | Conventions gate: one end-to-end test per journey, no test without a journey |
| `CODEOWNERS` | Who must approve changes to rules | `.github/CODEOWNERS` | Branch protection with code-owner review |
| `brief.md` (template in `core/skills/seams-brief/SKILL.md`) | Which modules a new application has, and the order of its use cases | `docs/seams/brief.md` (by `seams-brief`) | No gate: `seams-specify` takes the module and the use case from it |
| `foundations.md` (template in `core/skills/seams-init/SKILL.md`) | What a new application is built on, and what a library or a service does for it | `docs/seams/foundations.md` (by `seams-init`) | No gate: the spec, the build and the review follow it |
| `migration-plan.md` (template in `core/skills/seams-assess/template.md`) | How an existing app is migrated, slice by slice | `docs/seams/migration-plan.md` (by `seams-assess`) | `seams-migrate` refuses slices that are not in the approved plan |

More files join them. A new application has `brief.md`, written by `seams-brief`, and `foundations.md`, written by `seams-init`. An existing one has `migration-plan.md`, written by `seams-assess`, and `seams-migrate` only works on slices it lists. The agent proposes each one; the human edits and approves it. All are protected by the `docs/seams/` CODEOWNERS rule.

Approving each feature file is also a human decision, but it has no list of its own: the `.feature` files are the decision, and CODEOWNERS protects them.

The entries in `fakeable.json` and `journeys.yml` are examples. `seams-init` copies the files and asks you to replace them; an empty list is valid.

`fakeable.schema.json` describes the allowlist format so editors can validate it and the conventions gate can reject malformed entries.
