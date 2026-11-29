// AquaMind reel - step 1: generate the AI video clips with the Runway API (Node SDK).
// Runs on YOUR machine/server only. The API key stays in an environment variable.
//
//   npm install @runwayml/sdk
//   export RUNWAYML_API_SECRET=key_xxx        (Windows PowerShell: $env:RUNWAYML_API_SECRET="key_xxx")
//   node generate_clips.mjs --dry-run         # prints prompts, costs nothing
//   node generate_clips.mjs                   # real generation: CONSUMES CREDITS
//   node generate_clips.mjs --only s1_reservoir,s4_farmer
//
// Clips that already exist in ./clips are skipped, and a failed task is never
// re-submitted automatically (so you never pay twice by accident).
import fs from "node:fs/promises";
import path from "node:path";

const args = process.argv.slice(2);
const dryRun = args.includes("--dry-run");
const onlyArg = args.find((a) => a.startsWith("--only="))?.slice(7) ??
  (args.includes("--only") ? args[args.indexOf("--only") + 1] : null);
const only = onlyArg ? new Set(onlyArg.split(",")) : null;

const cfg = JSON.parse(await fs.readFile("shots.json", "utf8"));
const outDir = "clips";
await fs.mkdir(outDir, { recursive: true });

const MAX_PROMPT_CHARS = 1000; // conservative; check the limit of your model in the Runway docs
const shots = cfg.shots.filter((s) => !only || only.has(s.id));

for (const s of shots) {
  s.promptText = `${s.prompt} ${cfg.style}`;
  if (s.promptText.length > MAX_PROMPT_CHARS) {
    console.warn(`! ${s.id}: prompt is ${s.promptText.length} chars (> ${MAX_PROMPT_CHARS}); shorten it in shots.json`);
  }
  if (!Number.isInteger(s.duration) || s.duration < 2 || s.duration > 10) {
    throw new Error(`${s.id}: duration must be an integer from 2 to 10 for ${cfg.model}`);
  }
}

if (dryRun) {
  for (const s of shots) console.log(`\n[${s.id}] ${s.duration}s ${cfg.ratio} ${cfg.model}\n${s.promptText}`);
  console.log(`\nDry run: ${shots.length} shots, ${shots.reduce((a, s) => a + s.duration, 0)} s of video. Nothing was sent.`);
  process.exit(0);
}

if (!process.env.RUNWAYML_API_SECRET) {
  console.error("Set RUNWAYML_API_SECRET first (never put the key in the script or in a browser).");
  process.exit(1);
}
const { default: RunwayML, TaskFailedError } = await import("@runwayml/sdk"); // loaded only for real runs
const client = new RunwayML(); // reads RUNWAYML_API_SECRET

async function exists(p) { try { await fs.access(p); return true; } catch { return false; } }

async function runShot(s) {
  const file = path.join(outDir, `${s.id}.mp4`);
  if (await exists(file)) { console.log(`= ${s.id}: already exists, skipped`); return "skipped"; }
  console.log(`> ${s.id}: submitting (${s.duration}s)...`);
  try {
    const task = await client.textToVideo
      .create({ model: cfg.model, promptText: s.promptText, ratio: cfg.ratio, duration: s.duration })
      .waitForTaskOutput();
    const url = task.output[0];                       // signed URL, temporary -> download now
    const res = await fetch(url);
    if (!res.ok) throw new Error(`download failed: HTTP ${res.status}`);
    await fs.writeFile(file, Buffer.from(await res.arrayBuffer()));
    await fs.writeFile(path.join(outDir, `${s.id}.task.json`), JSON.stringify({ id: task.id, url }, null, 2));
    console.log(`+ ${s.id}: saved ${file}`);
    return "ok";
  } catch (err) {
    if (err instanceof TaskFailedError) {
      console.error(`x ${s.id}: task failed. Inspect it, adjust the prompt, then re-run with --only ${s.id}`);
      console.error(JSON.stringify(err.taskDetails, null, 2));
      return "failed";
    }
    throw err;
  }
}

// small pool: 2 tasks at a time (raise it if your account allows more concurrency)
const CONCURRENCY = Number(process.env.RUNWAY_CONCURRENCY ?? 2);
const queue = [...shots];
const results = {};
await Promise.all(Array.from({ length: CONCURRENCY }, async () => {
  while (queue.length) { const s = queue.shift(); results[s.id] = await runShot(s); }
}));
console.log("\nSummary:", results);
console.log("Next: python3 assemble.py --logo assets/aquamind_logo.png");
