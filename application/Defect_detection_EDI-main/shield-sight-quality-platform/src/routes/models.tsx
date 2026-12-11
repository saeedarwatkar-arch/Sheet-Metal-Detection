import { createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/AppShell";
import { FieldRow, Panel, StatusBadge } from "@/components/industrial/primitives";
import { api } from "@/services/api";

export const Route = createFileRoute("/models")({
  component: ModelsPage,
});

const DEFECT_CLASSES = [
  "Crazing",
  "Inclusion",
  "Patches",
  "Pitted Surface",
  "Rolled-in Scale",
  "Scratches",
] as const;

function ModelsPage() {
  const { data } = useQuery({ queryKey: ["models"], queryFn: api.getModels });

  const activeSlot = data?.items?.[0];
  const isLoaded = (data?.loaded_count ?? 0) > 0 || Boolean(activeSlot?.loaded);

  return (
    <AppShell
      title="AI Models"
      subtitle="Active steel surface defect detection model integrated into Sheet Metal Detection and Identification"
    >
      <div className="grid gap-3 xl:grid-cols-2">
        <Panel
          title="YOLO11n — NEU-DET Defect Detector"
          subtitle="Trained neural network weights for steel surface inspection"
          actions={
            <StatusBadge
              status={isLoaded ? "PASS" : "WARN"}
              label={isLoaded ? "Loaded / Active" : "Not Loaded"}
            />
          }
        >
          <div className="space-y-0.5">
            <FieldRow label="Model name" value="YOLO11n" mono />
            <FieldRow label="Dataset" value="NEU-DET" mono />
            <FieldRow label="Task" value="Object Detection" />
            <FieldRow label="Number of classes" value="6" mono />
            <FieldRow label="Input image size" value="320 × 320" mono />
            <FieldRow
              label="Confidence threshold"
              value={(activeSlot?.threshold ?? 0.25).toFixed(2)}
              mono
            />
            <FieldRow label="Inference device" value="CPU" mono />
            <FieldRow
              label="Model status"
              value={isLoaded ? "Loaded / Active" : "Awaiting Backend"}
            />
          </div>
        </Panel>

        <Panel
          title="Supported Steel Surface Defect Classes"
          subtitle="6 NEU-DET defect categories identified by the trained YOLO11n model"
        >
          <div className="grid gap-2 sm:grid-cols-2">
            {DEFECT_CLASSES.map((cls, idx) => (
              <div
                key={cls}
                className="flex items-center justify-between rounded-sm border border-border bg-panel px-3 py-2.5"
              >
                <span className="text-sm font-medium">{cls}</span>
                <span className="mono text-xs text-muted-foreground">Class {idx}</span>
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs text-muted-foreground">
            During inspection, uploaded steel surface images are resized to 320 × 320 and evaluated
            on CPU with a 0.25 confidence threshold. Detected defects return bounding boxes,
            confidence scores, and an annotated result image.
          </p>
        </Panel>
      </div>
    </AppShell>
  );
}
