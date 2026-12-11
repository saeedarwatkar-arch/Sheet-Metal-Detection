import { useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { ScanLine, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { StatusDot } from "@/components/industrial/primitives";
import { ROLE_LABEL, useSession } from "@/lib/session";
import type { UserRole } from "@/types/inspection";

export const Route = createFileRoute("/")({
  component: LoginPage,
});

function LoginPage() {
  const { login } = useSession();
  const navigate = useNavigate();
  const [username, setUsername] = useState("inspector.1");
  const [password, setPassword] = useState("inspector2026");
  const [role, setRole] = useState<UserRole>("QUALITY_ENGINEER");

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="relative hidden flex-col justify-between border-r border-border bg-sidebar p-10 lg:flex">
        <div className="absolute inset-0 panel-grid" aria-hidden />
        <div className="relative">
          <span className="label-tech">Industrial Steel Surface Quality Console</span>
          <h1 className="mt-2 text-4xl leading-none font-bold tracking-tight">
            SHEET METAL DETECTION
            <br />
            AND IDENTIFICATION
          </h1>
          <p className="mt-3 max-w-md text-sm text-muted-foreground">
            Automated visual surface inspection system powered by a trained YOLO11n object
            detection model on the NEU-DET steel surface defect dataset.
          </p>
        </div>
        <ul className="relative space-y-2 text-xs text-muted-foreground">
          {[
            "YOLO11n object detection across 6 NEU-DET steel defect classes",
            "320 × 320 CPU inference with 0.25 confidence threshold",
            "Original & annotated bounding-box inspection visualization",
            "Traceable SQLite inspection history, review queue & PDF/CSV reporting",
          ].map((t) => (
            <li key={t} className="flex items-center gap-2">
              <ShieldCheck className="size-3.5 text-info" aria-hidden /> {t}
            </li>
          ))}
        </ul>
      </div>

      <div className="flex items-center justify-center p-6">
        <form
          className="w-full max-w-sm space-y-5"
          onSubmit={(e) => {
            e.preventDefault();
            login({ name: username, role });
            void navigate({ to: "/live" });
          }}
        >
          <div className="flex items-center gap-2">
            <span className="flex size-9 items-center justify-center rounded-sm border border-info/50 bg-info-muted">
              <ScanLine className="size-4 text-info" aria-hidden />
            </span>
            <div>
              <div className="text-sm font-bold tracking-wide">
                SHEET METAL DETECTION AND IDENTIFICATION
              </div>
              <div className="label-tech">Industrial Quality Console</div>
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="username">Operator / Engineer ID</Label>
            <Input
              id="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              required
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="password">Passcode</Label>
            <Input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="role">Role</Label>
            <Select value={role} onValueChange={(v) => setRole(v as UserRole)}>
              <SelectTrigger id="role" className="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {(Object.keys(ROLE_LABEL) as UserRole[]).map((r) => (
                  <SelectItem key={r} value={r}>
                    {ROLE_LABEL[r]}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <Button type="submit" className="w-full">
            Enter Inspection Console
          </Button>

          <div className="flex items-center justify-between border-t border-border pt-3">
            <StatusDot status="OK" label="FastAPI Inspection Engine" />
            <span className="mono text-[10px] text-muted-foreground">v1.0.0</span>
          </div>
        </form>
      </div>
    </div>
  );
}
