"""Local web app: Generate (default), Settings. Binds to 127.0.0.1 only."""
from pathlib import Path

from flask import Flask, jsonify, request, send_file, send_from_directory

from tools import env_store, groq_client, jira_client, pipeline, render_excel, render_md, write_output
from tools.jira_client import JiraError

ROOT = Path(__file__).resolve().parent
PORT = 5058
ALLOWED_HOSTS = {"127.0.0.1", "localhost"}


def create_app(env_path=None, root=ROOT):
    app = Flask(__name__, static_folder=None)
    app.config["ENV_PATH"] = env_path
    app.config["ROOT"] = Path(root)

    @app.before_request
    def guard():
        if request.host.split(":")[0] not in ALLOWED_HOSTS:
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

    def settings():
        return pipeline.load_settings(app.config["ROOT"] / "config.json")

    def merged(overrides):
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
        result = pipeline.run(key, cfg=saved(), settings=settings(), dry_run=bool(body.get("dry_run")))
        return jsonify(result), (200 if result["ok"] else 502)

    def load_pair(key):
        key = jira_client.validate_key(key)
        tmp = settings()["tmp_dir"]
        story = write_output.read_tmp_json(f"{key}-story.json", tmp, app.config["ROOT"])
        cases = write_output.read_tmp_json(f"{key}-cases.json", tmp, app.config["ROOT"])
        return key, story, cases

    def render_for(body):
        template = body.get("template", "simple")
        if template not in ("simple", "full"):
            return None, None, None, (jsonify(ok=False, message="template must be 'simple' or 'full'."), 400)
        try:
            key, story, cases = load_pair(body.get("key"))
        except JiraError as err:
            return None, None, None, (jsonify(ok=False, message=err.message), 400)
        if not story or not cases:
            return None, None, None, (jsonify(ok=False, message="Nothing generated yet for that key. Generate first."), 404)
        return key, template, render_md.render_markdown(cases, story, template), None

    @app.post("/api/render")
    def render():
        key, template, md, err = render_for(request.get_json(silent=True) or {})
        if err:
            return err
        return jsonify(ok=True, key=key, template=template, markdown=md)

    @app.post("/api/save")
    def save():
        key, template, md, err = render_for(request.get_json(silent=True) or {})
        if err:
            return err
        path = write_output.write_output(key, template, md, settings()["output_dir"], app.config["ROOT"])
        return jsonify(ok=True, file=path.name, message=f"Saved output/{path.name}")

    @app.post("/api/save-excel")
    def save_excel():
        try:
            key, story, cases = load_pair((request.get_json(silent=True) or {}).get("key"))
        except JiraError as err:
            return jsonify(ok=False, message=err.message), 400
        if not story or not cases:
            return jsonify(ok=False, message="Nothing generated yet for that key. Generate first."), 404
        workbook = render_excel.render_excel(cases, story)
        path = write_output.write_excel(key, workbook, settings()["output_dir"], app.config["ROOT"])
        return jsonify(ok=True, file=path.name, message=f"Saved output/{path.name}")

    @app.get("/api/files/<name>")
    def files(name):
        path = write_output.safe_output_path(name, settings()["output_dir"], app.config["ROOT"])
        if not path:
            return jsonify(ok=False, message="File not found."), 404
        mimetype = ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    if path.suffix == ".xlsx" else "text/markdown")
        return send_file(path, as_attachment=True, download_name=path.name, mimetype=mimetype)

    return app


if __name__ == "__main__":
    print(f"Open http://127.0.0.1:{PORT}")
    create_app().run(host="127.0.0.1", port=PORT, debug=False)
