import { execFile } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const PYTHON = existsSync(path.join(ROOT, ".venv/bin/python")) ? path.join(ROOT, ".venv/bin/python") : "python3";

// Replay is the dashboard's only live call: it re-sends one stored RunRecord
// through `kasauti.cli replay --json` (same provider, model, params, system prompt).
// Each click spends one call of that provider's free quota.
function replayApi() {
  return {
    name: "kasauti-replay",
    configureServer(server) {
      server.middlewares.use("/api/replay", (req, res) => {
        const send = (status, body) => {
          res.statusCode = status;
          res.setHeader("Content-Type", "application/json");
          res.end(JSON.stringify(body));
        };
        if (req.method !== "POST") return send(405, { error: "POST only" });
        let raw = "";
        req.on("data", (c) => (raw += c));
        req.on("end", () => {
          let body;
          try {
            body = JSON.parse(raw);
          } catch {
            return send(400, { error: "invalid JSON" });
          }
          const { run_id, runs_file } = body;
          if (!/^[0-9a-f]{16}$/.test(run_id || "") || !/^runs\/[\w.-]+\.jsonl$/.test(runs_file || "")) {
            return send(400, { error: "bad run_id or runs_file" });
          }
          execFile(PYTHON, ["-m", "kasauti.cli", "replay", run_id, "--runs", runs_file, "--json"],
            { cwd: ROOT, timeout: 180000, maxBuffer: 10 * 1024 * 1024 },
            (err, stdout, stderr) => {
              try {
                send(200, JSON.parse(stdout));
              } catch {
                send(500, { error: (stderr || String(err)).trim().split("\n").slice(-3).join("\n") });
              }
            });
        });
      });
    },
  };
}

export default defineConfig({ plugins: [react(), replayApi()] });
