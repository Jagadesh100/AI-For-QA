"use strict";

function extractReply(data) {
  const outputs = Array.isArray(data?.outputs) ? data.outputs : [];
  for (const output of outputs) {
    for (const run of Array.isArray(output.outputs) ? output.outputs : []) {
      const candidates = [
        run.results?.message?.text,
        run.messages?.[0]?.message,
        run.outputs?.message?.message,
      ];
      const text = candidates.find(value => typeof value === "string" && value.trim());
      if (text) return text;
    }
  }
  throw new Error("Langflow returned no chat output. Check the flow execution in Langflow.");
}

async function runFlow({ base, flowId, apiKey, issueKey }, fetchFn = fetch) {
  let url;
  try {
    url = new URL(base);
  } catch {
    throw new Error("Enter a valid Langflow URL, including http:// or https://.");
  }
  if (!["http:", "https:"].includes(url.protocol) || url.username || url.password || url.search || url.hash) {
    throw new Error("Use an HTTP(S) Langflow URL without credentials, a query, or a fragment.");
  }
  if (!flowId.trim()) throw new Error("Enter the imported flow ID or endpoint name.");
  if (!/^SCRUM-\d+$/i.test(issueKey.trim())) throw new Error("Enter a Jira key in the format SCRUM-12.");
  url.pathname = `${url.pathname.replace(/\/+$/, "")}/api/v1/run/${encodeURIComponent(flowId.trim())}`;
  url.search = "?stream=false";
  const headers = { "Content-Type": "application/json" };
  if (apiKey) headers["x-api-key"] = apiKey;
  const response = await fetchFn(url.toString(), {
    method: "POST",
    headers,
    body: JSON.stringify({
      input_value: issueKey.trim().toUpperCase(),
      input_type: "chat",
      output_type: "chat",
    }),
  });
  if (!response.ok) {
    throw new Error(`Langflow returned HTTP ${response.status}. Check the flow ID, API key, and Langflow logs.`);
  }
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error("Langflow returned an invalid JSON response.");
  }
  return extractReply(data);
}

if (typeof module !== "undefined" && module.exports) module.exports = { extractReply, runFlow };

if (typeof document !== "undefined") {
  const form = document.getElementById("generate-form");
  const issueKey = document.getElementById("issue-key");
  const result = document.getElementById("result");
  const emptyState = document.getElementById("empty-state");
  const status = document.getElementById("status");
  const generate = document.getElementById("generate-button");
  const copy = document.getElementById("copy-button");
  const download = document.getElementById("download-button");
  let resultKey = "";

  function setStatus(message, isError = false) {
    status.textContent = message;
    status.classList.toggle("error", isError);
  }

  form.addEventListener("submit", async event => {
    event.preventDefault();
    generate.disabled = true;
    copy.disabled = true;
    download.disabled = true;
    result.textContent = "";
    result.hidden = true;
    emptyState.hidden = true;
    setStatus("Generating test cases... This may take a little while.");
    try {
      const key = issueKey.value.trim().toUpperCase();
      const text = await runFlow({
        base: document.getElementById("api-base").value.trim(),
        flowId: document.getElementById("flow-id").value,
        apiKey: document.getElementById("api-key").value,
        issueKey: key,
      });
      resultKey = key;
      result.textContent = text;
      result.hidden = false;
      copy.disabled = false;
      download.disabled = false;
      setStatus("Draft generated. Review the output and verify it against the Jira issue.");
    } catch (error) {
      emptyState.hidden = false;
      setStatus(`Unable to generate test cases: ${error.message} Check that Langflow is running and allows requests from this page.`, true);
    } finally {
      generate.disabled = false;
    }
  });

  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(result.textContent);
      setStatus("Copied to clipboard.");
    } catch {
      setStatus("Could not copy to the clipboard. Select and copy the output manually.", true);
    }
  });

  download.addEventListener("click", () => {
    const url = URL.createObjectURL(new Blob([result.textContent], { type: "text/markdown;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `${resultKey}-test-cases.md`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
}
