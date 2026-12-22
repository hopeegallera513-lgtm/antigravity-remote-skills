// Where the shipped code is. The verticals live in the skill's repository as a skill of their own,
// `skills/wix-headless-templates/` (each with its code layers, its tools and a composed project
// with a lockfile), not in this skill's folder: this skill stays small and the code is fetched
// once, when first needed.
//
//   node <SKILL_ROOT>/install/templates.mjs [--refresh]      # prints {templates, source, verticals}
//
// Resolution, in order:
//   1. the sibling skill folder, `<SKILL_ROOT>/../wix-headless-templates/`: a checkout of the repository,
//      or an install that carries both skills (the cold start's `npx skills add`, the npm package,
//      the Codex and Cursor plugins; the Claude plugin leaves it out, so there it is fetched).
//   2. the cache `<SKILL_ROOT>/templates/` (or a writable user cache directory when `<SKILL_ROOT>`
//      is on a read-only filesystem such as EROFS), filled by an earlier call (`--refresh` refetches).
//   3. a fetch: a sparse, shallow clone of `skills/wix-headless-templates/` from the repository the skill was installed
//      from (skills-lock.json's `source`, default wix/skills), at the branch or tag the install
//      named (its `ref`, falling back to the default branch when that ref no longer exists), else
//      the repository's default branch: a skill installed from the repository tracks the repository,
//      so the templates match the kit beside them. A kit that came from a package (no skills-lock.json
//      above it) fetches at the release tag in `install/pins.json` (`templates.ref`, kept equal to the
//      package version by the release flow), the code it was released with; the package carries the
//      templates skill beside the kit anyway, so that fetch is the rare path.
//      `WIX_HEADLESS_FAST_TEMPLATES_REF=<branch|tag|sha>` overrides all of it.
// The cache stays with the project: its `.gitignore` leaves out only the composed `project/`
// folders (the scaffolds with their lockfiles, read once, at create or attach) and the repository
// tooling, so the code layers, playbooks, seeds and readers are committed at the commit the project
// was built from, recorded in `.source`. A caller that needs a `project/` folder passes it as
// `need`; when a committed copy lacks it, that part is fetched at the same commit.
import { createHash } from "node:crypto";
import { accessSync, constants as fsConstants, cpSync, existsSync, lstatSync, mkdtempSync, mkdirSync, readdirSync, readFileSync, realpathSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { basename, dirname, isAbsolute, join, resolve } from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

export const SKILL_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
export const DEFAULT_REPO = "https://github.com/wix/skills.git";
/** The templates skill's folder in the repository. */
export const TEMPLATES_PATH = "skills/wix-headless-templates";
/** Pinned versions, shared by the install scripts; `templates.ref` is the release tag the fetch defaults to. */
export const PINS = JSON.parse(readFileSync(new URL("./pins.json", import.meta.url), "utf8"));

const git = (args, opts = {}) => spawnSync("git", args, { encoding: "utf8", timeout: 180_000, ...opts });

// The repository and ref the skill was installed from: the nearest skills-lock.json above the
// skill folder, its entry for this skill. "wix/skills" → the default branch of that repository;
// "https://github.com/owner/repo/tree/<ref>" → that ref.
export function installSource() {
  const skill = basename(SKILL_ROOT);
  let dir = SKILL_ROOT;
  for (let i = 0; i < 6; i++) {
    const p = join(dir, "skills-lock.json");
    if (existsSync(p)) {
      try {
        const entry = JSON.parse(readFileSync(p, "utf8")).skills?.[skill];
        if (typeof entry?.source === "string" && entry.source) {
          const parsed = parseSource(entry.source);
          // `ref` is the branch or tag the install named (skills-lock.json v1 keeps it beside `source`)
          return { ...parsed, ref: parsed.ref ?? (typeof entry.ref === "string" && entry.ref ? entry.ref : null), fromLock: true };
        }
      } catch { /* fall through to the default */ }
      break;
    }
    const up = dirname(dir);
    if (up === dir) break;
    dir = up;
  }
  return { repo: DEFAULT_REPO, ref: null, fromLock: false };
}

function parseSource(src) {
  const m = src.match(/^(?:https?:\/\/github\.com\/)?([^/\s]+)\/([^/\s#@]+?)(?:\.git)?(?:\/tree\/([^\s]+))?$/);
  if (!m) return { repo: DEFAULT_REPO, ref: null };
  return { repo: `https://github.com/${m[1]}/${m[2]}.git`, ref: m[3] ?? null };
}

export function listVerticals(dir) {
  return readdirSync(dir, { withFileTypes: true })
    .filter((d) => d.isDirectory() && d.name !== "shared" && d.name !== "blank" && existsSync(join(dir, d.name, "app")))
    .map((d) => d.name)
    .sort();
}

function isWritableDir(dir) {
  try {
    if (!statSync(dir).isDirectory()) return false;
    accessSync(dir, fsConstants.W_OK | (process.platform === "win32" ? 0 : fsConstants.X_OK));
    return true;
  } catch {
    return false;
  }
}

function canCreateCacheDir(dir) {
  if (!dir || !isAbsolute(dir)) return false;
  let cur = resolve(dir);
  while (true) {
    try {
      lstatSync(cur);
      return isWritableDir(cur);
    } catch (e) {
      if (e?.code !== "ENOENT") return false;
    }
    const parent = dirname(cur);
    if (parent === cur) return false;
    cur = parent;
  }
}

function cacheRef() {
  const { repo, ref: lockRef, fromLock } = installSource();
  const envRef = process.env.WIX_HEADLESS_FAST_TEMPLATES_REF || null;
  const pinnedRef = fromLock ? null : (PINS.templates?.ref || null);
  const raw = String(envRef || lockRef || pinnedRef || "default");
  const sanitized = raw.replace(/[^a-zA-Z0-9._-]+/g, "_").replace(/^\.+/, "_") || "default";
  if (repo !== DEFAULT_REPO || sanitized !== raw) {
    const digest = createHash("sha256").update(`${repo}\0${raw}`).digest("hex").slice(0, 8);
    return `${sanitized}-${digest}`;
  }
  return sanitized;
}

function writableCacheDir() {
  const ref = cacheRef();
  const xdg = process.env.XDG_CACHE_HOME;
  if (canCreateCacheDir(xdg)) {
    return join(xdg, "wix-headless-kit", "templates", ref);
  }
  const pluginData = process.env.PLUGIN_DATA;
  if (canCreateCacheDir(pluginData)) {
    return join(pluginData, "wix-headless-kit", "templates", ref);
  }
  try {
    const home = homedir();
    if (home) {
      const dotCache = join(home, ".cache");
      if (canCreateCacheDir(dotCache)) {
        return join(dotCache, "wix-headless-kit", "templates", ref);
      }
    }
  } catch { /* fall back to tmpdir */ }
  const userScope = typeof process.getuid === "function"
    ? String(process.getuid())
    : String(process.env.USER || process.env.USERNAME || "user").replace(/[^a-zA-Z0-9._-]+/g, "_");
  const tmpBase = join(tmpdir(), `wix-headless-kit-${userScope}`);
  if (typeof process.getuid === "function") {
    try {
      mkdirSync(tmpBase, { mode: 0o700 });
    } catch (e) {
      if (e?.code !== "EEXIST") throw e;
    }
    const st = lstatSync(tmpBase);
    if (st.isSymbolicLink() || !st.isDirectory() || st.uid !== process.getuid() || (st.mode & 0o022) !== 0) {
      throw new Error(`refusing to use untrusted cache directory: ${tmpBase}`);
    }
  }
  return join(tmpBase, "templates", ref);
}

export function templatesDir({ refresh = false, need = null } = {}) {
  const checkout = resolve(SKILL_ROOT, "..", "wix-headless-templates");
  if (existsSync(join(checkout, "shared", "app"))) return checkout;
  const skillCache = join(SKILL_ROOT, "templates");
  const skillCacheReady = existsSync(join(skillCache, "shared", "app"));
  const skillCacheWritable = isWritableDir(SKILL_ROOT) && (!existsSync(skillCache) || isWritableDir(skillCache));
  if (skillCacheWritable) {
    if (!refresh && skillCacheReady) {
      if (need && !existsSync(join(skillCache, need))) fetchIgnoredPart(skillCache, need);
      return skillCache;
    }
    fetchTemplates(skillCache);
    return skillCache;
  }
  const userCache = writableCacheDir();
  const userCacheReady = existsSync(join(userCache, "shared", "app"));
  const preferUserCache = Boolean(process.env.WIX_HEADLESS_FAST_TEMPLATES_REF) || userCacheReady;
  if (!refresh && !preferUserCache && skillCacheReady && (!need || existsSync(join(skillCache, need)))) {
    return skillCache;
  }
  if (!refresh && userCacheReady) {
    if (need && !existsSync(join(userCache, need))) fetchIgnoredPart(userCache, need);
    return userCache;
  }
  fetchTemplates(userCache);
  return userCache;
}

// What a project's repository does not carry: the composed scaffolds (heavy, read once) and the
// repository's own tooling. Everything else in the cache is committed with the project.
const IGNORED = ["*/project/", "blank/", "compose.mjs"];

// A committed copy lacks the ignored parts. Fetch them at the commit the copy came from, so the
// scaffold a create copies matches the code committed beside it; the committed files are untouched.
function fetchIgnoredPart(cache, need) {
  const src = templatesSource(cache);
  const { repo } = installSource();
  const r = cloneSparse(src.repo ?? repo, src.commit ?? process.env.WIX_HEADLESS_FAST_TEMPLATES_REF ?? null);
  const tmp = r.tmp;
  try {
    if (r.status !== 0 || !existsSync(join(tmp, TEMPLATES_PATH, need))) {
      throw new Error(`could not fetch ${TEMPLATES_PATH}/${need} from ${src.repo ?? repo}${src.commit ? ` @ ${src.commit.slice(0, 7)}` : ""}: ${(r.stderr || r.stdout || "not in the clone").trim().slice(-300)}`);
    }
    for (const part of ["blank", ...readdirSync(join(tmp, TEMPLATES_PATH), { withFileTypes: true }).filter((d) => d.isDirectory() && existsSync(join(tmp, TEMPLATES_PATH, d.name, "project"))).map((d) => `${d.name}/project`)]) {
      const from = join(tmp, TEMPLATES_PATH, part);
      if (existsSync(from) && !existsSync(join(cache, part))) cpSync(from, join(cache, part), { recursive: true });
    }
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

export function templatesSource(dir) {
  const p = join(dir, ".source");
  if (existsSync(p)) { try { return JSON.parse(readFileSync(p, "utf8")); } catch { /* below */ } }
  return { checkout: dir };
}

function fetchTemplates(cache) {
  const { repo, ref: lockRef, fromLock } = installSource();
  const envRef = process.env.WIX_HEADLESS_FAST_TEMPLATES_REF || null;
  // Installed from the repository (a lock above the skill) and no ref named: the default branch, so
  // the templates match the kit. No lock at all is a package install: the release tag it shipped with.
  const pinnedRef = fromLock ? null : (PINS.templates?.ref || null);
  let ref = envRef || lockRef || pinnedRef || null;
  let r = cloneSparse(repo, ref);
  // The branch the skill was installed from can be gone by the time the code is first needed
  // (merged and deleted). The lock's ref then falls back to the default branch; an explicit env
  // ref does not.
  let fellBack = false;
  if (r.status !== 0 && ref && !envRef && /not found|couldn't find remote ref|unknown revision/i.test(r.stderr || "")) {
    // (the pinned tag, too: a fork or a pre-release checkout may not carry it)
    rmSync(r.tmp, { recursive: true, force: true });
    fellBack = true; ref = null;
    r = cloneSparse(repo, null);
  }
  const tmp = r.tmp;
  try {
    if (r.error?.code === "ENOENT") {
      throw new Error("git is not installed or not on PATH; the shipped code is fetched with a git clone of the skill's repository");
    }
    if (r.status !== 0 || !existsSync(join(tmp, TEMPLATES_PATH, "shared", "app"))) {
      throw new Error(`could not fetch ${TEMPLATES_PATH}/ from ${repo}${ref ? ` @ ${ref}` : ""}: ${(r.stderr || r.stdout || `no ${TEMPLATES_PATH}/shared/app in the clone`).trim().slice(-400)}`);
    }
    const commit = git(["-C", tmp, "rev-parse", "HEAD"]).stdout.trim();
    rmSync(cache, { recursive: true, force: true });
    mkdirSync(dirname(cache), { recursive: true, mode: 0o700 });
    try { renameSync(join(tmp, TEMPLATES_PATH), cache); }
    catch { cpSync(join(tmp, TEMPLATES_PATH), cache, { recursive: true }); }
    writeFileSync(join(cache, ".gitignore"), IGNORED.join("\n") + "\n");
    writeFileSync(join(cache, ".source"), JSON.stringify({ repo, ref: ref ?? (fellBack ? `default branch (${lockRef || pinnedRef} not found)` : "default branch"), commit, fetchedAt: new Date().toISOString() }, null, 2) + "\n");
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

// A sparse, shallow clone of the templates skill's folder at a ref (branch, tag, or commit id) into a temp dir.
function cloneSparse(repo, ref) {
  const tmp = mkdtempSync(join(tmpdir(), "wix-headless-kit-templates-"));
  let r;
  if (ref && /^[0-9a-f]{40}$/i.test(ref)) {
    // a commit: shallow-fetch just it (GitHub serves any reachable commit by id)
    for (const args of [["init", "-q", tmp], ["-C", tmp, "remote", "add", "origin", repo], ["-C", tmp, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", ref], ["-C", tmp, "sparse-checkout", "set", TEMPLATES_PATH], ["-C", tmp, "checkout", "-q", "FETCH_HEAD"]]) {
      r = git(args);
      if (r.status !== 0) break;
    }
  } else {
    r = git(["clone", "--quiet", "--depth", "1", "--filter=blob:none", "--sparse", ...(ref ? ["-b", ref] : []), repo, tmp]);
    if (r.status === 0) r = git(["-C", tmp, "sparse-checkout", "set", TEMPLATES_PATH]);
  }
  return { ...r, tmp };
}

function realPath(p) {
  try {
    return realpathSync(p);
  } catch {
    return resolve(p);
  }
}

if (process.argv[1] && realPath(process.argv[1]) === realPath(fileURLToPath(import.meta.url))) {
  try {
    const dir = templatesDir({ refresh: process.argv.includes("--refresh") });
    console.log(JSON.stringify({ templates: dir, source: templatesSource(dir), verticals: listVerticals(dir) }));
  } catch (e) {
    console.log(JSON.stringify({ error: e.message }));
    process.exit(1);
  }
}
