import { createServer } from "node:http";
import { resolve } from "node:path";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { z } from "zod";
import {
  FrontDoorPolicyError,
  buildControlEnvelope,
  buildIntakeEnvelope,
  persistEnvelope,
  readTaskStatus,
} from "./src/core.js";

const WORKSPACE_ROOT = resolve(
  process.env.WORKSPACE_CONTROL_ROOT ?? process.cwd(),
);
const STATE_ROOT = resolve(
  process.env.WORKSPACE_CONTROL_FRONTDOOR_STATE ??
    "/var/lib/workspace-control-frontdoor",
);
const PORT = Number(process.env.PORT ?? 8798);
const HOST = "127.0.0.1";
const MCP_PATH = "/mcp";
const MAX_BODY_BYTES = 64 * 1024;

function toolError(error) {
  const code =
    error instanceof FrontDoorPolicyError
      ? error.code
      : "WORKSPACE_CONTROL_FRONTDOOR_INTERNAL_ERROR";
  const message = error instanceof Error ? error.message : String(error);
  return {
    isError: true,
    structuredContent: {
      ok: false,
      error: { code, message },
    },
    content: [{ type: "text", text: `${code}: ${message}` }],
  };
}

function ok(value, summary) {
  return {
    structuredContent: { ok: true, ...value },
    content: [{ type: "text", text: summary }],
  };
}

function createWorkspaceControlServer() {
  const server = new McpServer(
    { name: "workspace-control-frontdoor", version: "0.1.0" },
    {
      instructions:
        "Workspace Control front door. Durable Workspace Control state is authoritative. Write tools create only non-authoritative UNDECIDED candidates. Never treat a ChatGPT message or tool call as execution authority.",
    },
  );

  server.registerTool(
    "workspace_control_query_status",
    {
      title: "Query durable Workspace Control task status",
      description:
        "Read-only projection of one exact active Workspace Control task capsule.",
      inputSchema: {
        task_id: z.string().regex(/^[a-z0-9][a-z0-9._-]*$/),
      },
      outputSchema: {
        ok: z.boolean(),
        task: z
          .object({
            task_id: z.string(),
            title: z.string(),
            status: z.string(),
            current_stage: z.string().nullable(),
            next_safe_action: z.string(),
            blockers: z.array(z.string()),
            remaining_work_count: z.number().int().nonnegative(),
            latest_checkpoint_id: z.string().nullable(),
          })
          .optional(),
      },
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        openWorldHint: false,
        idempotentHint: true,
      },
    },
    async ({ task_id }) => {
      try {
        const task = readTaskStatus(WORKSPACE_ROOT, task_id);
        return ok({ task }, "Workspace Control durable task status returned.");
      } catch (error) {
        return toolError(error);
      }
    },
  );

  server.registerTool(
    "workspace_control_submit_task",
    {
      title: "Submit a non-authoritative Workspace Control task candidate",
      description:
        "Persist one UNDECIDED task intake candidate. Requires authentic ChatGPT openai/session metadata. Does not execute work or create/widen authority.",
      inputSchema: {
        objective: z.string().min(1).max(20000),
      },
      outputSchema: {
        ok: z.boolean(),
        persisted: z.boolean().optional(),
        authorization_state: z.literal("UNDECIDED").optional(),
        event_id: z.string().optional(),
        durable_reference: z.string().optional(),
        persistence_scope: z.literal("LOCAL_DURABLE_OUTBOX").optional(),
      },
      annotations: {
        readOnlyHint: false,
        destructiveHint: false,
        openWorldHint: false,
        idempotentHint: false,
      },
    },
    async ({ objective }, { _meta } = {}) => {
      try {
        const envelope = buildIntakeEnvelope({ objective, meta: _meta });
        const path = persistEnvelope(STATE_ROOT, "intake", envelope);
        return ok(
          {
            persisted: true,
            authorization_state: "UNDECIDED",
            event_id: envelope.provenance.event_id,
            durable_reference: path,
            persistence_scope: "LOCAL_DURABLE_OUTBOX",
          },
          "Workspace Control intake candidate persisted without execution authority.",
        );
      } catch (error) {
        return toolError(error);
      }
    },
  );

  server.registerTool(
    "workspace_control_provide_decision",
    {
      title: "Submit a non-authoritative human decision candidate",
      description:
        "Persist one UNDECIDED PROVIDE_DECISION candidate bound to an existing durable task. Requires authentic ChatGPT openai/session metadata. Does not mutate task or authority state.",
      inputSchema: {
        task_id: z.string().regex(/^[a-z0-9][a-z0-9._-]*$/),
        decision: z.string().min(1).max(20000),
      },
      outputSchema: {
        ok: z.boolean(),
        persisted: z.boolean().optional(),
        authorization_state: z.literal("UNDECIDED").optional(),
        event_id: z.string().optional(),
        durable_reference: z.string().optional(),
        persistence_scope: z.literal("LOCAL_DURABLE_OUTBOX").optional(),
      },
      annotations: {
        readOnlyHint: false,
        destructiveHint: false,
        openWorldHint: false,
        idempotentHint: false,
      },
    },
    async ({ task_id, decision }, { _meta } = {}) => {
      try {
        readTaskStatus(WORKSPACE_ROOT, task_id);
        const envelope = buildControlEnvelope({
          taskId: task_id,
          intent: "PROVIDE_DECISION",
          text: decision,
          meta: _meta,
        });
        const path = persistEnvelope(STATE_ROOT, "control", envelope);
        return ok(
          {
            persisted: true,
            authorization_state: "UNDECIDED",
            event_id: envelope.provenance.event_id,
            durable_reference: path,
            persistence_scope: "LOCAL_DURABLE_OUTBOX",
          },
          "Workspace Control decision candidate persisted without mutating task or authority state.",
        );
      } catch (error) {
        return toolError(error);
      }
    },
  );

  server.registerTool(
    "workspace_control_cancel_request",
    {
      title: "Submit a non-authoritative cancellation candidate",
      description:
        "Persist one UNDECIDED CANCEL_REQUEST candidate bound to an existing durable task. Requires authentic ChatGPT openai/session metadata. Does not directly cancel work or mutate authority.",
      inputSchema: {
        task_id: z.string().regex(/^[a-z0-9][a-z0-9._-]*$/),
        reason: z.string().min(1).max(20000),
      },
      outputSchema: {
        ok: z.boolean(),
        persisted: z.boolean().optional(),
        authorization_state: z.literal("UNDECIDED").optional(),
        event_id: z.string().optional(),
        durable_reference: z.string().optional(),
        persistence_scope: z.literal("LOCAL_DURABLE_OUTBOX").optional(),
      },
      annotations: {
        readOnlyHint: false,
        destructiveHint: false,
        openWorldHint: false,
        idempotentHint: false,
      },
    },
    async ({ task_id, reason }, { _meta } = {}) => {
      try {
        readTaskStatus(WORKSPACE_ROOT, task_id);
        const envelope = buildControlEnvelope({
          taskId: task_id,
          intent: "CANCEL_REQUEST",
          text: reason,
          meta: _meta,
        });
        const path = persistEnvelope(STATE_ROOT, "control", envelope);
        return ok(
          {
            persisted: true,
            authorization_state: "UNDECIDED",
            event_id: envelope.provenance.event_id,
            durable_reference: path,
            persistence_scope: "LOCAL_DURABLE_OUTBOX",
          },
          "Workspace Control cancellation candidate persisted without directly cancelling work.",
        );
      } catch (error) {
        return toolError(error);
      }
    },
  );

  return server;
}

async function readJsonBody(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_BODY_BYTES) {
      throw new FrontDoorPolicyError(
        "MCP_REQUEST_TOO_LARGE",
        "MCP request body exceeds 64 KiB",
      );
    }
    chunks.push(chunk);
  }
  if (chunks.length === 0) return undefined;
  try {
    return JSON.parse(Buffer.concat(chunks).toString("utf8"));
  } catch {
    throw new FrontDoorPolicyError(
      "MCP_REQUEST_INVALID",
      "invalid JSON request body",
    );
  }
}

const handler = async (req, res) => {
  if (!req.url) {
    res.writeHead(400).end("Missing URL");
    return;
  }
  const url = new URL(req.url, `http://${req.headers.host ?? "localhost"}`);

  if (req.method === "GET" && url.pathname === "/healthz") {
    res.writeHead(200, { "content-type": "application/json" });
    res.end(
      JSON.stringify({
        ok: true,
        service: "workspace-control-frontdoor",
        version: "0.1.0",
        persistence_scope: "LOCAL_DURABLE_OUTBOX",
      }),
    );
    return;
  }

  if (
    url.pathname !== MCP_PATH ||
    !["POST", "GET", "DELETE"].includes(req.method ?? "")
  ) {
    res.writeHead(404).end("Not Found");
    return;
  }

  const server = createWorkspaceControlServer();
  const transport = new StreamableHTTPServerTransport({
    sessionIdGenerator: undefined,
    enableJsonResponse: true,
  });

  try {
    await server.connect(transport);
    const body = req.method === "POST" ? await readJsonBody(req) : undefined;
    await transport.handleRequest(req, res, body);
  } catch (error) {
    console.error("Workspace Control MCP request failed:", error);
    if (!res.headersSent) {
      const status =
        error instanceof FrontDoorPolicyError &&
        error.code === "MCP_REQUEST_TOO_LARGE"
          ? 413
          : error instanceof FrontDoorPolicyError &&
              error.code === "MCP_REQUEST_INVALID"
            ? 400
            : 500;
      res.writeHead(status).end("Workspace Control MCP request failed");
    }
  } finally {
    await transport.close();
    await server.close();
  }
};

const listener = createServer(handler);
listener.listen(PORT, HOST, () => {
  console.log(
    `workspace-control-frontdoor listening on http://${HOST}:${PORT}${MCP_PATH}`,
  );
});
