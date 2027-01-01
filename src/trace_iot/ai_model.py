"""Small, local robust-baseline anomaly model for IoT telemetry."""
from __future__ import annotations

import json
import math
from pathlib import Path
from statistics import median
from datetime import datetime, timezone
from typing import Any

MODEL_VERSION = "0.2.0"
MODEL_TYPE = "trace_robust_baseline"
AI_RULE_VERSION = "1.0.0"
VALUE_KEYS = ("value", "reading", "measurement")


def _finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


def _value(event: dict[str, Any]) -> float | None:
    for key in VALUE_KEYS:
        raw = event.get("attributes", {}).get(key)
        if isinstance(raw, bool):
            continue
        if isinstance(raw, (int, float)):
            try:
                value = float(raw)
            except (OverflowError, ValueError):
                continue
            if math.isfinite(value):
                return value
    return None


def _sensor_id(event: dict[str, Any]) -> str:
    attrs = event.get("attributes", {})
    return str(attrs.get("sensor_id") or event.get("component_id") or "unknown")


def _quantile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * fraction
    low = math.floor(position)
    high = math.ceil(position)
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def train_model(events: list[dict[str, Any]], min_samples: int = 8, threshold: float = 3.5, training_inputs: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Fit robust per-sensor normal baselines from known-healthy readings."""
    if isinstance(min_samples, bool) or not isinstance(min_samples, int) or min_samples < 3:
        raise ValueError("min_samples must be at least 3")
    if not _finite_number(threshold) or threshold <= 0:
        raise ValueError("threshold must be a positive finite number")
    training_metadata = []
    for item in training_inputs or []:
        if not isinstance(item, dict):
            raise ValueError("training_inputs must contain input summary objects")
        digest = item.get("sha256")
        if digest is None:
            continue
        if not isinstance(digest, str) or len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest.lower()):
            raise ValueError("training input SHA-256 metadata is invalid")
        parsed = item.get("parsed", 0)
        if isinstance(parsed, bool) or not isinstance(parsed, int) or parsed < 0:
            raise ValueError("training input parsed count is invalid")
        training_metadata.append({"sha256": digest, "parsed": parsed})

    groups: dict[str, list[float]] = {}
    for event in events:
        value = _value(event)
        if value is not None:
            groups.setdefault(_sensor_id(event), []).append(value)

    sensors: dict[str, dict[str, float | int]] = {}
    too_small: list[str] = []
    for sensor, values in sorted(groups.items()):
        if len(values) < min_samples:
            too_small.append(f"{sensor} ({len(values)}/{min_samples})")
            continue
        center = median(values)
        mad = median([abs(value - center) for value in values])
        q1 = _quantile(values, 0.25)
        q3 = _quantile(values, 0.75)
        scale = 1.4826 * mad
        if scale == 0:
            scale = (q3 - q1) / 1.349
        sensors[sensor] = {
            "samples": len(values),
            "median": center,
            "mad": mad,
            "q1": q1,
            "q3": q3,
            "scale": scale,
            "minimum": min(values),
            "maximum": max(values),
        }

    if not sensors:
        details = ", ".join(too_small) if too_small else "no numeric telemetry values"
        raise ValueError(f"No sensor has enough numeric baseline samples: {details}")
    model = {
        "schema_version": "1.0",
        "model_type": MODEL_TYPE,
        "model_version": MODEL_VERSION,
        "threshold": float(threshold),
        "minimum_training_samples": min_samples,
        "sensors": sensors,
        "excluded_sensors": too_small,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "training_inputs": training_metadata,
    }
    validate_model(model)
    return model


def load_model(path: str | Path) -> dict[str, Any]:
    try:
        model = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read AI model {path}: {exc}") from exc
    validate_model(model)
    return model


def save_model(model: dict[str, Any], path: str | Path) -> None:
    validate_model(model)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(model, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def validate_model(model: Any) -> None:
    if not isinstance(model, dict) or model.get("schema_version") != "1.0":
        raise ValueError("Unsupported or invalid AI model schema")
    if model.get("model_type") != MODEL_TYPE or not isinstance(model.get("sensors"), dict):
        raise ValueError("Unsupported or invalid AI model type")
    if not isinstance(model.get("model_version"), str) or not model["model_version"]:
        raise ValueError("AI model version is missing or invalid")
    minimum = model.get("minimum_training_samples")
    if isinstance(minimum, bool) or not isinstance(minimum, int) or minimum < 3:
        raise ValueError("AI model minimum_training_samples must be an integer of at least 3")
    if not model["sensors"]:
        raise ValueError("AI model must contain at least one sensor baseline")
    excluded=model.get("excluded_sensors", [])
    if not isinstance(excluded,list) or any(not isinstance(sensor,str) for sensor in excluded):
        raise ValueError("AI model excluded_sensors must be a list of strings")
    if "trained_at" in model and (not isinstance(model["trained_at"],str) or not model["trained_at"]):
        raise ValueError("AI model trained_at must be a non-empty string")
    training_inputs=model.get("training_inputs", [])
    if not isinstance(training_inputs,list):
        raise ValueError("AI model training_inputs must be a list")
    for item in training_inputs:
        if (not isinstance(item,dict) or not isinstance(item.get("sha256"),str) or
                len(item["sha256"]) != 64 or any(char not in "0123456789abcdef" for char in item["sha256"].lower()) or
                isinstance(item.get("parsed",0),bool) or not isinstance(item.get("parsed",0),int) or item.get("parsed",0) < 0):
            raise ValueError("AI model training input metadata is invalid")
    threshold = model.get("threshold")
    if not _finite_number(threshold) or threshold <= 0:
        raise ValueError("AI model threshold must be a positive finite number")
    for sensor, baseline in model["sensors"].items():
        if not isinstance(sensor, str) or not sensor or not isinstance(baseline, dict):
            raise ValueError("AI model sensor baselines are invalid")
        samples = baseline.get("samples")
        if isinstance(samples, bool) or not isinstance(samples, int) or samples < minimum:
            raise ValueError(f"AI model baseline {sensor!r} has invalid sample count")
        for key in ("median", "mad", "q1", "q3", "scale", "minimum", "maximum"):
            value = baseline.get(key)
            if not _finite_number(value):
                raise ValueError(f"AI model baseline {sensor!r} has invalid {key}")
        if (baseline["scale"] < 0 or baseline["mad"] < 0 or
                not baseline["minimum"] <= baseline["q1"] <= baseline["median"] <= baseline["q3"] <= baseline["maximum"]):
            raise ValueError(f"AI model baseline {sensor!r} has inconsistent statistics")


def model_snapshot(model: dict[str, Any]) -> dict[str, Any]:
    """Return only supported model fields for reproducible incident storage."""
    validate_model(model)
    baseline_keys = ("samples", "median", "mad", "q1", "q3", "scale", "minimum", "maximum")
    snapshot = {
        "schema_version": model["schema_version"],
        "model_type": model["model_type"],
        "model_version": model["model_version"],
        "threshold": model["threshold"],
        "minimum_training_samples": model["minimum_training_samples"],
        "sensors": {sensor: {key: baseline[key] for key in baseline_keys} for sensor, baseline in model["sensors"].items()},
        "excluded_sensors": list(model.get("excluded_sensors", [])),
        "training_inputs": list(model.get("training_inputs", [])),
    }
    if model.get("trained_at") is not None:
        snapshot["trained_at"] = model["trained_at"]
    return snapshot


def _robust_score(value: float, baseline: dict[str, Any]) -> float:
    center = float(baseline["median"])
    scale = float(baseline["scale"])
    distance = abs(value - center)
    return distance / scale if scale > 0 else (0.0 if distance == 0 else math.inf)


def score_samples(model: dict[str, Any], events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Score each event independently; unknown sensors and invalid values are unscored."""
    validate_model(model)
    threshold = float(model["threshold"])
    scored = []
    for event in events:
        sensor = _sensor_id(event)
        value = _value(event)
        baseline = model["sensors"].get(sensor)
        if value is None:
            scored.append({"event_id": event.get("event_id"), "sensor": sensor, "label": None, "score": None, "predicted_anomaly": None, "unscored_reason": "invalid_or_missing_numeric_value"})
        elif baseline is None:
            scored.append({"event_id": event.get("event_id"), "sensor": sensor, "label": None, "score": None, "predicted_anomaly": None, "unscored_reason": "sensor_missing_from_model"})
        else:
            score = _robust_score(value, baseline)
            scored.append({"event_id": event.get("event_id"), "sensor": sensor, "value": value, "score": score if math.isfinite(score) else None, "predicted_anomaly": score >= threshold, "threshold": threshold})
    return scored


def _metrics(counts: dict[str, Any]) -> dict[str, Any]:
    tp, fp, tn, fn = (counts[key] for key in ("true_positive", "false_positive", "true_negative", "false_negative"))
    def ratio(numerator: int, denominator: int) -> float | None:
        return numerator / denominator if denominator else None
    precision = ratio(tp, tp + fp)
    recall = ratio(tp, tp + fn)
    f1_denominator = 2 * tp + fp + fn
    f1 = 2 * tp / f1_denominator if f1_denominator else None
    total = tp + fp + tn + fn
    return {"precision": precision, "recall": recall, "f1": f1, "false_positive_rate": ratio(fp, fp + tn), "accuracy": ratio(tp + tn, total)}


def evaluate_model(model: dict[str, Any], events: list[dict[str, Any]], label_column: str = "label") -> dict[str, Any]:
    """Evaluate anomaly predictions against explicit `normal`/`anomaly` labels."""
    validate_model(model)
    if not isinstance(label_column, str) or not label_column:
        raise ValueError("label_column must be a non-empty string")
    per_sensor: dict[str, dict[str, Any]] = {}
    unscored_by_reason: dict[str, int] = {}
    unscored_by_sensor: dict[str, int] = {}
    total_labeled = 0
    predictions = score_samples(model, events)
    for event, prediction in zip(events, predictions):
        attrs = event.get("attributes", {})
        raw_label = attrs.get(label_column)
        source = f"{event.get('source_file', '<event>')}:{event.get('source_line', '?')}"
        if not isinstance(raw_label, str) or raw_label.strip().lower() not in {"normal", "anomaly"}:
            raise ValueError(f"{source}: {label_column} must be 'normal' or 'anomaly'")
        total_labeled += 1
        if prediction.get("predicted_anomaly") is None:
            reason = prediction.get("unscored_reason", "unknown")
            unscored_by_reason[reason] = unscored_by_reason.get(reason, 0) + 1
            sensor = prediction.get("sensor", "unknown")
            unscored_by_sensor[sensor] = unscored_by_sensor.get(sensor, 0) + 1
            continue
        sensor = prediction["sensor"]
        counts = per_sensor.setdefault(sensor, {"true_positive": 0, "false_positive": 0, "true_negative": 0, "false_negative": 0})
        actual_anomaly = raw_label.strip().lower() == "anomaly"
        predicted_anomaly = prediction["predicted_anomaly"]
        category = ("true_positive" if predicted_anomaly else "false_negative") if actual_anomaly else ("false_positive" if predicted_anomaly else "true_negative")
        counts[category] += 1

    if total_labeled == 0:
        raise ValueError(f"No labeled evaluation events found in column {label_column!r}")
    aggregate = {key: sum(counts[key] for counts in per_sensor.values()) for key in ("true_positive", "false_positive", "true_negative", "false_negative")}
    for counts in per_sensor.values():
        counts["evaluated"] = sum(counts.values())
        counts["metrics"] = _metrics(counts)
    aggregate["evaluated"] = sum(aggregate.values())
    aggregate["labeled"] = total_labeled
    aggregate["unscored"] = total_labeled - aggregate["evaluated"]
    aggregate["metrics"] = _metrics(aggregate)
    return {
        "schema_version": "1.0",
        "model_type": model["model_type"],
        "model_version": model["model_version"],
        "trained_at": model.get("trained_at"),
        "threshold": model["threshold"],
        "label_column": label_column,
        "overall": aggregate,
        "sensors": per_sensor,
        "unscored_by_reason": unscored_by_reason,
        "unscored_by_sensor": unscored_by_sensor,
        "training_inputs": model.get("training_inputs", []),
    }


def score_events(model: dict[str, Any], events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return one evidence-linked anomaly finding per sensor baseline."""
    validate_model(model)
    grouped: dict[str, list[tuple[float, dict[str, Any]]]] = {}
    for event in events:
        value = _value(event)
        if value is not None:
            grouped.setdefault(_sensor_id(event), []).append((value, event))

    findings = []
    threshold = float(model["threshold"])
    for sensor, baseline in model["sensors"].items():
        current = grouped.get(sensor, [])
        if not current:
            findings.append({
                "rule_id": "ai.telemetry_anomaly",
                "status": "inconclusive",
                "severity": "unknown",
                "title": f"AI telemetry baseline: {sensor}",
                "summary": "No numeric readings for this sensor were found in the analyzed evidence.",
                "component_ids": [sensor] if sensor != "unknown" else [],
                "evidence_refs": [],
                "parameters": {"sensor": sensor, "model_type": model["model_type"], "model_version": model["model_version"], "threshold": threshold},
                "limitations": ["The model only covers sensors present in its training baseline."],
            })
            continue

        anomalous: list[tuple[float, dict[str, Any]]] = []
        max_score = 0.0
        center = float(baseline["median"])
        scale = float(baseline["scale"])
        for value, event in current:
            score = _robust_score(value, baseline)
            max_score = max(max_score, score)
            if score >= threshold:
                anomalous.append((score, event))

        refs = [event["event_id"] for _, event in anomalous] if anomalous else [event["event_id"] for _, event in current]
        findings.append({
            "rule_id": "ai.telemetry_anomaly",
            "status": "failed" if anomalous else "passed",
            "severity": "warning" if anomalous else "info",
            "title": f"AI telemetry anomaly: {sensor}",
            "summary": f"{len(anomalous)} of {len(current)} readings exceed robust anomaly threshold {threshold}.",
            "component_ids": [sensor] if sensor != "unknown" else [],
            "evidence_refs": refs,
            "parameters": {
                "sensor": sensor,
                "model_type": model["model_type"],
                "model_version": model["model_version"],
                "threshold": threshold,
                "baseline_samples": baseline.get("samples"),
                "baseline_median": center,
                "baseline_robust_scale": scale,
                "maximum_robust_score": max_score if math.isfinite(max_score) else "infinity",
                "anomalies_detected": len(anomalous),
                "readings_scored": len(current),
            },
            "limitations": [
                "Train with representative healthy data for each sensor and operating condition.",
                "A statistical anomaly is a signal for investigation, not proof of hardware failure.",
            ],
        })
    return findings
