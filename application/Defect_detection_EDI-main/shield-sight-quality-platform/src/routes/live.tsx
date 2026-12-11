import { useRef, useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Camera, ImagePlus, Play, RotateCcw, Sparkles, Upload } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/layout/AppShell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  FieldRow,
  OutcomeBanner,
  Panel,
  StatusBadge,
} from "@/components/industrial/primitives";
import {
  ImageViewer,
  InspectionOverlays,
  defaultOverlays,
} from "@/components/industrial/ImageViewer";
import {
  InspectionPipeline,
  buildStages,
} from "@/components/industrial/InspectionPipeline";
import {
  DecisionFusionPanel,
  YoloPanel,
} from "@/components/industrial/ResultPanels";
import { useSession } from "@/lib/session";
import { api } from "@/services/api";
import type { ApiInspection } from "@/types/inspection";

export const Route = createFileRoute("/live")({
  component: LiveInspectionPage,
});

type ViewLayer = "side-by-side" | "annotated" | "overlay" | "original";

function LiveInspectionPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user } = useSession();

  const { data: categories } = useQuery({
    queryKey: ["categories"],
    queryFn: api.getCategories,
  });
  const [category, setCategory] = useState("NEU-DET");
  const [batchId, setBatchId] = useState("BATCH-2026-01");

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string>("");
  const [layer, setLayer] = useState<ViewLayer>("side-by-side");

  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<ApiInspection | null>(null);
  const [cameraOpen, setCameraOpen] = useState(false);

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const handleFile = (f: File) => {
    setSelectedFile(f);
    setResult(null);
    setPreviewUrl(URL.createObjectURL(f));
  };

  const openWebcam = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      streamRef.current = stream;
      setCameraOpen(true);
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          void videoRef.current.play();
        }
      }, 60);
    } catch (err) {
      toast.error("Camera unavailable", {
        description: err instanceof Error ? err.message : "Could not access webcam.",
      });
    }
  };

  const stopWebcam = () => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setCameraOpen(false);
  };

  const captureWebcam = () => {
    const video = videoRef.current;
    if (!video) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 1024;
    canvas.height = video.videoHeight || 768;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      if (!blob) return;
      const f = new File([blob], `camera-capture-${Date.now()}.png`, { type: "image/png" });
      handleFile(f);
      stopWebcam();
      toast.success("Frame captured");
    }, "image/png");
  };

  const runInspection = async () => {
    if (!selectedFile) {
      toast.error("Upload or capture a steel surface image first");
      return;
    }
    setRunning(true);
    try {
      const fd = new FormData();
      fd.append("category", category);
      fd.append("camera", "Upload / Camera");
      fd.append("operator", user?.name ?? "Inspector");
      fd.append("batch_id", batchId);
      fd.append("file", selectedFile);

      const res = await api.inspectImage(fd);
      setResult(res);
      setLayer("side-by-side");
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      void queryClient.invalidateQueries({ queryKey: ["inspections"] });
      void queryClient.invalidateQueries({ queryKey: ["review-queue"] });
      toast.success(`Inspection complete: ${res.verdict}`);
    } catch (err) {
      toast.error("Inspection failed", {
        description: err instanceof Error ? err.message : "Unknown backend error",
      });
    } finally {
      setRunning(false);
    }
  };

  const submitQuickReview = async (decision: "NORMAL" | "ANOMALOUS") => {
    if (!result) return;
    try {
      await api.submitReview(
        result.id,
        decision,
        `Quick verification from Live Inspection (${decision})`,
        user?.name ?? "Inspector",
      );
      const updated = await api.getInspection(result.id);
      setResult(updated);
      void queryClient.invalidateQueries({ queryKey: ["review-queue"] });
      toast.success(`Review logged (${decision}) — original AI verdict preserved`);
    } catch (err) {
      toast.error("Review failed", {
        description: err instanceof Error ? err.message : "Failed to save review",
      });
    }
  };

  const activeImageSrc = result
    ? (layer === "annotated" && result.overlay_url) ||
      (layer === "overlay" && result.image_url) ||
      result.image_url
    : previewUrl;

  const failedKeys =
    result && result.verdict !== "NORMAL"
      ? [
          ...(result.branch_outputs.yolo?.status === "FAIL" ? ["yolo"] : []),
          ...(result.verdict === "ANOMALOUS" ? ["fusion", "result"] : []),
        ]
      : [];

  return (
    <AppShell
      title="Live Inspection Station"
      subtitle="Upload a steel surface image or capture from camera for NEU-DET YOLO11n defect detection"
      actions={
        <div className="flex flex-wrap items-end gap-2">
          <div>
            <Label className="label-tech">Inspection Profile</Label>
            <Select value={category} onValueChange={setCategory}>
              <SelectTrigger className="mt-1 h-8 w-48">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {(categories && categories.length > 0
                  ? categories
                  : [{ id: "NEU-DET", display_name: "NEU-DET Steel Surface" }]
                ).map((c) => (
                  <SelectItem key={c.id} value={c.id}>
                    {c.display_name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <Label className="label-tech">Batch</Label>
            <Input
              className="mt-1 h-8 w-32"
              value={batchId}
              onChange={(e) => setBatchId(e.target.value)}
            />
          </div>
          <Button
            onClick={() => void runInspection()}
            disabled={running || !selectedFile}
            className="gap-1.5"
          >
            <Play className="size-3.5" /> {running ? "Running..." : "Inspect Image"}
          </Button>
          <Button
            variant="ghost"
            onClick={() => {
              setSelectedFile(null);
              setPreviewUrl("");
              setResult(null);
            }}
            className="gap-1.5"
          >
            <RotateCcw className="size-3.5" /> Clear
          </Button>
        </div>
      }
    >
      <div className="grid gap-3 xl:grid-cols-[minmax(0,2fr)_minmax(340px,1fr)]">
        <div className="space-y-3">
          <Panel
            title="Image Input & Visualization"
            subtitle={result ? `${result.id} · ${result.category}` : "Drag & drop or upload a steel surface image"}
            actions={
              <div className="flex flex-wrap gap-1.5">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) handleFile(f);
                  }}
                />
                <Button
                  size="sm"
                  variant="outline"
                  className="gap-1.5"
                  onClick={() => fileInputRef.current?.click()}
                >
                  <Upload className="size-3.5" /> Upload Image
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  className="gap-1.5"
                  onClick={() => (cameraOpen ? stopWebcam() : void openWebcam())}
                >
                  <Camera className="size-3.5" /> {cameraOpen ? "Close Camera" : "Camera"}
                </Button>
              </div>
            }
          >
            {cameraOpen && (
              <div className="mb-3 rounded-md border border-info/40 bg-panel p-3">
                <video ref={videoRef} className="max-h-72 w-full rounded object-contain" muted />
                <div className="mt-2 flex justify-end gap-2">
                  <Button size="sm" onClick={captureWebcam}>
                    Capture Frame
                  </Button>
                  <Button size="sm" variant="ghost" onClick={stopWebcam}>
                    Cancel
                  </Button>
                </div>
              </div>
            )}

            {result && (
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <Tabs value={layer} onValueChange={(v) => setLayer(v as ViewLayer)}>
                  <TabsList>
                    <TabsTrigger value="side-by-side">Original & Annotated</TabsTrigger>
                    <TabsTrigger value="annotated" disabled={!result.overlay_url}>
                      Annotated (YOLO)
                    </TabsTrigger>
                    <TabsTrigger value="overlay">Interactive Boxes</TabsTrigger>
                    <TabsTrigger value="original">Original</TabsTrigger>
                  </TabsList>
                </Tabs>
                <span className="mono text-xs text-muted-foreground">
                  {result.latency_ms.toFixed(1)} ms
                </span>
              </div>
            )}

            {result && layer === "side-by-side" ? (
              <div className="grid gap-3 md:grid-cols-2">
                <div>
                  <div className="label-tech mb-1">Original Image</div>
                  <ImageViewer
                    src={result.image_url}
                    alt="Original steel surface image"
                    className="aspect-square w-full"
                    priority
                  />
                </div>
                <div>
                  <div className="label-tech mb-1">Annotated Prediction (YOLO11n)</div>
                  <ImageViewer
                    src={result.overlay_url || result.image_url}
                    alt="Annotated YOLO11n detection result"
                    className="aspect-square w-full"
                    priority
                  />
                </div>
              </div>
            ) : activeImageSrc ? (
              <ImageViewer
                src={activeImageSrc}
                alt="Inspection canvas"
                className="aspect-[16/10] w-full"
                priority
              >
                {result && layer === "overlay" && (
                  <InspectionOverlays
                    inspection={result}
                    overlays={{ ...defaultOverlays, geometry: false }}
                  />
                )}
              </ImageViewer>
            ) : (
              <div
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  const f = e.dataTransfer.files?.[0];
                  if (f) handleFile(f);
                }}
                onClick={() => fileInputRef.current?.click()}
                className="flex aspect-[16/10] w-full cursor-pointer flex-col items-center justify-center rounded-md border-2 border-dashed border-border bg-panel p-6 text-center transition-colors hover:border-info/60"
              >
                <ImagePlus className="size-10 text-muted-foreground" />
                <p className="mt-3 text-sm font-medium">
                  Drop a steel surface image here, or click to browse
                </p>
                <p className="mt-1 text-xs text-muted-foreground">
                  Supports PNG, JPG, BMP, TIFF — press Inspect Image to run NEU-DET YOLO11n
                </p>
              </div>
            )}

            <div className="mt-3">
              <InspectionPipeline
                stages={buildStages(running ? 4 : result ? 7 : -1, failedKeys)}
              />
            </div>
          </Panel>
        </div>

        <div className="space-y-3">
          {result ? (
            <>
              <Panel
                title="Inspection Verdict"
                actions={
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() =>
                      void navigate({ to: "/history/$id", params: { id: result.id } })
                    }
                  >
                    Full record
                  </Button>
                }
              >
                <OutcomeBanner outcome={result.verdict} headline={result.explanation} />
                <div className="mt-3">
                  <FieldRow label="Profile" value={result.category} mono />
                  <FieldRow
                    label="Top confidence"
                    value={`${(result.confidence * 100).toFixed(1)}%`}
                    mono
                  />
                  <FieldRow label="AI Verdict" value={<StatusBadge status={result.ai_verdict} />} />
                  <FieldRow label="Review Status" value={result.review_status} mono />
                </div>
                <div className="mt-3 flex gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    className="flex-1"
                    onClick={() => void submitQuickReview("NORMAL")}
                  >
                    Confirm Normal
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    className="flex-1"
                    onClick={() => void submitQuickReview("ANOMALOUS")}
                  >
                    Flag Anomalous
                  </Button>
                </div>
              </Panel>
              <YoloPanel inspection={result} />
              <DecisionFusionPanel inspection={result} />
            </>
          ) : (
            <Panel title="Ready to Inspect">
              <div className="space-y-2 text-xs text-muted-foreground">
                <p className="flex items-center gap-1.5 font-medium text-foreground">
                  <Sparkles className="size-3.5 text-info" /> NEU-DET Inspection Pipeline
                </p>
                <p>1. Upload or capture a steel surface image</p>
                <p>2. Preprocessing (resize to 320×320)</p>
                <p>3. Trained YOLO11n defect detection (`best.pt`, CPU, conf ≥ 0.25)</p>
                <p>4. Detect crazing, inclusion, patches, pitted_surface, rolled-in_scale, scratches</p>
                <p>5. Persist original, annotated image, and verdict to SQLite</p>
              </div>
            </Panel>
          )}
        </div>
      </div>
    </AppShell>
  );
}
