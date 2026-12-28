// seams mutation gate, before merge: breaks the code of every module that the
// change touches, and expects a test to fail. A changed test counts as a change
// to its module, so a deleted check is noticed. Protected by CODEOWNERS.
//
//   node scripts/gates/mutate-changed.mjs     compares with MUTATION_BASE, or origin/main
//
// A change to a tool config or a lock file can affect every module, so it runs them all.
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";

const base = process.env.MUTATION_BASE ?? "origin/main";
// An unknown base makes git fail, and the gate with it.
const changedFiles = execFileSync("git", ["diff", "--name-only", "--relative", `${base}...HEAD`], {
  encoding: "utf8",
})
  .split("\n")
  .filter(Boolean);

const { moduleRoot, notModules } = JSON.parse(readFileSync("seams.json", "utf8"));
const modulesFolder = moduleRoot.replace("{module}", "");
const affectsEveryModule = (file) =>
  /^(package(-lock)?\.json|tsconfig.*\.json|vitest\.config\.ts|stryker\.config\.json|seams\.json)$/.test(
    file,
  ) ||
  file.startsWith("scripts/gates/") ||
  file.startsWith(`${modulesFolder}shared/`);

const modules = [
  ...new Set(
    changedFiles
      .filter((file) => file.startsWith(modulesFolder))
      .map((file) => file.slice(modulesFolder.length).split("/"))
      .filter((parts) => parts.length > 1)
      .map(([moduleName]) => moduleName),
  ),
].filter((moduleName) => !notModules.includes(moduleName));

const codeFolders = modules
  .flatMap((moduleName) => ["domain", "use-cases"].map((folder) => `${modulesFolder}${moduleName}/${folder}`))
  .filter((folder) => existsSync(folder));

const everything = changedFiles.some(affectsEveryModule);
if (!everything && codeFolders.length === 0) {
  console.log(`mutation gate: no module changed since ${base}`);
  process.exit(0);
}

const only = [...codeFolders.map((folder) => `${folder}/**/*.ts`), "!**/*.test.ts"].join(",");
console.log(`mutation gate: ${everything ? "every module" : modules.join(", ")}`);
const { status } = spawnSync("npx", ["stryker", "run", ...(everything ? [] : ["--mutate", only])], {
  stdio: "inherit",
});
process.exit(status ?? 1);
