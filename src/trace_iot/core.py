"""Core parsing, manifest validation, deterministic analysis, and reports."""
from __future__ import annotations
import csv, hashlib, json, math, re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import yaml
from . import __version__, RULESET_VERSION
from .ai_model import AI_RULE_VERSION, model_snapshot, score_events, validate_model

SEVERITIES = {"info", "warning", "error", "critical", "unknown"}
TIMESTAMP_RE = re.compile(r"(?P<ts>\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)?)")
SECRET_RE = re.compile(r"(?i)\b(password|passwd|token|secret|api[_-]?key|authorization)\b([\s\"']*[:=][\s\"']*)([^\s,;\"']+)")

def _finite_number(value: Any) -> bool:
    if isinstance(value,bool) or not isinstance(value,(int,float)): return False
    try: return math.isfinite(float(value))
    except (OverflowError,ValueError): return False

def redact(value: Any) -> Any:
    if isinstance(value, str): return SECRET_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED]", value)
    if isinstance(value, dict): return {k: ("[REDACTED]" if re.search(r"(?i)(password|token|secret|api[_-]?key|authorization)", str(k)) else redact(v)) for k,v in value.items()}
    if isinstance(value, list): return [redact(v) for v in value]
    return value

def load_manifest(path: str | Path) -> dict:
    p = Path(path)
    try:
        with p.open(encoding="utf-8") as f: data = yaml.safe_load(f)
    except yaml.YAMLError as e: raise ValueError(f"Invalid YAML in {p}: {e}") from e
    if not isinstance(data, dict): raise ValueError("Manifest root must be a mapping")
    errors=[]
    if str(data.get("schema_version", "")) != "1.0": errors.append("schema_version must be '1.0'")
    if not isinstance(data.get("project"), dict) or not isinstance(data["project"].get("name"), str) or not data["project"].get("name", "").strip(): errors.append("project.name must be a non-empty string")
    elif data["project"].get("timezone"):
        try:
            from zoneinfo import ZoneInfo
            if not isinstance(data["project"]["timezone"], str): raise TypeError
            ZoneInfo(data["project"]["timezone"])
        except Exception: errors.append(f"project.timezone is not a recognized IANA timezone: {data['project']['timezone']}")
    for key in ("components", "links"):
        if key in data and not isinstance(data[key], list): errors.append(f"{key} must be a list")
    ids=set()
    component_list=data.get("components", []) if isinstance(data.get("components", []), list) else []
    for i,c in enumerate(component_list):
        if not isinstance(c,dict) or not isinstance(c.get("id"),str) or not c.get("id") or not isinstance(c.get("type"),str) or not c.get("type"): errors.append(f"components[{i}] requires non-empty string id and type"); continue
        if c["id"] in ids: errors.append(f"components[{i}].id duplicates {c['id']}")
        ids.add(c["id"])
        r=c.get("expected_range")
        if r is not None and (not isinstance(r,dict) or not _finite_number(r.get("min")) or not _finite_number(r.get("max")) or r["min"]>r["max"]): errors.append(f"components[{i}].expected_range needs numeric min <= max")
    link_list=data.get("links", []) if isinstance(data.get("links", []), list) else []
    for i,link in enumerate(link_list):
        if not isinstance(link,dict) or any(not isinstance(link.get(k),str) or not link.get(k) for k in ("from","to","kind")): errors.append(f"links[{i}] requires non-empty string from, to, and kind"); continue
        for endpoint in ("from","to"):
            if not isinstance(link[endpoint],str) or link[endpoint] not in ids: errors.append(f"links[{i}].{endpoint} references unknown component {link[endpoint]!r}")
    telemetry=data.get("telemetry",{})
    if not isinstance(telemetry,dict): errors.append("telemetry must be a mapping")
    else:
        if "expected_interval_seconds" in telemetry and (not _finite_number(telemetry["expected_interval_seconds"]) or telemetry["expected_interval_seconds"]<=0): errors.append("telemetry.expected_interval_seconds must be a positive number")
        if "tolerance_seconds" in telemetry and (not _finite_number(telemetry["tolerance_seconds"]) or telemetry["tolerance_seconds"]<0): errors.append("telemetry.tolerance_seconds must be a non-negative number")
        if "max_rate_of_change" in telemetry and (not _finite_number(telemetry["max_rate_of_change"]) or telemetry["max_rate_of_change"]<=0): errors.append("telemetry.max_rate_of_change must be a positive number")
        if "required_fields" in telemetry and (not isinstance(telemetry["required_fields"],list) or any(not isinstance(field,str) or not field for field in telemetry["required_fields"])): errors.append("telemetry.required_fields must be a list of non-empty strings")
    if errors: raise ValueError("Manifest validation failed:\n- " + "\n- ".join(errors))
    data.setdefault("components",[]); data.setdefault("links",[]); data.setdefault("telemetry",{})
    return data

def _timestamp(raw: Any, timezone_name: str | None) -> tuple[str|None,str]:
    if raw is None or raw == "": return None,"missing"
    try:
        dt=datetime.fromisoformat(str(raw).replace("Z","+00:00"))
        if dt.tzinfo is None:
            from zoneinfo import ZoneInfo
            dt=dt.replace(tzinfo=ZoneInfo(timezone_name) if timezone_name else timezone.utc)
            quality="inferred"
        else: quality="source"
        return dt.isoformat(),quality
    except (ValueError, TypeError): return None,"missing"

def _event(raw: Any, source: Path, line: int, source_type: str, timezone_name: str|None, fields: dict|None=None) -> dict:
    fields=fields or {}
    if isinstance(raw,dict):
        ts=raw.get("timestamp",raw.get("time",raw.get("ts")))
        msg=raw.get("message",raw.get("payload",raw.get("event",json.dumps(raw,ensure_ascii=False))))
        typ=raw.get("event_type",raw.get("type", "telemetry" if "value" in raw else "event"))
        comp=raw.get("component_id",raw.get("device_id",raw.get("device")))
        sev=str(raw.get("severity",raw.get("level","unknown"))).lower()
        attrs={k:v for k,v in raw.items() if k not in {"timestamp","time","ts","message","event","event_type","type","component_id","device_id","device","severity","level"}}
    else:
        text=str(raw); match=TIMESTAMP_RE.search(text); ts=match.group("ts") if match else None
        msg=text; typ="log"; comp=None; sev="unknown"; attrs={}
        low=text.lower()
        if any(s in low for s in ("publish failed","publish failure","mqtt error")): typ="mqtt_publish_failed"; sev="error"
        elif any(s in low for s in ("disconnect","connection lost","reconnect")): typ="connection_event"; sev="warning"
        elif re.search(r"\b(error|failed|failure|exception)\b",low): sev="error"
        elif re.search(r"\b(warn|warning)\b",low): sev="warning"
    timestamp,quality=_timestamp(ts,timezone_name)
    for key in ("value","reading","measurement"):
        if isinstance(attrs.get(key),str):
            try: attrs[key]=float(attrs[key]) if "." in attrs[key] else int(attrs[key])
            except ValueError: pass
    if sev not in SEVERITIES: sev="unknown"
    clean=redact(msg); source_rel=str(source)
    eid="E-"+hashlib.sha256(f"{source_rel}:{line}:{raw}".encode()).hexdigest()[:12]
    return {"event_id":eid,"timestamp":timestamp,"timestamp_quality":quality,"source_type":source_type,"source_file":source_rel,"source_line":line,"component_id":comp,"event_type":str(typ),"severity":sev,"message":str(clean),"attributes":redact(attrs),"raw_record":redact(raw)}

def import_file(path: str|Path, timezone_name: str|None=None) -> tuple[list[dict],dict,list[str]]:
    p=Path(path); ext=p.suffix.lower(); events=[]; warnings=[]; skipped=0
    if not p.is_file(): raise ValueError(f"Input is not a file: {p}")
    source_type="telemetry_csv" if ext==".csv" else ("mqtt_export" if "mqtt" in p.name.lower() else "json_events" if ext in (".json",".jsonl") else "text_log")
    try:
        if ext==".csv":
            with p.open(newline="",encoding="utf-8-sig") as f:
                for line,row in enumerate(csv.DictReader(f),2):
                    if not row: skipped+=1; continue
                    events.append(_event(row,p,line,source_type,timezone_name))
        elif ext==".jsonl":
            with p.open(encoding="utf-8") as f:
                for line,text in enumerate(f,1):
                    if not text.strip(): skipped+=1; continue
                    try: obj=json.loads(text)
                    except json.JSONDecodeError as e: skipped+=1; warnings.append(f"{p}:{line}: malformed JSON: {e.msg}"); continue
                    events.append(_event(obj,p,line,source_type,timezone_name))
        elif ext==".json":
            obj=json.loads(p.read_text(encoding="utf-8")); rows=obj if isinstance(obj,list) else obj.get("events",[obj]) if isinstance(obj,dict) else None
            if rows is None: raise ValueError("JSON root must be an object or array")
            for line,row in enumerate(rows,1): events.append(_event(row,p,line,source_type,timezone_name))
        else:
            with p.open(encoding="utf-8",errors="replace") as f:
                for line,text in enumerate(f,1):
                    if text.strip(): events.append(_event(text.rstrip("\n"),p,line,source_type,timezone_name))
                    else: skipped+=1
    except (OSError,json.JSONDecodeError,csv.Error) as e: raise ValueError(f"Could not read {p}: {e}") from e
    return events,{"parsed":len(events),"skipped":skipped,"malformed":len(warnings)},warnings

def collect_inputs(inputs: list[str], timezone_name: str|None=None) -> tuple[list[dict],list[dict],list[str]]:
    all_events=[]; summaries=[]; warnings=[]
    paths=[]
    for item in inputs:
        p=Path(item)
        if p.is_dir(): paths.extend(sorted(x for x in p.rglob("*") if x.is_file() and x.suffix.lower() in {".txt",".log",".json",".jsonl",".csv"}))
        elif p.is_file(): paths.append(p)
        else: warnings.append(f"Input not found: {p}")
    if not paths: warnings.append("No supported evidence files were found.")
    for p in paths:
        try:
            ev,summary,warn=import_file(p,timezone_name); all_events.extend(ev)
            summary["sha256"]=hashlib.sha256(p.read_bytes()).hexdigest()
            summaries.append({"file":str(p),**summary}); warnings.extend(warn)
        except ValueError as e: summaries.append({"file":str(p),"parsed":0,"skipped":0,"malformed":1}); warnings.append(str(e))
    return all_events,summaries,warnings

def analyze(manifest: dict|None, events: list[dict], inputs: list[dict], warnings: list[str], config: dict|None=None, ai_model: dict|None=None) -> dict:
    config=config or {}; findings=[]; checks=[]; project=(manifest or {}).get("project",{}); telemetry=(manifest or {}).get("telemetry",{}); components=(manifest or {}).get("components",[])
    def add(rule,status,title,summary,severity,refs,params,limitations):
        fid=f"F-{len(findings)+1:04d}"; component=params.get("component_id",params.get("sensor")); finding={"finding_id":fid,"rule_id":rule,"rule_version":"1.0.0","status":status,"severity":severity,"title":title,"summary":summary,"component_ids":[component] if component else [],"evidence_refs":refs,"parameters":params,"limitations":limitations}; findings.append(finding)
        checks.append({"rule_id":rule,"status":status,"finding_id":fid,"parameters":params})
    # MQTT errors and reconnect loops
    errors=[e for e in events if e["event_type"]=="mqtt_publish_failed" or ("mqtt" in e["message"].lower() and any(w in e["message"].lower() for w in ("fail","error","timeout")))]
    add("mqtt.publish_failure_seen","failed" if errors else "passed","MQTT publish failures","Imported evidence contains MQTT publish failure records." if errors else "No MQTT publish failure was detected in imported evidence.","error" if errors else "info",[e["event_id"] for e in errors],{},["Absence in supplied files does not prove successful delivery."])
    reconnect=[e for e in events if any(k in e["message"].lower() for k in ("reconnect","connection lost","disconnected","disconnect"))]
    max_reconnect=int(config.get("reconnect_threshold",3)); add("network.reconnect_pattern","failed" if len(reconnect)>=max_reconnect else "passed" if events else "inconclusive","Repeated connection events",f"Observed {len(reconnect)} connection event(s); threshold is {max_reconnect}.","warning" if len(reconnect)>=max_reconnect else "info",[e["event_id"] for e in reconnect],{"threshold":max_reconnect},["Log wording and capture duration affect this count."])
    # Timestamp inversions in source order
    bysource={}
    for e in events:
        if e["timestamp"] and e["timestamp_quality"]=="source": bysource.setdefault(e["source_file"],[]).append(e)
    inversions=[]
    for vals in bysource.values():
        for a,b in zip(vals,vals[1:]):
            if b["timestamp"]<a["timestamp"]: inversions.extend((a,b))
    add("time.timestamp_order_conflict","failed" if inversions else "passed" if events else "inconclusive","Timestamp order conflicts","Source records contain a timestamp that moves backwards." if inversions else "No backwards source timestamp was detected.","warning" if inversions else "info",list(dict.fromkeys(e["event_id"] for e in inversions)),{},["Clock quality and source ordering are not independently verified."])
    # Telemetry grouped by component and sensor-ish identifier
    samples=[e for e in events if any(k in e["attributes"] for k in ("value","reading","measurement"))]
    if samples:
        for c in components:
            r=c.get("expected_range")
            if not r: continue
            matched=[e for e in samples if e.get("component_id")==c["id"] or e["attributes"].get("sensor_id")==c["id"]]
            bad=[]
            for e in matched:
                val=next((e["attributes"].get(k) for k in ("value","reading","measurement") if k in e["attributes"]),None)
                if _finite_number(val) and (val<r["min"] or val>r["max"]): bad.append(e)
            add("telemetry.value_out_of_range","failed" if bad else "passed" if matched else "inconclusive",f"Value range: {c['id']}",f"{len(bad)} of {len(matched)} readings fall outside [{r['min']}, {r['max']}].","warning" if bad else "info",[e["event_id"] for e in bad or matched],{"minimum":r["min"],"maximum":r["max"],"component_id":c["id"]},["Configured range is project-specific and does not establish sensor failure."])
        groups={}
        for e in samples: groups.setdefault(e["attributes"].get("sensor_id") or e.get("component_id") or "unknown",[]).append(e)
        for sensor,vals in groups.items():
            vv=[next((e["attributes"].get(k) for k in ("value","reading","measurement") if k in e["attributes"]),None) for e in vals]
            threshold=int(config.get("constant_min_samples",5)); same=len(vv)>=threshold and len({str(x) for x in vv})==1
            add("telemetry.constant_value","failed" if same else "passed" if len(vv)>=threshold else "inconclusive",f"Constant telemetry: {sensor}",f"{len(vv)} samples; constant-value threshold is {threshold}.","warning" if same else "info",[e["event_id"] for e in vals],{"minimum_samples":threshold,"sensor":sensor},["A stable reading can be valid; this check does not prove a stuck sensor."])
            invalid=[e for e in vals if not _finite_number(next((e["attributes"].get(k) for k in ("value","reading","measurement") if k in e["attributes"]),None))]
            add("telemetry.invalid_value","failed" if invalid else "passed",f"Invalid telemetry values: {sensor}",f"{len(invalid)} sample(s) are missing or non-numeric.","warning" if invalid else "info",[e["event_id"] for e in invalid],{"sensor":sensor},["Numeric strings are currently treated as invalid values."])
            expected=telemetry.get("expected_interval_seconds")
            ts_events=sorted((e for e in vals if e["timestamp"]),key=lambda e:datetime.fromisoformat(e["timestamp"]))
            if expected:
                try:
                    times=[datetime.fromisoformat(e["timestamp"]) for e in ts_events]
                    tolerance=float(telemetry.get("tolerance_seconds",0)); gaps=[]
                    for left,right in zip(times,times[1:]):
                        if (right-left).total_seconds()>float(expected)+tolerance: gaps.append((left,right))
                    refs=[e["event_id"] for e in ts_events] if gaps else [e["event_id"] for e in ts_events]
                    add("telemetry.missing_interval","failed" if gaps else "passed" if len(times)>=2 else "inconclusive",f"Telemetry interval: {sensor}",f"{len(gaps)} gap(s) exceed {expected}s + {tolerance}s tolerance.","warning" if gaps else "info",refs,{"expected_interval_seconds":expected,"tolerance_seconds":tolerance,"gap_count":len(gaps)},["Only observed timestamps are checked; the capture window boundaries are unknown."])
                except (TypeError,ValueError):
                    add("telemetry.missing_interval","inconclusive",f"Telemetry interval: {sensor}","Configured interval or timestamps could not be evaluated.","unknown",[e["event_id"] for e in ts_events],{"expected_interval_seconds":expected},["Use a positive numeric interval and valid timestamps."])
            max_rate=telemetry.get("max_rate_of_change")
            if max_rate is not None:
                timed_values=[]
                for e in vals:
                    value=next((e["attributes"].get(k) for k in ("value","reading","measurement") if k in e["attributes"]),None)
                    if e.get("timestamp") and _finite_number(value): timed_values.append((datetime.fromisoformat(e["timestamp"]),float(value),e))
                timed_values.sort(key=lambda x:x[0]); jumps=[]
                for previous,current in zip(timed_values,timed_values[1:]):
                    elapsed=(current[0]-previous[0]).total_seconds()
                    if elapsed>0 and abs(current[1]-previous[1])/elapsed>float(max_rate): jumps.extend((previous[2],current[2]))
                add("telemetry.rate_of_change","failed" if jumps else "passed" if len(timed_values)>=2 else "inconclusive",f"Telemetry rate of change: {sensor}",f"{len(jumps)//2} adjacent sample pair(s) exceed the configured rate {max_rate} per second.","warning" if jumps else "info",list(dict.fromkeys(e["event_id"] for e in jumps)) or [x[2]["event_id"] for x in timed_values],{"maximum_rate_per_second":max_rate,"sensor":sensor},["Requires comparable numeric units and timestamps; this check does not identify the physical cause."])
    else:
        add("telemetry.samples_available","inconclusive","Telemetry samples unavailable","No normalized numeric telemetry samples were found.","unknown",[],{},["Provide JSON/CSV records with value, reading, or measurement fields."])
    # malformed payloads where raw payload is a string expected as JSON or explicitly marked
    malformed=[]; missing=[]
    required=(manifest or {}).get("telemetry",{}).get("required_fields",[])
    for e in events:
        payload=e["attributes"].get("payload")
        if isinstance(payload,str):
            try: obj=json.loads(payload)
            except json.JSONDecodeError: malformed.append(e); continue
        elif isinstance(payload,dict): obj=payload
        else: obj=None
        if required and isinstance(obj,dict) and any(k not in obj for k in required): missing.append(e)
    add("mqtt.malformed_payload","failed" if malformed else "passed" if events else "inconclusive","Malformed JSON payloads",f"{len(malformed)} payload(s) were not valid JSON.","warning" if malformed else "info",[e["event_id"] for e in malformed],{},["Only string values in a payload field are checked."])
    if required: add("mqtt.required_field_missing","failed" if missing else "passed" if events else "inconclusive","Required payload fields",f"Required fields: {', '.join(required)}; {len(missing)} event(s) are missing at least one.","warning" if missing else "info",[e["event_id"] for e in missing],{"required_fields":required},["Payload schemas beyond required field presence are not validated."])
    correlations=[]
    by_component={}
    for e in events:
        if e.get("component_id"): by_component.setdefault(e["component_id"],[]).append(e)
    for link in (manifest or {}).get("links",[]):
        left=by_component.get(link.get("from"),[]); right=by_component.get(link.get("to"),[])
        shared=[]
        for a in left:
            aid=next((a["attributes"].get(k) for k in ("message_id","correlation_id","packet_id") if a["attributes"].get(k) is not None),None)
            if aid is None: continue
            for b in right:
                bid=next((b["attributes"].get(k) for k in ("message_id","correlation_id","packet_id") if b["attributes"].get(k) is not None),None)
                if bid is not None and str(aid)==str(bid): shared.append({"from_event":a["event_id"],"to_event":b["event_id"],"identifier":str(aid)})
        if shared: state="correlated"; method="shared_identifier"
        else:
            window=float(config.get("correlation_window_seconds",30)); approx=[]
            ltimed=[e for e in left if e.get("timestamp")]; rtimed=[e for e in right if e.get("timestamp")]
            for a in ltimed:
                for b in rtimed:
                    delta=abs((datetime.fromisoformat(a["timestamp"])-datetime.fromisoformat(b["timestamp"])).total_seconds())
                    if delta<=window: approx.append({"from_event":a["event_id"],"to_event":b["event_id"],"time_delta_seconds":delta})
            if approx: state="approximate"; method="manifest_link_and_timestamp_window"; shared=approx
            elif not ltimed or not rtimed: state="insufficient_evidence"; method="none"
            else: state="unmatched"; method="timestamp_window_no_pair"
        correlations.append({"from_component":link.get("from"),"to_component":link.get("to"),"link_kind":link.get("kind"),"status":state,"method":method,"matches":shared,"evidence_refs":[e["event_id"] for e in left+right]})
    if ai_model is not None:
        validate_model(ai_model)
        for model_finding in score_events(ai_model, events):
            finding_id=f"F-{len(findings)+1:04d}"
            finding={"finding_id":finding_id,"rule_version":AI_RULE_VERSION,**model_finding}
            findings.append(finding)
            checks.append({"rule_id":finding["rule_id"],"status":finding["status"],"finding_id":finding_id,"parameters":finding["parameters"]})
    status="failed" if any(f["status"]=="failed" for f in findings) else "inconclusive" if not events or any(f["status"]=="inconclusive" for f in findings) else "passed"
    hypotheses=[]
    if errors: hypotheses.append({"hypothesis_id":"H-0001","statement":"Device-to-broker publishing may be interrupted.","affected_layer":"device_to_broker","confidence_label":"moderate","confidence_explanation":"A publish failure appears in supplied logs; broker receipt evidence is needed to establish impact.","supporting_finding_ids":[f["finding_id"] for f in findings if f["rule_id"]=="mqtt.publish_failure_seen"],"contradicting_finding_ids":[],"missing_evidence":["Broker receipt records correlated by message ID and time."],"next_checks":["Compare device publish records with broker receipt logs for the same capture window."]})
    return {"schema_version":"1.0","project":project.get("name","unknown"),"incident_id":None,"analysis_status":status,"analysis_scope":"offline evidence analysis","engine_version":__version__,"ruleset_version":RULESET_VERSION,"created_at":datetime.now(timezone.utc).isoformat(),"manifest":redact(manifest) if manifest else None,"analysis_config":redact(config),"ai_model":model_snapshot(ai_model) if ai_model else None,"inputs":inputs,"parse_warnings":warnings,"findings":findings,"checks":checks,"correlations":correlations,"hypotheses":hypotheses,"missing_evidence":["Physical measurements and unsupplied downstream logs are not available to this analysis."],"next_checks":["Review each finding's evidence references and limitations.","Capture comparable device, broker, and backend evidence if cross-layer correlation is needed."],"evidence":events,"redaction":{"enabled":True,"policy":"credential-like values redacted in imported fields and reports"}}

def markdown_report(result: dict) -> str:
    out=[f"# TRACE-IoT Diagnostic Report — {result.get('incident_id') or 'unsaved'}","",f"- Project: {result.get('project','unknown')}",f"- Status: **{result.get('analysis_status','unknown')}**",f"- Scope: {result.get('analysis_scope','unknown')}",f"- Engine/ruleset: {result.get('engine_version')} / {result.get('ruleset_version')}","","## Input summary"]
    for item in result.get("inputs",[]): out.append(f"- `{item['file']}`: parsed {item.get('parsed',0)}, skipped {item.get('skipped',0)}, malformed {item.get('malformed',0)}")
    out += ["","## Findings"]
    for f in result.get("findings",[]): out += [f"### [{f['severity'].upper()}] {f['title']}",f"**{f['status']}** — {f['summary']}",f"Rule: `{f['rule_id']}` · Evidence: {', '.join(f['evidence_refs']) or 'none'}",f"Limitations: {'; '.join(f['limitations'])}",""]
    out += ["## Cross-layer correlation"]
    for c in result.get("correlations",[]):
        out.append(f"- `{c['from_component']}` → `{c['to_component']}` ({c['link_kind']}): **{c['status']}** via `{c['method']}`; evidence {', '.join(c['evidence_refs']) or 'none'}.")
    if not result.get("correlations"): out.append("No configured component links were available for correlation.")
    out += ["","## Evidence index"]
    for e in result.get("evidence",[]): out.append(f"- `{e['event_id']}` — `{e['source_file']}` line/record {e['source_line']}; {e.get('timestamp') or 'timestamp missing'}; {e.get('message','')}")
    out += ["## Hypotheses"]
    for h in result.get("hypotheses",[]): out += [f"- **{h['statement']}** ({h['confidence_label']}: {h['confidence_explanation']})"]
    if not result.get("hypotheses"): out.append("No root-cause hypothesis was generated from the available findings.")
    out += ["","## Missing evidence"]+[f"- {x}" for x in result.get("missing_evidence",[])]+["","## Suggested next checks"]+[f"- {x}" for x in result.get("next_checks",[])]+["","## Parse warnings"]+[f"- {x}" for x in result.get("parse_warnings",[])]
    return "\n".join(out)+"\n"
