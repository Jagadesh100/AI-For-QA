"""Layer 2 - Navigation. Calls tools in order. Does not write to output/ (human reviews first)."""
import json
from pathlib import Path

from tools import build_prompt, env_store, finalise_cases, groq_client, jira_client, normalise_story, validate_cases, write_output
from tools.groq_client import LLMError
from tools.jira_client import JiraError

ROOT = Path(__file__).resolve().parent.parent


def load_settings(path=None):
    return json.loads(Path(path or ROOT / "config.json").read_text(encoding="utf-8"))


def fetch_story(key, cfg, settings):
    key = jira_client.validate_key(key)
    fields = list(settings["jira_fields"])
    ac_field = settings.get("acceptance_criteria_field", "description")
    if ac_field != "description" and ac_field not in fields:
        fields.append(ac_field)
    raw = jira_client.fetch_issue(key, cfg, fields)
    write_output.write_tmp(f"{key}-raw.json", raw, settings["tmp_dir"])
    return normalise_story.normalise_story(raw, cfg["JIRA_BASE_URL"], ac_field, settings.get("max_comments", 30))


def run(key, cfg=None, settings=None, dry_run=False):
    cfg = cfg or env_store.get_config()
    settings = settings or load_settings()
    result = {"ok": False, "key": key, "steps": [], "error": None, "story": None,
              "cases": None, "warnings": [], "usage": {}}

    def step(name, message, ok=True):
        result["steps"].append({"name": name, "ok": ok, "message": message})

    try:
        key = jira_client.validate_key(key)
        result["key"] = key
        story = fetch_story(key, cfg, settings)
        result["story"] = story
        write_output.write_tmp(f"{key}-story.json", story, settings["tmp_dir"])
        gaps = story["source_gaps"]
        step("Fetch story from Jira", f"{story['summary']!r}; {len(story['acceptance_criteria'])} acceptance criteria"
             + (f"; gaps: {'; '.join(gaps)}." if gaps else "."))

        messages = build_prompt.build_messages(story)
        step("Build prompt", "Prompt ready.")
        if dry_run:
            result["ok"] = True
            step("Dry run", "Stopped before calling Groq.")
            return result

        llm = settings.get("llm", {})
        data, usage = groq_client.chat_json(cfg, messages, llm.get("temperature", 0), llm.get("max_tokens", 12000))
        step("Generate with Groq", f"Model {cfg['GROQ_MODEL']} answered.")
        errors, warnings = validate_cases.validate_cases(data, story, key)
        if errors:
            step("Validate", f"{len(errors)} problem(s); asking the model to fix them once.", ok=False)
            data, usage2 = groq_client.chat_json(cfg, build_prompt.build_repair_messages(messages, data, errors),
                                                 llm.get("temperature", 0), llm.get("max_tokens", 12000))
            usage = {k: usage.get(k, 0) + usage2.get(k, 0) for k in set(usage) | set(usage2)
                     if isinstance(usage.get(k, 0), (int, float)) and isinstance(usage2.get(k, 0), (int, float))}
            errors, warnings = validate_cases.validate_cases(data, story, key)
        if errors:
            result["error"] = "Test cases failed validation: " + " | ".join(errors[:5])
            step("Validate", result["error"], ok=False)
            return result
        step("Validate", "Test cases passed validation." + (f" {len(warnings)} warning(s)." if warnings else ""))

        cases = finalise_cases.finalise_cases(data, key)
        write_output.write_tmp(f"{key}-cases.json", cases, settings["tmp_dir"])
        step("Finalise", f"{cases['summary']['Total']} test cases "
             f"({cases['summary']['Positive']} positive, {cases['summary']['Negative']} negative, {cases['summary']['Edge']} edge).")
        result.update(ok=True, cases=cases, warnings=warnings, usage=usage)
    except (JiraError, LLMError) as err:
        result["error"] = err.message
        step("Failed", err.message, ok=False)
    return result
