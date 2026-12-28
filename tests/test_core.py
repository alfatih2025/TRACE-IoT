import json, tempfile, unittest
from pathlib import Path
from trace_iot.core import analyze, collect_inputs, load_manifest
from trace_iot.storage import read_incident, replay, save_incident, verify

ROOT=Path(__file__).resolve().parents[1]

class CoreTests(unittest.TestCase):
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
