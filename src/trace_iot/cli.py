"""Command-line interface."""
from __future__ import annotations
import argparse, json, shutil, sys
from pathlib import Path
from sys import prefix
from . import __version__
from .ai_model import evaluate_model, load_model, save_model, train_model
from .core import analyze, collect_inputs, load_manifest, markdown_report
from .storage import read_incident, replay, save_incident, verify

def _write_report(result: dict, fmt: str, output: str|None) -> None:
    content=json.dumps(result,indent=2,ensure_ascii=False)+"\n" if fmt=="json" else markdown_report(result)
    if output: Path(output).write_text(content,encoding="utf-8")
    else: print(content,end="")

def build_parser() -> argparse.ArgumentParser:
    p=argparse.ArgumentParser(prog="trace-iot",description="Local-first, evidence-based IoT diagnostics")
    p.add_argument("--version",action="version",version=f"trace-iot {__version__}")
    sub=p.add_subparsers(dest="command",required=True)
    q=sub.add_parser("init",help="create a starter project manifest"); q.add_argument("--path",default="trace-iot.yaml")
    q=sub.add_parser("validate",help="validate a project manifest"); q.add_argument("manifest")
    q=sub.add_parser("train-model",help="train a local anomaly baseline from known-healthy telemetry"); q.add_argument("--input",nargs="+",required=True); q.add_argument("--project"); q.add_argument("--output",default="trace-iot-model.json"); q.add_argument("--min-samples",type=int,default=8); q.add_argument("--threshold",type=float,default=3.5)
    q=sub.add_parser("evaluate-model",help="evaluate a model against labeled telemetry"); q.add_argument("--model",required=True); q.add_argument("--input",nargs="+",required=True); q.add_argument("--project"); q.add_argument("--label-column",default="label"); q.add_argument("--output")
    q=sub.add_parser("analyze",help="analyze local evidence"); q.add_argument("--project"); q.add_argument("--input",nargs="+",required=True); q.add_argument("--model",help="optional model trained with train-model"); q.add_argument("--format",choices=("markdown","json"),default="markdown"); q.add_argument("--output"); q.add_argument("--save",action="store_true"); q.add_argument("--constant-min-samples",type=int,default=5); q.add_argument("--reconnect-threshold",type=int,default=3)
    q=sub.add_parser("report",help="render a saved incident"); q.add_argument("--incident",required=True); q.add_argument("--format",choices=("markdown","json"),default="markdown"); q.add_argument("--output")
    q=sub.add_parser("replay",help="re-analyze captured evidence offline"); q.add_argument("incident_id"); q.add_argument("--format",choices=("markdown","json"),default="markdown")
    q=sub.add_parser("verify",help="compare baseline and post-change incidents"); q.add_argument("--before",required=True); q.add_argument("--after",required=True); q.add_argument("--output")
    q=sub.add_parser("install-skill",help="install the canonical Agent Skill for a host"); q.add_argument("host",choices=("codex","copilot","claude")); q.add_argument("--project",default=".")
    return p

def main(argv: list[str]|None=None) -> int:
    args=build_parser().parse_args(argv)
    try:
        if args.command=="init":
            path=Path(args.path)
            if path.exists(): raise ValueError(f"Refusing to overwrite existing file: {path}")
            path.write_text('schema_version: "1.0"\nproject:\n  name: my-iot-project\n  timezone: UTC\ncomponents: []\nlinks: []\ntelemetry:\n  expected_interval_seconds: 30\n  tolerance_seconds: 5\n',encoding="utf-8")
            print(f"Created {path}"); return 0
        if args.command=="validate":
            manifest=load_manifest(args.manifest); print(f"Valid manifest: {manifest['project']['name']}"); return 0
        if args.command=="train-model":
            manifest=load_manifest(args.project) if args.project else None
            tz=manifest.get("project",{}).get("timezone") if manifest else None
            events,inputs,warnings=collect_inputs(args.input,tz)
            output=Path(args.output)
            if output.exists(): raise ValueError(f"Refusing to overwrite existing model: {output}")
            model=train_model(events,args.min_samples,args.threshold,inputs)
            save_model(model,output)
            print(f"Trained {model['model_type']} for {len(model['sensors'])} sensor(s): {output}")
            for sensor in model.get("excluded_sensors",[]):
                print(f"warning: excluded sensor without enough baseline samples: {sensor}",file=sys.stderr)
            for warning in warnings: print(f"warning: {warning}",file=sys.stderr)
            return 0
        if args.command=="evaluate-model":
            manifest=load_manifest(args.project) if args.project else None
            tz=manifest.get("project",{}).get("timezone") if manifest else None
            events,inputs,warnings=collect_inputs(args.input,tz)
            result=evaluate_model(load_model(args.model),events,args.label_column)
            result["inputs"]=inputs; result["parse_warnings"]=warnings
            output=json.dumps(result,indent=2,ensure_ascii=False)+"\n"
            Path(args.output).write_text(output,encoding="utf-8") if args.output else print(output,end="")
            for warning in warnings: print(f"warning: {warning}",file=sys.stderr)
            return 0
        if args.command=="analyze":
            manifest=load_manifest(args.project) if args.project else None
            tz=manifest.get("project",{}).get("timezone") if manifest else None
            events,inputs,warnings=collect_inputs(args.input,tz)
            ai_model=load_model(args.model) if args.model else None
            result=analyze(manifest,events,inputs,warnings,{"constant_min_samples":args.constant_min_samples,"reconnect_threshold":args.reconnect_threshold},ai_model)
            if args.save: result=save_incident(result)
            _write_report(result,args.format,args.output); return 0
        if args.command=="report": _write_report(read_incident(args.incident),args.format,args.output); return 0
        if args.command=="replay":
            result=replay(args.incident_id); _write_report(result,args.format,None); return 0
        if args.command=="verify":
            result=verify(read_incident(args.before),read_incident(args.after)); out=json.dumps(result,indent=2)+"\n"
            Path(args.output).write_text(out,encoding="utf-8") if args.output else print(out,end=""); return 0
        if args.command=="install-skill":
            repo=Path(__file__).resolve().parents[2]; source=repo/"skills"/"trace-iot"
            if not source.is_dir(): source=Path(prefix)/"share"/"trace-iot"/"skills"/"trace-iot"
            hostdir={"codex":".agents/skills/trace-iot","copilot":".github/skills/trace-iot","claude":".claude/skills/trace-iot"}[args.host]; dest=Path(args.project)/hostdir
            if not source.is_dir(): raise ValueError("Canonical skill files are missing from this installation.")
            dest.parent.mkdir(parents=True,exist_ok=True); shutil.copytree(source,dest,dirs_exist_ok=True); print(f"Installed skill to {dest}"); return 0
    except (ValueError,OSError) as e:
        print(f"trace-iot: error: {e}",file=sys.stderr); return 2
    return 1

if __name__=="__main__": raise SystemExit(main())
