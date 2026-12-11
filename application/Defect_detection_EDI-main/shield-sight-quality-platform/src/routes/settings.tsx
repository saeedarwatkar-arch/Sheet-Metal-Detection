import { createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/AppShell";
import { FieldRow, Panel } from "@/components/industrial/primitives";
import { ROLE_LABEL, useSession } from "@/lib/session";
import { api } from "@/services/api";

export const Route = createFileRoute("/settings")({
  component: SettingsPage,
});

function SettingsPage() {
  const { user } = useSession();
  const { data: categories } = useQuery({
    queryKey: ["categories"],
    queryFn: api.getCategories,
  });

  return (
    <AppShell
      title="Station Settings"
      subtitle="Active session and NEU-DET YOLO11n inspection configuration"
    >
      <div className="grid gap-3 xl:grid-cols-2">
        <Panel title="Active Session">
          <FieldRow label="User" value={user?.name ?? "—"} mono />
          <FieldRow label="Role" value={user ? ROLE_LABEL[user.role] : "—"} />
          <FieldRow label="API Base" value="/api (FastAPI)" mono />
          <FieldRow label="Active Profiles" value={categories?.length ?? 1} mono />
        </Panel>

        <Panel title="Inference Configuration">
          <FieldRow label="Model" value="YOLO11n" mono />
          <FieldRow label="Dataset" value="NEU-DET" mono />
          <FieldRow label="Input Image Size" value="320 × 320" mono />
          <FieldRow label="Confidence Threshold" value="0.25" mono />
          <FieldRow label="Inference Device" value="CPU" mono />
        </Panel>
      </div>
    </AppShell>
  );
}
