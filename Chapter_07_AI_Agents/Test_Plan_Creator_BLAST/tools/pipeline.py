"""Layer 2 - Navigation: calls tools in order. No business logic lives here."""
import json
from datetime import datetime, timezone
from pathlib import Path

from tools import build_prompt, env_store, groq_client, jira_client, normalise_issue, render_plan, validate_plan, write_plan
from tools.groq_client import LLMError
from tools.jira_client import JiraError

ROOT = Path(__file__).resolve().parent.parent


def load_settings(path=None):
    return json.loads(Path(path or ROOT / "config.json").read_text(encoding="utf-8"))


def run(key, cfg=None, settings=None, dry_run=False):
    cfg = cfg or env_store.get_config()
    settings = settings or load_settings()
    result = {"ok": False, "key": key, "steps": [], "error": None, "path": None,
              "markdown": None, "warnings": [], "usage": {}}

    def step(name, message, ok=True):
        result["steps"].append({"name": name, "ok": ok, "message": message})

    try:
        key = jira_client.validate_key(key)
        result["key"] = key

        fields = list(settings["jira_fields"])
        ac_field = settings.get("acceptance_criteria_field", "description")
        if ac_field != "description" and ac_field not in fields:
            fields.append(ac_field)
        raw = jira_client.fetch_issue(key, cfg, fields)
        write_plan.write_tmp(f"{key}-raw.json", raw, settings["tmp_dir"])
        step("Fetch Jira issue", f"Fetched {key}.")

        issue = normalise_issue.normalise_issue(raw, cfg["JIRA_BASE_URL"], ac_field, settings.get("max_comments", 30))
        write_plan.write_tmp(f"{key}-normalised.json", issue, settings["tmp_dir"])
        gaps = issue["source_gaps"]
        step("Normalise", f"{len(issue['acceptance_criteria'])} acceptance criteria, {len(issue['comments'])} comments"
                          + (f"; gaps: {'; '.join(gaps)}." if gaps else "; no gaps detected."))

        messages = build_prompt.build_messages(issue)
        write_plan.write_tmp(f"{key}-prompt.json", messages, settings["tmp_dir"])
        step("Build prompt", "Prompt ready.")
        if dry_run:
            result["ok"] = True
            step("Dry run", "Stopped before calling Groq.")
            return result

        llm = settings.get("llm", {})
        plan, usage = groq_client.chat_json(cfg, messages, llm.get("temperature", 0), llm.get("max_tokens", 8192))
        step("Generate with Groq", f"Model {cfg['GROQ_MODEL']} answered.")

        errors, warnings = validate_plan.validate_plan(plan, issue, key)
        if errors:
            step("Validate", f"{len(errors)} problem(s); asking the model to fix them once.", ok=False)
            plan, usage2 = groq_client.chat_json(
                cfg, build_prompt.build_repair_messages(messages, plan, errors),
                llm.get("temperature", 0), llm.get("max_tokens", 8192))
            usage = {k: usage.get(k, 0) + usage2.get(k, 0) for k in set(usage) | set(usage2)
                     if isinstance(usage.get(k, 0), (int, float)) and isinstance(usage2.get(k, 0), (int, float))}
            errors, warnings = validate_plan.validate_plan(plan, issue, key)
        write_plan.write_tmp(f"{key}-plan.json", plan, settings["tmp_dir"])
        if errors:
            result["error"] = "Plan failed validation: " + " | ".join(errors[:5])
            step("Validate", result["error"], ok=False)
            return result
        step("Validate", "Plan passed validation." + (f" {len(warnings)} warning(s)." if warnings else ""))

        generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        markdown = render_plan.render_plan(plan, issue, cfg["GROQ_MODEL"], warnings, generated_at)
        path = write_plan.write_plan(key, markdown, settings["output_dir"])
        step("Write file", f"Saved {path.name}.")
        result.update(ok=True, markdown=markdown, path=str(path), warnings=warnings, usage=usage)
    except (JiraError, LLMError) as err:
        result["error"] = err.message
        step("Failed", err.message, ok=False)
    return result
