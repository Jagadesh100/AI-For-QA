"""CLI: python run.py SCRUM-1 [--dry-run] [--template simple|full] | python run.py --test-connections"""
import argparse
import sys

from tools import env_store, groq_client, jira_client, pipeline, render_md, write_output


def main(argv=None):
    parser = argparse.ArgumentParser(description="Create test cases from a Jira story key.")
    parser.add_argument("key", nargs="?", help="Jira story key, e.g. SCRUM-1")
    parser.add_argument("--dry-run", action="store_true", help="fetch + build prompt only, no Groq call")
    parser.add_argument("--template", choices=["simple", "full"], default="simple")
    parser.add_argument("--test-connections", action="store_true")
    args = parser.parse_args(argv)
    cfg = env_store.get_config()

    if args.test_connections:
        ok = True
        for name, fn in (("Jira", jira_client.test_connection), ("Groq", groq_client.test_connection)):
            res = fn(cfg)
            ok &= res["ok"]
            print(f"[{'OK' if res['ok'] else 'FAIL'}] {name}: {res['message']}")
        return 0 if ok else 1
    if not args.key:
        parser.error("provide a Jira key or --test-connections")

    result = pipeline.run(args.key, cfg=cfg, dry_run=args.dry_run)
    for s in result["steps"]:
        print(f"[{'OK' if s['ok'] else 'FAIL'}] {s['name']}: {s['message']}")
    if not result["ok"]:
        print(f"Failed: {result['error']}")
        return 1
    if result["cases"]:
        md = render_md.render_markdown(result["cases"], result["story"], args.template)
        path = write_output.write_output(result["key"], args.template, md)
        print(f"Saved {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
