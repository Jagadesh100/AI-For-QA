"""CLI trigger: python run.py SCRUM-1 [--dry-run] | python run.py --test-connections"""
import argparse
import sys

from tools import env_store, groq_client, jira_client, pipeline


def main(argv=None):
    parser = argparse.ArgumentParser(description="Create a test plan from a Jira ID.")
    parser.add_argument("key", nargs="?", help="Jira ID, e.g. SCRUM-1")
    parser.add_argument("--dry-run", action="store_true", help="fetch + build prompt only, no Groq call")
    parser.add_argument("--test-connections", action="store_true", help="test Jira and Groq credentials")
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
        parser.error("provide a Jira ID or --test-connections")
    result = pipeline.run(args.key, cfg=cfg, dry_run=args.dry_run)
    for s in result["steps"]:
        print(f"[{'OK' if s['ok'] else 'FAIL'}] {s['name']}: {s['message']}")
    if result["ok"]:
        print(f"Done. {result['path'] or '(dry run, nothing written to output/)'}")
        return 0
    print(f"Failed: {result['error']}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
