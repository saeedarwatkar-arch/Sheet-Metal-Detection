import { Check, X, AlertTriangle, MinusCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import {
  AnomalyScore,
  ConfidenceBar,
  FieldRow,
  Panel,
  StatusBadge,
} from "@/components/industrial/primitives";
import type { ApiInspection } from "@/types/inspection";

export function GeometryResultPanel({ inspection }: { inspection: ApiInspection }) {
  const g = inspection.branch_outputs.geometry;
  if (!g || !g.applicable) {
    return (
      <Panel title="Geometry inspection" actions={<StatusBadge status="SKIPPED" />}>
        <p className="text-xs text-muted-foreground">
          Inactive for {inspection.category} — NEU-DET surface defect detection uses YOLO11n.
        </p>
      </Panel>
    );
  }
  return (
    <Panel
      title="Geometry inspection"
      subtitle={g.calibrated ? "Calibrated on train/good" : "Uncalibrated baseline"}
      actions={<StatusBadge status={g.status} />}
    >
      {g.checks.length > 0 ? (
        <ul className="space-y-1.5">
          {g.checks.map((c) => (
            <li key={c.label} className="flex items-center justify-between gap-2 text-xs">
              <span className="flex items-center gap-1.5">
                {c.status === "PASS" ? (
                  <Check className="size-3.5 text-pass" aria-hidden />
                ) : c.status === "WARN" ? (
                  <AlertTriangle className="size-3.5 text-review" aria-hidden />
                ) : (
                  <X className="size-3.5 text-fail" aria-hidden />
                )}
                <span className={cn(c.status === "FAIL" && "text-fail")}>{c.label}</span>
              </span>
              <span className="mono text-muted-foreground">{c.detail}</span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-xs text-muted-foreground">No geometry checks recorded.</p>
      )}
      <div className="mt-3 grid grid-cols-2 gap-x-4">
        <FieldRow label="Deviation score" value={g.score.toFixed(3)} mono />
        <FieldRow label="Latency" value={`${g.latency_ms.toFixed(1)} ms`} mono />
      </div>
    </Panel>
  );
}

export function AnomalyPanel({ inspection }: { inspection: ApiInspection }) {
  const a = inspection.branch_outputs.anomaly;
  if (!a) return null;
  return (
    <Panel
      title="Anomaly detection"
      subtitle={a.loaded ? `${a.model_name.toUpperCase()} (${a.backend})` : "Inactive"}
      actions={<StatusBadge status={a.status} />}
    >
      {a.loaded ? (
        <>
          <AnomalyScore score={a.score} threshold={a.threshold} status={a.status} />
          <div className="mt-3 grid grid-cols-2 gap-x-4">
            <FieldRow label="Map peak" value={a.amap_peak.toFixed(3)} mono />
            <FieldRow label="Latency" value={`${a.latency_ms.toFixed(1)} ms`} mono />
          </div>
        </>
      ) : (
        <p className="text-xs text-muted-foreground">{a.detail}</p>
      )}
    </Panel>
  );
}

export function YoloPanel({ inspection }: { inspection: ApiInspection }) {
  const y = inspection.branch_outputs.yolo;
  if (!y) return null;
  return (
    <Panel
      title="Defect detection"
      subtitle={`YOLO11n NEU-DET (${y.backend})`}
      actions={<StatusBadge status={y.status} />}
    >
      {!y.loaded ? (
        <div className="rounded-sm border border-review/30 bg-review-muted p-2.5 text-xs text-review">
          <div className="flex items-center gap-1.5 font-semibold">
            <MinusCircle className="size-3.5" /> Awaiting YOLO weights
          </div>
          <p className="mt-1 text-muted-foreground">{y.detail}</p>
        </div>
      ) : y.boxes.length > 0 ? (
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-x-4">
            <FieldRow label="Detections" value={`${y.boxes.length} defect(s)`} mono />
            <FieldRow label="Latency" value={`${y.latency_ms.toFixed(1)} ms`} mono />
          </div>
          <ul className="space-y-2">
            {y.boxes.map((box, idx) => (
              <li
                key={`${box.defect_class}-${idx}`}
                className="rounded-sm border border-border bg-panel p-2.5 space-y-1.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wide">
                    #{idx + 1} {box.defect_class}
                  </span>
                  <span className="mono text-xs font-semibold text-fail">
                    {(box.confidence * 100).toFixed(1)}%
                  </span>
                </div>
                <ConfidenceBar value={box.confidence} threshold={0.25} label="Confidence" />
                <div className="mono text-[10px] text-muted-foreground">
                  {box.bbox_px && box.bbox_px.length === 4
                    ? `px [${box.bbox_px.map((v) => Math.round(v)).join(", ")}] · `
                    : ""}
                  norm ({box.bbox.x.toFixed(3)}, {box.bbox.y.toFixed(3)}, {box.bbox.w.toFixed(3)}×
                  {box.bbox.h.toFixed(3)})
                </div>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <div className="space-y-1">
          <p className="text-xs text-muted-foreground">
            No NEU-DET surface defects detected above confidence threshold.
          </p>
          <FieldRow label="Latency" value={`${y.latency_ms.toFixed(1)} ms`} mono />
        </div>
      )}
    </Panel>
  );
}

export function DecisionFusionPanel({ inspection }: { inspection: ApiInspection }) {
  const f = inspection.branch_outputs.fusion;
  const statuses = f?.branch_statuses ?? { geometry: "SKIPPED", anomaly: "SKIPPED", yolo: "SKIPPED" };
  return (
    <Panel title="Decision fusion" subtitle="Explainable verdict and reason codes">
      <div className="grid grid-cols-4 gap-2">
        {[
          ["Geometry", statuses.geometry],
          ["Anomaly", statuses.anomaly],
          ["YOLO11n", statuses.yolo],
          ["Final", inspection.verdict],
        ].map(([label, status]) => (
          <div key={label} className="rounded-sm border border-border bg-panel p-2 text-center">
            <div className="label-tech">{label}</div>
            <StatusBadge status={status as string} className="mt-1" icon={false} />
          </div>
        ))}
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {inspection.reason_codes.map((code) => (
          <span
            key={code}
            className="mono rounded-sm border border-info/40 bg-info-muted px-2 py-0.5 text-[11px] font-semibold text-info"
          >
            {code}
          </span>
        ))}
      </div>
      <p className="mt-3 rounded-sm border border-border bg-panel p-3 text-sm">
        {inspection.explanation}
      </p>
    </Panel>
  );
}
