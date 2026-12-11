import { createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/AppShell";
import { FieldRow, KpiCard, Panel } from "@/components/industrial/primitives";
import { api } from "@/services/api";

export const Route = createFileRoute("/dataset")({
  component: DatasetPage,
});

const CLASS_DISPLAY: Record<string, string> = {
  crazing: "Crazing",
  inclusion: "Inclusion",
  patches: "Patches",
  pitted_surface: "Pitted Surface",
  "rolled-in_scale": "Rolled-in Scale",
  scratches: "Scratches",
};

function DatasetPage() {
  const { data, isPending, isError } = useQuery({
    queryKey: ["dataset"],
    queryFn: api.getDataset,
  });

  if (isPending) {
    return (
      <AppShell title="NEU-DET Dataset">
        <p className="text-sm text-muted-foreground">Loading verified dataset statistics…</p>
      </AppShell>
    );
  }

  if (isError || !data?.available || !data.summary) {
    return (
      <AppShell title="NEU-DET Dataset">
        <Panel title="Dataset Unavailable">
          <p className="text-sm text-muted-foreground">
            {data?.detail ?? "Could not load NEU-DET dataset statistics from the backend."}
          </p>
        </Panel>
      </AppShell>
    );
  }

  const s = data.summary;

  return (
    <AppShell
      title="NEU-DET Dataset"
      subtitle={`Verified dataset counts (${s.num_classes} defect classes, ${s.total_images.toLocaleString()} images, ${s.total_boxes.toLocaleString()} bounding boxes)`}
    >
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <KpiCard
          label="Total images"
          value={s.total_images.toLocaleString()}
          hint={`${s.total_annotations.toLocaleString()} YOLO .txt labels`}
          tone="info"
        />
        <KpiCard
          label="Train split"
          value={(s.splits["train"] ?? 0).toLocaleString()}
          hint={`${(s.split_boxes["train"] ?? 0).toLocaleString()} boxes`}
          tone="pass"
        />
        <KpiCard
          label="Validation split"
          value={(s.splits["val"] ?? 0).toLocaleString()}
          hint={`${(s.split_boxes["val"] ?? 0).toLocaleString()} boxes`}
          tone="review"
        />
        <KpiCard
          label="Test split"
          value={(s.splits["test"] ?? 0).toLocaleString()}
          hint={`${(s.split_boxes["test"] ?? 0).toLocaleString()} boxes`}
          tone="info"
        />
      </div>

      <div className="mt-3 grid gap-3 xl:grid-cols-2">
        <Panel title="Verified Dataset Summary">
          <FieldRow label="Dataset" value="NEU-DET (YOLO Format)" />
          <FieldRow label="Task" value="Object Detection (Bounding Boxes)" />
          <FieldRow label="Defect classes" value={String(s.num_classes)} mono />
          <FieldRow label="Native image size" value={s.image_resolution} mono />
          <FieldRow label="Model input size" value="320 × 320" mono />
          <FieldRow
            label="Total annotated boxes"
            value={s.total_boxes.toLocaleString()}
            mono
          />
          <FieldRow
            label="Missing image / label pairs"
            value={String(s.missing_pairs)}
            mono
          />
        </Panel>

        <Panel
          title="Defect Classes"
          subtitle="Verified image and bounding-box counts per NEU-DET class"
        >
          <div className="grid gap-2 sm:grid-cols-2">
            {s.class_details.map((cls) => (
              <div
                key={cls.name}
                className="flex items-center justify-between rounded-sm border border-border bg-panel px-3 py-2"
              >
                <div>
                  <div className="text-sm font-medium">
                    {CLASS_DISPLAY[cls.name] ?? cls.name}
                  </div>
                  <div className="mono text-[10px] text-muted-foreground">
                    {cls.images} imgs · {cls.boxes} boxes
                  </div>
                </div>
                <span className="mono text-xs text-muted-foreground">ID {cls.id}</span>
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </AppShell>
  );
}
