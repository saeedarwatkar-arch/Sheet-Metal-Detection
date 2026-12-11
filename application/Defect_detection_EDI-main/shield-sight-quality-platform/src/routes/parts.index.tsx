import { createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/AppShell";
import { FieldRow, Panel, StatusBadge } from "@/components/industrial/primitives";
import { api } from "@/services/api";

export const Route = createFileRoute("/parts/")({
  component: CategoriesPage,
});

function CategoriesPage() {
  const { data } = useQuery({ queryKey: ["categories"], queryFn: api.getCategories });

  return (
    <AppShell
      title="Categories & Config"
      subtitle="Active inspection profile, model input size, and confidence threshold configuration"
    >
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        {(data ?? []).map((c) => (
          <Panel
            key={c.id}
            title={c.id}
            subtitle={`${c.display_name} · Object Detection`}
            actions={<StatusBadge status="ACTIVE" label="YOLO11n Active" />}
          >
            <FieldRow label="Model" value="YOLO11n" mono />
            <FieldRow
              label="Native Resolution"
              value={`${c.native_resolution[0]} × ${c.native_resolution[1]}`}
              mono
            />
            <FieldRow
              label="Model Input Size"
              value={`${c.input_size[0]} × ${c.input_size[1]}`}
              mono
            />
            <FieldRow label="Confidence Threshold" value={c.yolo_conf_threshold.toFixed(2)} mono />
            <FieldRow label="Inference Device" value="CPU" mono />
            <FieldRow label="Decision Mode" value={c.fusion_mode} mono />
          </Panel>
        ))}
      </div>
    </AppShell>
  );
}
