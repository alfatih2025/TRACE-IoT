"""Local incident bundles and comparison helpers."""
from __future__ import annotations
import json, uuid
from datetime import datetime, timezone
from pathlib import Path
from .core import analyze, collect_inputs, load_manifest

def root_dir() -> Path: return Path.cwd()/".trace-iot"/"incidents"
def save_incident(result: dict, root: Path|None=None) -> dict:
    root=root or root_dir(); root.mkdir(parents=True,exist_ok=True)
    incident_id="INC-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+uuid.uuid4().hex[:8]
    result["incident_id"]=incident_id; dest=root/incident_id; dest.mkdir()
    (dest/"incident.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return result
def read_incident(incident_id: str, root: Path|None=None) -> dict:
    p=Path(incident_id)
    if p.is_dir(): file=p/"incident.json"
    else: file=(root or root_dir())/incident_id/"incident.json"
    if not file.is_file(): raise ValueError(f"Incident not found: {incident_id}")
    return json.loads(file.read_text(encoding="utf-8"))
def replay(incident_id: str, root: Path|None=None) -> dict:
    old=read_incident(incident_id,root)
    result=analyze(old.get("manifest"),old.get("evidence",[]),old.get("inputs",[]),old.get("parse_warnings",[]),old.get("analysis_config",{}),old.get("ai_model"))
    result["replayed_from"]=old["incident_id"]
    return save_incident(result,root)
def verify(before: dict, after: dict) -> dict:
    b={x["rule_id"]:x["status"] for x in before.get("findings",[])}; a={x["rule_id"]:x["status"] for x in after.get("findings",[])}
    checks=[]
    for rule in sorted(set(b)|set(a)):
        bs=b.get(rule,"not_run"); ass=a.get(rule,"not_run")
        state="resolved" if bs=="failed" and ass=="passed" else "persistent" if bs=="failed" and ass=="failed" else "new" if bs!="failed" and ass=="failed" else "inconclusive" if ass=="inconclusive" or bs=="not_run" or ass=="not_run" else "passed"
        checks.append({"rule_id":rule,"baseline_status":bs,"after_status":ass,"status":state})
    status="failed" if any(c["status"] in {"persistent","new"} for c in checks) else "inconclusive" if any(c["status"]=="inconclusive" for c in checks) else "passed"
    return {"verification_id":"V-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),"baseline_incident_id":before.get("incident_id"),"after_incident_id":after.get("incident_id"),"status":status,"checks":checks,"limitations":["Verification compares enabled rule outcomes; it does not prove physical repair or unobserved behavior."]}
