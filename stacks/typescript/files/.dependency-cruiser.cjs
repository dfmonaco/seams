// seams architecture gate: what each folder may import (docs/seams/architecture.md),
// plus the rules about fakes and wiring that need to read imports.
// Protected by CODEOWNERS.

const TEST = "\\.test\\.ts$";
const CONTRACT = "\\.contract\\.ts$";
// A table the module owns: its definition, with no query.
const TABLE = "adapters/outbound/[^/]+-table\\.ts$";

/** @type {import('dependency-cruiser').IConfiguration} */
module.exports = {
  forbidden: [
    {
      name: "domain-imports-nothing",
      comment: "The rules depend on nothing outside the domain. Types count too.",
      severity: "error",
      from: { path: "^src/([^/]+)/domain/", pathNot: TEST },
      to: { pathNot: "^src/$1/domain/" },
    },
    {
      name: "interfaces-import-only-domain",
      comment: "An interface uses the module's own words: no use case, package or other module.",
      severity: "error",
      from: { path: "^src/([^/]+)/interfaces/", pathNot: CONTRACT },
      to: { pathNot: "^src/$1/(interfaces|domain)/" },
    },
    {
      name: "contract-suites-import-only-interfaces-and-domain",
      comment: "A contract suite knows the interface, never an adapter.",
      severity: "error",
      from: { path: `^src/([^/]+)/interfaces/.+${CONTRACT}` },
      to: { path: "^src/", pathNot: "^src/$1/(interfaces|domain)/" },
    },
    {
      name: "use-cases-import-only-interfaces-and-domain",
      comment: "No package, adapter, other module or other use case.",
      severity: "error",
      from: { path: "^src/([^/]+)/use-cases/", pathNot: TEST },
      to: { pathNot: "^src/$1/(interfaces|domain)/" },
    },
    {
      name: "adapters-see-only-interfaces",
      comment:
        "Inside its module, an adapter imports interfaces, the domain and table files, never a use case or another adapter.",
      severity: "error",
      from: { path: "^src/([^/]+)/adapters/", pathNot: TEST },
      to: { path: "^src/$1/", pathNot: ["^src/$1/(interfaces|domain)/", `^src/$1/${TABLE}`] },
    },
    {
      name: "only-outbound-adapters-use-tables",
      comment: "The index file may export a table, for another module to read.",
      severity: "error",
      from: {
        path: `^src/([^/]+)/`,
        pathNot: `^src/([^/]+)/(adapters/outbound/|features/support/|index\\.ts$)`,
      },
      to: { path: `^src/$1/${TABLE}` },
    },
    {
      name: "table-files-hold-only-the-table",
      comment: "A table file that imports an interface is an adapter in disguise, without its test.",
      severity: "error",
      from: { path: `^src/([^/]+)/${TABLE}` },
      to: {
        path: "^src/",
        pathNot: ["^src/$1/domain/", `^src/$1/${TABLE}`, `^src/[^/]+/index\\.ts$`],
      },
    },
    {
      name: "only-adapters-import-another-module",
      comment:
        "The rest of a module doesn't know that other modules exist. Test composition roots are exempt.",
      severity: "error",
      from: { path: "^src/([^/]+)/", pathNot: "^src/(shared|[^/]+/adapters|[^/]+/features/support)/" },
      to: { path: "^src/[^/]+/", pathNot: "^src/($1|shared)/" },
    },
    {
      name: "modules-connect-through-index",
      comment:
        "Another module only through its index.ts. Test composition roots are exempt: they build the real one.",
      severity: "error",
      from: { path: "^src/([^/]+)/", pathNot: "^src/[^/]+/features/support/" },
      to: { path: "^src/[^/]+/", pathNot: ["^src/($1|shared)/", "^src/[^/]+/index\\.ts$"] },
    },
    {
      name: "modules-ignore-the-composition-root",
      comment: "It knows every module; no module knows it.",
      severity: "error",
      from: { path: "^src/[^/]+/" },
      to: { path: "^src/[^/]+\\.ts$" },
    },
    {
      name: "index-exports-only-what-the-module-offers",
      comment:
        "Inbound interfaces, plain data and the tables others may read, never an adapter, a use case or an outbound interface.",
      severity: "error",
      from: { path: "^src/([^/]+)/index\\.ts$" },
      to: { pathNot: ["^src/$1/(interfaces/inbound|domain)/", `^src/$1/${TABLE}`] },
    },
    {
      name: "shared-imports-no-module",
      comment: "Moving code to shared/ is not a way around the rules.",
      severity: "error",
      from: { path: "^src/shared/" },
      to: { path: "^src/(?!shared/)" },
    },
    {
      name: "steps-call-the-inbound-interface",
      comment: "A step definition is one more inbound adapter: it never reaches the inside.",
      severity: "error",
      from: { path: "^src/([^/]+)/features/steps/" },
      to: { path: "^src/$1/", pathNot: "^src/$1/(features|interfaces/inbound)/" },
    },
    {
      name: "features-write-no-adapter",
      comment:
        "Code in features/ that needs an outbound interface is writing or wrapping an adapter. Write a fake in adapters/outbound/, or ask the provider what happened.",
      severity: "error",
      from: { path: "^src/([^/]+)/features/" },
      to: { path: "^src/$1/interfaces/outbound/" },
    },
    {
      name: "no-fakes-in-production",
      comment: "Only a fake's own test and the fast wiring import a fake.",
      severity: "error",
      from: {
        pathNot: ["/adapters/outbound/fake-[^/]+\\.test\\.ts$", "/features/support/wiring/fast\\.ts$"],
      },
      to: { path: "/fake-[^/]+\\.ts$", pathNot: TEST },
    },
    {
      name: "full-wiring-is-real",
      comment: "The full wiring reaches no fake, not even through another file.",
      severity: "error",
      from: { path: "/features/support/wiring/full\\.ts$" },
      to: { path: "/fake-", reachable: true },
    },
    {
      name: "e2e-is-black-box",
      comment: "End-to-end tests go through the UI only.",
      severity: "error",
      from: { path: "^tests/e2e/" },
      to: { path: "^src/" },
    },
    {
      name: "not-to-unresolvable",
      comment: "An import that can't be resolved is invisible to every other rule.",
      severity: "error",
      from: {},
      to: { couldNotResolve: true },
    },
    {
      name: "no-circular",
      severity: "error",
      from: {},
      to: { circular: true },
    },
    {
      name: "no-cycle-between-modules",
      comment: "Two modules that need each other form a cycle even when no file does.",
      severity: "error",
      scope: "folder",
      from: { path: "^src/[^/]+$" },
      to: { circular: true },
    },
  ],
  required: [
    {
      name: "outbound-adapters-run-a-contract-suite",
      comment: "The conventions gate checks that it is the right one.",
      severity: "error",
      module: { path: "^src/[^/]+/adapters/outbound/[^/]+\\.test\\.ts$" },
      to: { path: "/interfaces/outbound/[^/]+\\.contract\\.ts$" },
    },
  ],
  options: {
    doNotFollow: { path: "node_modules" },
    exclude: { path: "^(coverage|reports|\\.stryker-tmp)/" },
    tsPreCompilationDeps: true,
    tsConfig: { fileName: "tsconfig.json" },
    // exportsFields + conditionNames: ESM-only packages resolve through package.json "exports".
    enhancedResolveOptions: {
      extensions: [".ts", ".js"],
      exportsFields: ["exports"],
      conditionNames: ["import", "node", "default"],
    },
  },
};
