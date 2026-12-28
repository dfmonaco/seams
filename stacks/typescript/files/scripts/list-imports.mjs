// Lists the source files of a project and what each one imports, as JSON, for
// scripts/architecture_map.py. This is the only part of the map that depends on the stack.
//
//   node scripts/list-imports.mjs          this project
//   node scripts/list-imports.mjs folder   the same project in another folder, such as an older version
//
// Prints {"files": ["src/a.ts", …], "imports": [["src/a.ts", "src/b.ts"], …]}. Tests are left out.
import { execFileSync } from "node:child_process";
import { cpSync, existsSync, symlinkSync } from "node:fs";
import { join, resolve } from "node:path";

const here = process.cwd();
const project = resolve(process.argv[2] ?? here);

if (!existsSync(join(project, "src"))) {
  console.log(JSON.stringify({ files: [], imports: [] }));
  process.exit(0);
}

// An older version has no installed packages, no generated files and maybe no config yet: lend it
// the ones from here. A config is copied, not linked, because its paths start from its own folder.
const lent = [
  ["node_modules", symlinkSync],
  [".dependency-cruiser.cjs", cpSync],
  [".dependency-cruiser.aliases.cjs", cpSync],
  ["seams.json", cpSync],
  ["tsconfig.json", cpSync],
  [".svelte-kit", (from, to) => cpSync(from, to, { recursive: true })],
];
for (const [name, lend] of lent) {
  if (existsSync(join(here, name)) && !existsSync(join(project, name))) {
    lend(join(here, name), join(project, name));
  }
}

const output = execFileSync(
  join(here, "node_modules/.bin/depcruise"),
  [
    "src",
    "--config",
    ".dependency-cruiser.cjs",
    "--exclude",
    "(\\.(test|contract)\\.ts$|/features/|(^|/)node_modules/|^(\\.svelte-kit|build)/)",
    "--output-type",
    "json",
  ],
  { cwd: project, encoding: "utf8", maxBuffer: 256 * 1024 * 1024 },
);

const modules = JSON.parse(output).modules.filter(({ source }) => source.startsWith("src/"));
const files = modules.map(({ source }) => source);
const known = new Set(files);
const imports = modules.flatMap(({ source, dependencies }) =>
  [...new Set(dependencies.map(({ resolved }) => resolved))]
    .filter((target) => known.has(target))
    .map((target) => [source, target]),
);
console.log(JSON.stringify({ files, imports }));
