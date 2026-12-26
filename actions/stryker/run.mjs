// Use the consumer's installed Stryker and its own glob implementation.
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const config = resolve("stryker.config.mjs");
const project = createRequire(config);
const core = project.resolve("@stryker-mutator/core");
const { Stryker } = await import(pathToFileURL(core));
const options = {};
if (process.env.GITHUB_EVENT_NAME === "pull_request") {
  const { PR_BASE, PR_HEAD } = process.env;
  if (![PR_BASE, PR_HEAD].every(sha => /^[a-f0-9]{40}$/.test(sha))) {
    throw new Error("Missing or invalid pull request commits");
  }
  const names = execFileSync("git", [
    "diff", "--no-renames", "--name-only", "-z", "--diff-filter=AMT",
    PR_BASE + "..." + PR_HEAD, "--",
  ], { encoding: "utf8" });
  const { minimatch, escape } = createRequire(core)("minimatch");
  const { default: { mutate } } = await import(pathToFileURL(config));
  if (!Array.isArray(mutate) || !mutate.length) throw new Error("Expected explicit mutation globs");
  options.mutate = names.split("\0").filter(Boolean).filter(file => {
    let included = false;
    for (const pattern of mutate) {
      const exclude = pattern.startsWith("!");
      if (minimatch(resolve(file), resolve(exclude ? pattern.slice(1) : pattern))) included = !exclude;
    }
    return included;
  }).map(file => {
    // Stryker normalizes backslashes to slashes, so use character classes.
    const literal = escape(file, { windowsPathsNoEscape: true, magicalBraces: true });
    if (file.includes("\\") || !minimatch(resolve(file), resolve(literal))) {
      throw new Error("Cannot safely target " + JSON.stringify(file));
    }
    return literal;
  });
  if (!options.mutate.length) {
    console.log("No changed files matched the project's mutation scope.");
    process.exit(0);
  }
  console.log("Changed mutation targets", JSON.stringify(options.mutate));
}
await new Stryker(options).runMutationTest();
