import OpenAI from "openai";

type CuaTask =
  | { kind: "open_url"; url: string }
  | { kind: "parse_po"; url: string; downloadDir?: string }
  | { kind: "screenshot"; url: string };

export class CUAClient {
  private client: OpenAI;
  private model: string;

  constructor(apiKey = process.env.OPENAI_API_KEY!, model = process.env.OPENAI_CUA_MODEL!) {
    if (!apiKey) throw new Error("OPENAI_API_KEY missing");
    if (!model) throw new Error("OPENAI_CUA_MODEL missing");
    this.client = new OpenAI({ apiKey });
    this.model = model;
  }

  /** Create a new "computer session" instruction */
  async runTask(task: CuaTask, profile: string) {
    const sys = [
      `You are a careful Computer-Use Agent running in a restricted "${profile}" desktop.`,
      `Follow the task exactly. Save files to /data when needed. Keep steps minimal and explicit.`
    ].join(" ");

    const user = this.taskToUserMessage(task);

    const resp = await this.client.responses.create({
      model: this.model,
      input: [
        { role: "system", content: sys },
        { role: "user", content: user }
      ],
      tools: [{ type: "computer_use" }], // <— CUA tool
      temperature: 0.2,
      max_output_tokens: 400
    });

    return resp;
  }

  private taskToUserMessage(task: CuaTask): string {
    switch (task.kind) {
      case "open_url":
        return `Open ${task.url}. Confirm when the page is fully loaded. Then capture a screenshot and save to /data/home.png.`;
      case "parse_po":
        return `Open ${task.url}. Download all PO PDFs found on the page into ${task.downloadDir ?? "/data"}. Summarize the filenames and counts.`;
      case "screenshot":
        return `Open ${task.url}. After it loads, take a screenshot and save to /data/snap.png.`;
    }
  }
}