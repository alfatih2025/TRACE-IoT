import json, tempfile, unittest
from pathlib import Path
from trace_iot.ai_model import evaluate_model, load_model, model_snapshot, save_model, score_events, train_model, validate_model
from trace_iot.core import analyze, collect_inputs, load_manifest
from trace_iot.storage import read_incident, replay, save_incident, verify

ROOT=Path(__file__).resolve().parents[1]

class CoreTests(unittest.TestCase):
    def test_ai_model_training_scoring_and_nested_save(self):
        values=[9.8,10.0,10.1,9.9,10.2,9.7,10.1,10.0]
        baseline=[{"event_id":f"B-{i}","component_id":"node-01","attributes":{"sensor_id":"soil-01","value":v}} for i,v in enumerate(values)]
        model=train_model(baseline)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"models"/"baseline.json"
            save_model(model,path)
            loaded=load_model(path)
        scored=score_events(loaded,[
            {"event_id":"E-normal","component_id":"node-01","attributes":{"sensor_id":"soil-01","value":10.0}},
            {"event_id":"E-anomaly","component_id":"node-01","attributes":{"sensor_id":"soil-01","value":100.0}},
        ])
        self.assertEqual(scored[0]["status"],"failed")
        self.assertEqual(scored[0]["evidence_refs"],["E-anomaly"])

    def test_ai_model_ignores_unrepresentable_integer_values(self):
        baseline=[{"event_id":f"B-{i}","component_id":"sensor-1","attributes":{"value":i}} for i in range(8)]
        events=[{"event_id":"E-huge","component_id":"sensor-1","attributes":{"value":10**1000}}]
        model=train_model(baseline)
        self.assertEqual(score_events(model,events)[0]["status"],"inconclusive")

    def test_ai_model_snapshot_and_replay_preserve_sensor_ids(self):
        values=[9.8,10.0,10.1,9.9,10.2,9.7,10.1,10.0]
        events=[{"event_id":f"E-{i}","timestamp":None,"timestamp_quality":"missing","source_type":"json_events","source_file":"sample.json","source_line":i+1,"component_id":"node-01","event_type":"telemetry","severity":"unknown","message":"","attributes":{"sensor_id":"api_key_sensor","value":v},"raw_record":{}} for i,v in enumerate(values)]
        model=train_model(events)
        result=analyze(None,events,[],[],{},model)
        self.assertIn("api_key_sensor",result["ai_model"]["sensors"])
        with tempfile.TemporaryDirectory() as d:
            saved=save_incident(result,Path(d))
            replayed=replay(saved["incident_id"],Path(d))
        self.assertEqual(replayed["ai_model"]["sensors"],result["ai_model"]["sensors"])

    def test_ai_model_evaluation_reports_metrics_and_unscored_sensors(self):
        values=[1000,1002,998,1001,999,1003,997,1000]
        baseline=[{"event_id":f"B-{i}","component_id":"node-01","attributes":{"sensor_id":"soil-01","value":v}} for i,v in enumerate(values)]
        model=train_model(baseline,training_inputs=[{"sha256":"a"*64,"parsed":8}])
        evaluation_events=[]
        for event_id, sensor, value, label in [
            ("E1","soil-01",1000,"normal"),
            ("E2","soil-01",1100,"normal"),
            ("E3","soil-01",1100,"anomaly"),
            ("E4","soil-01",1001,"anomaly"),
            ("E5","unknown-sensor",12,"anomaly"),
        ]:
            evaluation_events.append({"event_id":event_id,"component_id":"node-01","attributes":{"sensor_id":sensor,"value":value,"label":label}})
        result=evaluate_model(model,evaluation_events)
        self.assertEqual(result["overall"]["true_positive"],1)
        self.assertEqual(result["overall"]["false_positive"],1)
        self.assertEqual(result["overall"]["true_negative"],1)
        self.assertEqual(result["overall"]["false_negative"],1)
        self.assertEqual(result["overall"]["unscored"],1)
        self.assertEqual(result["overall"]["metrics"]["f1"],0.5)
        self.assertEqual(model["training_inputs"],[{"sha256":"a"*64,"parsed":8}])

    def test_ai_model_evaluation_rejects_unknown_labels(self):
        baseline=[{"event_id":f"B-{i}","component_id":"sensor-1","attributes":{"value":float(i)}} for i in range(8)]
        model=train_model(baseline)
        with self.assertRaisesRegex(ValueError,"must be 'normal' or 'anomaly'"):
            evaluate_model(model,[{"event_id":"E1","component_id":"sensor-1","attributes":{"value":1,"label":"maybe"}}])

    def test_model_snapshot_keeps_legacy_artifacts_replayable(self):
        baseline=[{"event_id":f"B-{i}","component_id":"sensor-1","attributes":{"value":float(i)}} for i in range(8)]
        model=train_model(baseline)
        model.pop("trained_at")
        model.pop("training_inputs")
        snapshot=model_snapshot(model)
        validate_model(snapshot)
        self.assertNotIn("trained_at",snapshot)

    def test_verify_compares_each_sensor_for_same_rule(self):
        before={"findings":[
            {"rule_id":"ai.telemetry_anomaly","status":"failed","component_ids":["sensor-a"]},
            {"rule_id":"ai.telemetry_anomaly","status":"passed","component_ids":["sensor-b"]},
        ]}
        after={"findings":[
            {"rule_id":"ai.telemetry_anomaly","status":"passed","component_ids":["sensor-a"]},
            {"rule_id":"ai.telemetry_anomaly","status":"failed","component_ids":["sensor-b"]},
        ]}
        result=verify(before,after)
        self.assertEqual(result["status"],"failed")
        states={tuple(item.get("component_ids",[])):item["status"] for item in result["checks"]}
        self.assertEqual(states[("sensor-a",)],"resolved")
        self.assertEqual(states[("sensor-b",)],"new")

    def test_manifest_validation_checks_tolerance_and_unhashable_ids(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"manifest.yaml"
            path.write_text('schema_version: "1.0"\nproject:\n  name: demo\ncomponents:\n  - id: [bad]\n    type: sensor\ntelemetry:\n  expected_interval_seconds: 10\n  tolerance_seconds: invalid\n',encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"Manifest validation failed"):
                load_manifest(path)

    def test_manifest_and_sample_analysis(self):
        manifest=load_manifest(ROOT/"examples/projects/trace-iot.yaml")
        events,inputs,warnings=collect_inputs([str(ROOT/"examples/logs")],"Asia/Jakarta")
        result=analyze(manifest,events,inputs,warnings)
        rules={f["rule_id"] for f in result["findings"]}
        self.assertIn("mqtt.publish_failure_seen",rules)
        self.assertIn("telemetry.value_out_of_range",rules)
        self.assertEqual(result["analysis_status"],"failed")

    def test_jsonl_partial_parse_and_redaction(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"events.jsonl"
            p.write_text('{"timestamp":"2026-01-01T00:00:00Z","message":"token=abcd","value":1}\nnope\n',encoding="utf-8")
            events,summary,warnings=collect_inputs([str(p)])
            self.assertEqual(len(events),1); self.assertEqual(summary[0]["malformed"],1)
            self.assertIn("[REDACTED]",events[0]["message"]); self.assertEqual(len(warnings),1)

    def test_incident_replay_and_verify(self):
        before={"incident_id":"INC-before","findings":[{"rule_id":"r","status":"failed"}]}
        after={"incident_id":"INC-after","findings":[{"rule_id":"r","status":"passed"}]}
        self.assertEqual(verify(before,after)["status"],"passed")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); saved=save_incident({"findings":[],"evidence":[],"inputs":[],"parse_warnings":[],"manifest":{"project":{"name":"preserved"}},"analysis_config":{"constant_min_samples":9}},root)
            self.assertEqual(read_incident(saved["incident_id"],root)["incident_id"],saved["incident_id"])
            rerun=replay(saved["incident_id"],root)
            self.assertEqual(rerun["replayed_from"],saved["incident_id"])
            self.assertEqual(rerun["project"],"preserved")
            self.assertEqual(rerun["analysis_config"]["constant_min_samples"],9)

if __name__=="__main__": unittest.main()
