import express from "express";
import cors from "cors";
import pino from "pino";
import { z } from "zod";
import { CUAClient } from "../client/cua_client.js";
import { RunStore, SessionStore } from "./sessions.js";

const log = pino({ transport: { target: "pino-pretty" } });
const app = express();
app.use(cors());
app.use(express.json({ limit: "1mb" }));

// Health
app.get("/healthz", (_req, res) => res.json({ ok: true, service: "abraham-cua", ts: new Date().toISOString() }));

// Create session
app.post("/cua/sessions", (req, res) => {
  const body = z.object({ profile: z.string().default("browser"), name: z.string().optional() }).parse(req.body);
  const s = SessionStore.create(body.profile, body.name);
  log.info({ s }, "session created");
  // You could also boot a trycua VM here and return its VNC URL if needed.
  res.status(201).json({ session_id: s.id, status: s.status });
});

// Kill session
app.delete("/cua/sessions/:id", (req, res) => {
  SessionStore.kill(req.params.id);
  res.status(204).end();
});

// Run a task (calls OpenAI CUA tool via CUAClient)
app.post("/cua/sessions/:id/run", async (req, res) => {
  const body = z.object({
    task: z.enum(["open_url", "parse_po", "screenshot"]),
    args: z.record(z.any()).optional()
  }).parse(req.body);

  const session = SessionStore.get(req.params.id);
  if (!session) return res.status(404).json({ error: "session not found" });

  const run = RunStore.create(session.id, { kind: body.task, ...body.args });
  res.status(202).json({ run_id: run.id, status: run.status });

  try {
    // --- MOCK PATH FOR CI ---
    if (process.env.MOCK_CUA === "1") {
      RunStore.setStatus(run.id, "STEP", "Mocking CUA in CI");
      await new Promise(r => setTimeout(r, 600));
      RunStore.setStatus(run.id, "SUCCESS", "Mock completed");
      return;
    }
    // --- END MOCK ---

    RunStore.setStatus(run.id, "STEP", "Starting CUA");
    const client = new CUAClient();
    // @ts-ignore
    const r = await client.runTask({ kind: body.task, ...body.args }, session.profile);
    // You can parse r.output for artifacts / messages and save them.
    RunStore.setStatus(run.id, "SUCCESS", "Completed");
  } catch (err: any) {
    log.error(err, "CUA run failed");
    RunStore.setStatus(run.id, "FAILURE", String(err?.message ?? err));
  }
});

// Inspect a run
app.get("/cua/runs/:runId", (req, res) => {
  const run = RunStore.get(req.params.runId);
  if (!run) return res.status(404).json({ error: "run not found" });
  res.json(run);
});

const port = Number(process.env.PORT ?? 8081);
app.listen(port, () => log.info(`CUA worker listening on :${port}`));