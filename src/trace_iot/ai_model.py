"""Small, local robust-baseline anomaly model for IoT telemetry."""
from __future__ import annotations

import json
import math
from pathlib import Path
from statistics import median
from typing import Any

MODEL_VERSION = "0.1.0"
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


def train_model(events: list[dict[str, Any]], min_samples: int = 8, threshold: float = 3.5) -> dict[str, Any]:
    """Fit robust per-sensor normal baselines from known-healthy readings."""
    if isinstance(min_samples, bool) or not isinstance(min_samples, int) or min_samples < 3:
        raise ValueError("min_samples must be at least 3")
    if not _finite_number(threshold) or threshold <= 0:
        raise ValueError("threshold must be a positive finite number")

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
    return {
        "schema_version": model["schema_version"],
        "model_type": model["model_type"],
        "model_version": model["model_version"],
        "threshold": model["threshold"],
        "minimum_training_samples": model["minimum_training_samples"],
        "sensors": {sensor: {key: baseline[key] for key in baseline_keys} for sensor, baseline in model["sensors"].items()},
        "excluded_sensors": list(model.get("excluded_sensors", [])),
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
            distance = abs(value - center)
            score = distance / scale if scale > 0 else (0.0 if distance == 0 else math.inf)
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
