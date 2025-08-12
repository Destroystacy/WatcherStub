import { randomUUID } from "node:crypto";

export type Session = {
  id: string;
  profile: string; // "browser" | "slack" | ...
  name?: string;
  createdAt: string;
  status: "READY" | "STOPPED";
};

export type Run = {
  id: string;
  sessionId: string;
  task: any;
  status: "QUEUED" | "STEP" | "SUCCESS" | "FAILURE";
  steps: Array<{ ts: string; note: string }>;
  artifacts: Array<{ name: string; path: string; kind: "screenshot" | "file" }>;
  createdAt: string;
};

const sessions = new Map<string, Session>();
const runs = new Map<string, Run>();

export const SessionStore = {
  create(profile: string, name?: string): Session {
    const id = "s_" + randomUUID().slice(0, 6);
    const s: Session = { id, profile, name, createdAt: new Date().toISOString(), status: "READY" };
    sessions.set(id, s);
    return s;
  },
  get(id: string) {
    return sessions.get(id);
  },
  kill(id: string) {
    const s = sessions.get(id);
    if (s) s.status = "STOPPED";
    sessions.delete(id);
  }
};

export const RunStore = {
  create(sessionId: string, task: any): Run {
    const id = "r_" + randomUUID().slice(0, 6);
    const r: Run = {
      id, sessionId, task,
      status: "QUEUED",
      steps: [{ ts: new Date().toISOString(), note: "Queued" }],
      artifacts: [],
      createdAt: new Date().toISOString()
    };
    runs.set(id, r);
    return r;
  },
  get(id: string) { return runs.get(id); },
  setStatus(id: string, status: Run["status"], note?: string) {
    const r = runs.get(id);
    if (!r) return;
    r.status = status;
    if (note) r.steps.push({ ts: new Date().toISOString(), note });
  }
};