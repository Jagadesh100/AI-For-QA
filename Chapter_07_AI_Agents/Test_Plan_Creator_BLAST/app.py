"""Local web app: Settings (with Test connection), Generate, Plans. Binds to 127.0.0.1 only."""
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from tools import env_store, groq_client, jira_client, pipeline, write_plan
from tools.jira_client import JiraError

ROOT = Path(__file__).resolve().parent
PORT = 5057
ALLOWED_HOSTS = {"127.0.0.1", "localhost"}


def create_app(env_path=None, root=ROOT):
    app = Flask(__name__, static_folder=None)
    app.config["ENV_PATH"] = env_path
    app.config["ROOT"] = Path(root)

    @app.before_request
    def guard():
        host = request.host.split(":")[0]
        if host not in ALLOWED_HOSTS:
            return jsonify(ok=False, message="Forbidden host."), 403
        if request.method == "POST" and not request.is_json:
            return jsonify(ok=False, message="JSON body required."), 415

    @app.after_request
    def headers(resp):
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    def saved():
        return env_store.get_config(app.config["ENV_PATH"])

    def merged(overrides):
        """Saved settings overlaid with non-empty form values (used by Test connection)."""
        cfg = saved()
        try:
            cleaned = env_store.validate_settings(overrides or {})
        except env_store.SettingsError as err:
            return None, str(err)
        cfg.update({k: v for k, v in cleaned.items() if v})
        return cfg, None

    @app.get("/")
    def index():
        return send_from_directory(ROOT / "ui", "index.html")

    @app.get("/api/settings")
    def get_settings():
        return jsonify(env_store.public_view(saved()))

    @app.post("/api/settings")
    def post_settings():
        try:
            env_store.save_env(request.get_json(silent=True) or {}, app.config["ENV_PATH"])
        except env_store.SettingsError as err:
            return jsonify(ok=False, message=str(err)), 400
        return jsonify(ok=True, message="Settings saved.", settings=env_store.public_view(saved()))

    @app.post("/api/test/jira")
    def test_jira():
        cfg, err = merged(request.get_json(silent=True))
        if err:
            return jsonify(ok=False, message=err), 400
        return jsonify(jira_client.test_connection(cfg))

    @app.post("/api/test/groq")
    def test_groq():
        cfg, err = merged(request.get_json(silent=True))
        if err:
            return jsonify(ok=False, message=err), 400
        return jsonify(groq_client.test_connection(cfg))

    @app.post("/api/generate")
    def generate():
        body = request.get_json(silent=True) or {}
        try:
            key = jira_client.validate_key(body.get("key"))
        except JiraError as err:
            return jsonify(ok=False, error=err.message, steps=[]), 400
        result = pipeline.run(key, cfg=saved(), settings=pipeline.load_settings(app.config["ROOT"] / "config.json"),
                              dry_run=bool(body.get("dry_run")))
        return jsonify(result), (200 if result["ok"] else 502)

    @app.get("/api/plans")
    def plans():
        return jsonify(write_plan.list_plans(root=app.config["ROOT"]))

    @app.get("/api/plans/<key>")
    def plan(key):
        try:
            text = write_plan.read_plan(key, root=app.config["ROOT"])
        except JiraError as err:
            return jsonify(ok=False, message=err.message), 400
        if text is None:
            return jsonify(ok=False, message="No plan saved for that key."), 404
        return jsonify(ok=True, key=key, markdown=text)

    return app


if __name__ == "__main__":
    print(f"Open http://127.0.0.1:{PORT}")
    create_app().run(host="127.0.0.1", port=PORT, debug=False)
