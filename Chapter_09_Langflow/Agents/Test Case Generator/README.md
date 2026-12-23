# Test Case Creator

A lightweight browser UI for the accompanying `05_Langflow_Test_Case_Creator_AI-Agent.json` flow. Enter a Jira key, review the generated draft, and copy it or download it as Markdown. There is no app backend or dependency installation.

## Setup

1. Import the accompanying JSON into Langflow and start Langflow. Configure the flow's Jira request, credentials and DeepSeek model in Langflow. The exported flow targets a specific Jira site and its key-extraction prompt accepts only `SCRUM-<number>` keys; update the flow **and this app's key validation** if your project uses a different prefix.
2. From this folder, run `python -m http.server 8765` and open `http://localhost:8765`. Python is only needed to serve the static files; any local static web server works.
3. Open **Connection settings**. Enter your Langflow URL and the imported flow's ID or endpoint name from its API access panel. The prefilled ID is from the export and may differ after import. Enter a Langflow API key only if your instance requires one.
4. Enter a key such as `SCRUM-12` and select **Generate test cases**.

The browser sends the issue key and optional Langflow API key to the configured Langflow URL. The key is kept only in the page and is not saved by the app. Use a trusted HTTPS endpoint for remote Langflow instances. Langflow fetches the issue from its configured Jira site and passes issue data to its configured model; use only with approved services and data.

The page and Langflow have different origins. Configure Langflow to allow the page's origin and the `Content-Type` and `x-api-key` request headers if your deployment enforces CORS. If generation fails, check the flow ID, credentials, Langflow logs, browser console, and CORS settings. A successful response is still a draft and may contain questions or errors from the flow; review it against the Jira issue before use.

## Tests

With Node.js installed, run `node --test app.test.js` from this folder. Tests use a mock Langflow response; a live Langflow and Jira setup is required for end-to-end generation.
