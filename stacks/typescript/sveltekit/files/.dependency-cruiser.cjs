// seams architecture gate: what each folder may import (docs/seams/architecture.md),
// plus the rules about fakes and wiring that need to read imports.
// Protected by CODEOWNERS.
//
// SvelteKit overlay of the seams TypeScript profile:
// - modules live in src/lib/server/<module>/, next to any legacy server code. Every folder there
//   is a module, unless notModules in seams.json lists it, so a new one can't escape the rules;
// - two migration rules: a module never imports legacy code, and legacy code reaches a
//   module only through its index.ts;
// - SvelteKit zones: browser code never imports server code;
// - today's legacy violations live in .dependency-cruiser-known-violations.json and only
//   new ones fail (npm run arch:baseline rewrites it; entries may only disappear).

const { existsSync, readdirSync } = require("node:fs");
const path = require("node:path");
const { notModules } = require("./seams.json");

/** Every folder in src/lib/server/, except the ones that seams.json lists as not modules. */
const SERVER_FOLDER = path.join(__dirname, "src/lib/server");
const MODULES = !existsSync(SERVER_FOLDER)
  ? []
  : readdirSync(SERVER_FOLDER, { withFileTypes: true })
      .filter((entry) => entry.isDirectory() && !notModules.includes(entry.name))
      .map((entry) => entry.name);

/** One per process. They build and connect every part, so they may import a module's inside. */
const COMPOSITION_ROOTS = ["^src/lib/server/composition\\.ts$", "^src/worker/main\\.ts$"];

// A group that matches one module folder name, or nothing while there is no module.
const MODULE = MODULES.length > 0 ? `(${MODULES.join("|")})` : "(__no_module_yet__)";
const IN_MODULE = `^src/lib/server/${MODULE}/`;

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
      from: { path: `${IN_MODULE}domain/`, pathNot: TEST },
      to: { pathNot: "^src/lib/server/$1/domain/" },
    },
    {
      name: "interfaces-import-only-domain",
      comment: "An interface uses the module's own words: no use case, package or other module.",
      severity: "error",
      from: { path: `${IN_MODULE}interfaces/`, pathNot: CONTRACT },
      to: { pathNot: "^src/lib/server/$1/(interfaces|domain)/" },
    },
    {
      name: "contract-suites-import-only-interfaces-and-domain",
      comment: "A contract suite knows the interface, never an adapter.",
      severity: "error",
      from: { path: `${IN_MODULE}interfaces/.+${CONTRACT}` },
      to: { path: "^src/", pathNot: "^src/lib/server/$1/(interfaces|domain)/" },
    },
    {
      name: "use-cases-import-only-interfaces-and-domain",
      comment: "No package, adapter, other module or other use case.",
      severity: "error",
      from: { path: `${IN_MODULE}use-cases/`, pathNot: TEST },
      to: { pathNot: "^src/lib/server/$1/(interfaces|domain)/" },
    },
    {
      name: "adapters-see-only-interfaces",
      comment:
        "Inside its module, an adapter imports interfaces, the domain and table files, never a use case or another adapter.",
      severity: "error",
      from: { path: `${IN_MODULE}adapters/`, pathNot: TEST },
      to: {
        path: "^src/lib/server/$1/",
        pathNot: ["^src/lib/server/$1/(interfaces|domain)/", `^src/lib/server/$1/${TABLE}`],
      },
    },
    {
      name: "only-outbound-adapters-use-tables",
      comment: "The index file may export a table, for another module to read.",
      severity: "error",
      from: {
        path: `${IN_MODULE}`,
        pathNot: `${IN_MODULE}(adapters/outbound/|features/support/|index\\.ts$)`,
      },
      to: { path: `^src/lib/server/$1/${TABLE}` },
    },
    {
      name: "table-files-hold-only-the-table",
      comment: "A table file that imports an interface is an adapter in disguise, without its test.",
      severity: "error",
      from: { path: `${IN_MODULE}${TABLE}` },
      to: {
        path: "^src/",
        pathNot: ["^src/lib/server/$1/domain/", `^src/lib/server/$1/${TABLE}`, `${IN_MODULE}index\\.ts$`],
      },
    },
    {
      name: "only-adapters-import-another-module",
      comment:
        "The rest of a module doesn't know that other modules exist. Test composition roots are exempt.",
      severity: "error",
      from: { path: IN_MODULE, pathNot: `${IN_MODULE}(adapters|features/support)/` },
      to: { path: IN_MODULE, pathNot: "^src/lib/server/$1/" },
    },
    {
      name: "modules-connect-through-index",
      comment:
        "Another module only through its index.ts. Test composition roots are exempt: they build the real one.",
      severity: "error",
      from: { path: IN_MODULE, pathNot: `${IN_MODULE}features/support/` },
      to: { path: IN_MODULE, pathNot: ["^src/lib/server/$1/", `${IN_MODULE}index\\.ts$`] },
    },
    {
      name: "module-imports-no-legacy",
      comment:
        "A module imports no legacy code, route or composition root; legacy behavior sits behind an outbound interface.",
      severity: "error",
      from: { path: IN_MODULE },
      to: { path: "^src/", pathNot: [IN_MODULE, "^src/lib/server/shared/"] },
    },
    {
      name: "legacy-reaches-modules-through-index",
      comment: "Only the composition roots import a module's inside.",
      severity: "error",
      from: { path: "^src/", pathNot: [IN_MODULE, ...COMPOSITION_ROOTS] },
      to: { path: IN_MODULE, pathNot: `${IN_MODULE}index\\.ts$` },
    },
    {
      name: "index-exports-only-what-the-module-offers",
      comment:
        "Inbound interfaces, plain data and the tables others may read, never an adapter, a use case or an outbound interface.",
      severity: "error",
      from: { path: `${IN_MODULE}index\\.ts$` },
      to: { pathNot: ["^src/lib/server/$1/(interfaces/inbound|domain)/", `^src/lib/server/$1/${TABLE}`] },
    },
    {
      name: "shared-imports-no-module",
      comment: "Moving code to shared/ is not a way around the rules.",
      severity: "error",
      from: { path: "^src/lib/server/shared/" },
      to: { path: IN_MODULE },
    },
    {
      name: "steps-call-the-inbound-interface",
      comment: "A step definition is one more inbound adapter: it never reaches the inside.",
      severity: "error",
      from: { path: `${IN_MODULE}features/steps/` },
      to: { path: "^src/lib/server/$1/", pathNot: "^src/lib/server/$1/(features|interfaces/inbound)/" },
    },
    {
      name: "features-write-no-adapter",
      comment:
        "Code in features/ that needs an outbound interface is writing or wrapping an adapter. Write a fake in adapters/outbound/, or ask the provider what happened.",
      severity: "error",
      from: { path: `${IN_MODULE}features/` },
      to: { path: "^src/lib/server/$1/interfaces/outbound/" },
    },
    {
      name: "browser-code-imports-no-server-code",
      comment: "SvelteKit zones: pages, components and $lib outside server/ run in the browser.",
      severity: "error",
      // Universal route files (+page.ts, +layout.ts), client hooks and .svelte.ts modules run in the browser too.
      from: {
        path: [
          "\\.svelte$",
          "\\.svelte\\.ts$",
          "^src/lib/(?!server/)",
          "^src/routes/.*[+](page|layout)[.]ts$",
          "^src/hooks\\.client\\.ts$",
        ],
        // *.server.ts files are server-only wherever they live, including src/lib/.
        pathNot: "\\.server\\.ts$",
      },
      to: { path: ["^src/lib/server/", "\\.server\\.ts$", "^src/worker/"] },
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
      // ./$types is generated by SvelteKit into .svelte-kit/types (type-only, resolved via rootDirs).
      to: { couldNotResolve: true, pathNot: "/\\$types$" },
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
      from: { path: `^src/lib/server/${MODULE}$` },
      to: { circular: true },
    },
  ],
  required: [
    {
      name: "outbound-adapters-run-a-contract-suite",
      comment: "The conventions gate checks that it is the right one.",
      severity: "error",
      module: { path: `${IN_MODULE}adapters/outbound/[^/]+\\.test\\.ts$` },
      to: { path: "/interfaces/outbound/[^/]+\\.contract\\.ts$" },
    },
  ],
  options: {
    doNotFollow: { path: "node_modules" },
    exclude: { path: "^(coverage|reports|\\.stryker-tmp|\\.svelte-kit|build)/" },
    tsPreCompilationDeps: true,
    tsConfig: { fileName: "tsconfig.json" },
    enhancedResolveOptions: {
      extensions: [".ts", ".js", ".svelte"],
      // ESM-only packages (SvelteKit, svelte, unpdf) resolve through package.json "exports".
      exportsFields: ["exports"],
      conditionNames: ["svelte", "import", "node", "default"],
    },
    // SvelteKit's $lib alias: its tsconfig paths (in .svelte-kit/) are not picked up.
    webpackConfig: { fileName: ".dependency-cruiser.aliases.cjs" },
  },
};
