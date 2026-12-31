"""Command line entry point."""
import argparse
import json
from pathlib import Path
import sys
from . import __version__
from .fixtures import scenario
from .runner import run, send_local, require_local_url
from .demo import DemoBot

def main(argv=None):
    cli = argparse.ArgumentParser(prog="python -m bottestkit", description="Replay synthetic bot updates in local tests.")
    cli.add_argument("--version", action="version", version=__version__)
    commands = cli.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="Run the included fictional bot entirely in memory")
    demo.add_argument("--platform", choices=["telegram","max","custom","all"], default="all")
    export = commands.add_parser("fixtures", help="Print sample scenario as JSON")
    export.add_argument("platform", choices=["telegram","max","custom"])
    replay = commands.add_parser("replay", help="POST test updates to a loopback webhook endpoint")
    replay.add_argument("scenario", type=Path)
    replay.add_argument("--url", required=True)
    replay.add_argument("--timeout", type=float, default=3.0)
    replay.add_argument("--report", type=Path, help="Write a JSON result summary to a new file")
    ui = commands.add_parser("ui", help="Open the loopback-only browser UI")
    ui.add_argument("--port", type=int, default=8766)
    args = cli.parse_args(argv)
    try:
        if args.command == "ui":
            from .web import launch
            launch(args.port)
            return 0
        if args.command == "fixtures":
            print(json.dumps(scenario(args.platform), indent=2, ensure_ascii=False))
            return 0
        if args.command == "demo":
            platforms = ("telegram","max","custom") if args.platform == "all" else (args.platform,)
            results = [run(scenario(p), DemoBot()) for p in platforms]
        else:
            require_local_url(args.url)
            if not 0 < args.timeout <= 60:
                raise ValueError("Timeout must be greater than zero and at most 60 seconds")
            if args.report and args.report.exists():
                raise ValueError("Report path already exists; choose a fresh path")
            if args.scenario.stat().st_size > 1_048_576:
                raise ValueError("Scenario exceeds one MiB")
            doc = json.loads(args.scenario.read_text(encoding="utf-8"))
            results = [run(doc, lambda p: send_local(args.url, p, args.timeout))]
            if args.report:
                with args.report.open("x", encoding="utf-8") as file:
                    json.dump(results[0], file, indent=2, ensure_ascii=False)
        for report in results:
            print(f"{report['platform'].upper()}:")
            for step in report["steps"]:
                label = "PASS" if step["passed"] else "FAIL"
                print(f"  {label} {step['name']} ({step['duration_ms']} ms)")
                for failure in step["failures"]:
                    print(f"       {failure}")
            print(f"  {report['passed']} passed, {report['failed']} failed")
        return int(any(r["failed"] for r in results))
    except (OSError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
