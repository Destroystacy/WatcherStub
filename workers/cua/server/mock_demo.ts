import { spawn } from "node:child_process";
import fetch from "node-fetch";

const port = process.env.PORT || "8081";

async function sleep(ms: number) {
  return new Promise((r) => setTimeout(r, ms));
}

async function runDemo() {
  console.log("🚀 Starting Abraham CUA Worker in MOCK mode...");
  const server = spawn("node", ["dist/server/index.js"], {
    env: { ...process.env, MOCK_CUA: "1", PORT: port },
    stdio: ["ignore", "pipe", "pipe"],
  });

  server.stdout.on("data", (d) => process.stdout.write(d));
  server.stderr.on("data", (d) => process.stderr.write(d));

  await sleep(1000);

  console.log("\n🩺 Checking health...");
  const health = await fetch(`http://localhost:${port}/healthz`).then((r) => r.json());
  console.log("Health:", health);

  console.log("\n📦 Creating browser session...");
  const session = await fetch(`http://localhost:${port}/cua/sessions`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ profile: "browser", name: "mock-demo" }),
  }).then((r) => r.json());
  console.log("Session:", session);

  console.log("\n⚙️  Running mock screenshot task...");
  const run = await fetch(`http://localhost:${port}/cua/sessions/${session.session_id}/run`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ task: "screenshot", args: { url: "https://example.com" } }),
  }).then((r) => r.json());
  console.log("Run queued:", run);

  console.log("\n⏳ Polling run status...");
  for (let i = 0; i < 10; i++) {
    const state = await fetch(`http://localhost:${port}/cua/runs/${run.run_id}`).then((r) => r.json());
    console.log(`Status: ${state.status}`, state.steps?.at(-1)?.note || "");
    if (state.status === "SUCCESS" || state.status === "FAILURE") break;
    await sleep(1000);
  }

  console.log("\n🛑 Killing session...");
  await fetch(`http://localhost:${port}/cua/sessions/${session.session_id}`, { method: "DELETE" });
  console.log("Session killed.");

  console.log("\n✅ Mock demo completed.");
  server.kill();
}

runDemo().catch((err) => {
  console.error(err);
  process.exit(1);
});