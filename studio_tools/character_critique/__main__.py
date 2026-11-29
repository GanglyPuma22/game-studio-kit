"""python -m studio_tools.character_critique: plan, prepare, check and report character critique rounds."""
import argparse
import json
import sys

from studio_tools.common import StudioError, write_json
from . import plan, rounds


def parser():
    p = argparse.ArgumentParser(prog="python -m studio_tools.character_critique", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for name, text in (("views", "write the starter view plan"), ("criteria", "write the starter criteria rows")):
        s = sub.add_parser(name, help=text)
        s.add_argument("--kind", choices=sorted(plan.KINDS), default="human")
        s.add_argument("--out", required=True)
        if name == "criteria":
            s.add_argument("--baseline", action="store_true",
                           help="add the row judged against each subject's `baseline` reference (the model before the loop)")
    s = sub.add_parser("prepare", help="snapshot stills and candidate files into a new round folder with sheets and a critic brief")
    s.add_argument("--loop", required=True, help="the loop folder; rounds are round1, round2, ... inside it")
    s.add_argument("--round", type=int, required=True)
    s.add_argument("--subjects", required=True, help="JSON: {name: {intent, references: {id: image}, candidate: [files]}}")
    s.add_argument("--raw", required=True, help="folder of stills named <subject>__<view>.png")
    s.add_argument("--criteria", required=True)
    s.add_argument("--views", required=True)
    s.add_argument("--builder", required=True, help="who built the candidate (the critic must be someone else)")
    s.add_argument("--build", required=True, help="build or content identity of what was rendered, e.g. a commit")
    s.add_argument("--capture-tool", default="", help="the capture script and its commit")
    s.add_argument("--flag", action="append", default=[], metavar="KEY=VALUE", help="a setting the capture ran with (repeatable)")
    s.add_argument("--lighting-note", default="", help="one sentence for the critic on the renderer and light used")
    for name, text in (("check", "validate the critic's critic.json for a round and write verdict.json"),):
        s = sub.add_parser(name, help=text)
        s.add_argument("--loop", required=True)
        s.add_argument("--round", type=int, required=True)
        s.add_argument("--round-cap", type=int, default=10)
        s.add_argument("--stall-rounds", type=int, default=None)
    s = sub.add_parser("status", help="list the checked rounds of a loop and the best one so far")
    s.add_argument("--loop", required=True)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "views":
            write_json(args.out, plan.views(args.kind))
        elif args.command == "criteria":
            write_json(args.out, plan.criteria(args.kind, args.baseline))
        elif args.command == "prepare":
            flags = {}
            for item in args.flag:
                key, sep, value = item.partition("=")
                if not sep or not key:
                    raise StudioError("--flag takes KEY=VALUE")
                flags[key] = value
            root = rounds.prepare(args.loop, args.round, rounds.load_subjects(args.subjects), args.raw,
                                  rounds.load_criteria(args.criteria), rounds.load_views(args.views), args.builder, args.build,
                                  args.capture_tool, flags, args.lighting_note)
            print(json.dumps({"round": str(root), "brief": str(root / "brief.md"), "answer": str(root / "critic.json")}, indent=2))
        elif args.command == "check":
            verdict, errors = rounds.check(args.loop, args.round, args.round_cap, args.stall_rounds)
            print(json.dumps(verdict, indent=2))
            return 2 if errors else 0 if verdict["result"] == "pass" else 1
        elif args.command == "status":
            print(json.dumps(rounds.status(args.loop), indent=2))
    except (StudioError, RuntimeError) as exc:
        print(f"character_critique: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
