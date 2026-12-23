"use strict";

const { test } = require("node:test");
const assert = require("node:assert/strict");
const { extractReply, runFlow } = require("./app.js");

const settings = { base: "http://localhost:7860", flowId: "test-flow", apiKey: "test-key", issueKey: "scrum-12" };

test("sends the Jira key to the configured Langflow chat endpoint", async () => {
  let request;
  const text = await runFlow(settings, async (url, options) => {
    request = { url, options };
    return { ok: true, json: async () => ({ outputs: [{ outputs: [{ results: { message: { text: "# Test Cases" } } }] }] }) };
  });
  assert.equal(text, "# Test Cases");
  assert.equal(request.url, "http://localhost:7860/api/v1/run/test-flow?stream=false");
  assert.equal(request.options.headers["x-api-key"], "test-key");
  assert.deepEqual(JSON.parse(request.options.body), { input_value: "SCRUM-12", input_type: "chat", output_type: "chat" });
});

test("supports alternate chat output and does not send an empty API key", async () => {
  const text = await runFlow({ ...settings, base: "https://example.test/langflow/", apiKey: "" }, async (url, options) => {
    assert.equal(url, "https://example.test/langflow/api/v1/run/test-flow?stream=false");
    assert.equal("x-api-key" in options.headers, false);
    return { ok: true, json: async () => ({ outputs: [{ outputs: [{ messages: [{ message: "Draft" }] }] }] }) };
  });
  assert.equal(text, "Draft");
});

test("rejects unsupported keys and unsafe or invalid URLs before a request", async () => {
  const noRequest = () => { throw new Error("request should not be sent"); };
  await assert.rejects(runFlow({ ...settings, issueKey: "OTHER-1" }, noRequest), /SCRUM-12/);
  await assert.rejects(runFlow({ ...settings, base: "javascript:alert(1)" }, noRequest), /HTTP/);
  await assert.rejects(runFlow({ ...settings, base: "not a URL" }, noRequest), /valid Langflow URL/);
  await assert.rejects(runFlow({ ...settings, base: "https://user:pass@example.test" }, noRequest), /credentials/);
});

test("surfaces HTTP failures, malformed responses, and missing output", async () => {
  await assert.rejects(runFlow(settings, async () => ({ ok: false, status: 401 })), /HTTP 401/);
  await assert.rejects(runFlow(settings, async () => ({ ok: true, json: async () => { throw new SyntaxError(); } })), /invalid JSON/);
  assert.throws(() => extractReply({ outputs: [] }), /no chat output/);
});
