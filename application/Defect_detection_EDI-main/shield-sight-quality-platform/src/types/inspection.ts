// Domain types matching the Shield Sight NEU-DET FastAPI backend (`service/main.py`).

export type InspectionVerdict = "NORMAL" | "ANOMALOUS" | "REVIEW";
export type InspectionOutcome = InspectionVerdict | "PASS" | "FAIL";
export type StageStatus = "PASS" | "FAIL" | "WARN" | "SKIPPED";
export type Severity = "LOW" | "MODERATE" | "HIGH" | "CRITICAL";
export type UserRole = "OPERATOR" | "QUALITY_ENGINEER" | "ADMIN";

export interface CategoryInfo {
  id: string;
  display_name: string;
  kind: "object" | "texture";
  geometry_enabled: boolean;
  has_fg_mask: boolean;
  native_resolution: [number, number];
  input_size: [number, number];
  anomaly_model: string;
  anomaly_threshold: number;
  review_margin: number;
  yolo_conf_threshold: number;
  fusion_mode: string;
}

export interface GeometryCheck {
  label: string;
  status: StageStatus;
  detail: string;
}

export interface GeometryBranch {
  status: StageStatus;
  applicable: boolean;
  score: number;
  calibrated: boolean;
  latency_ms: number;
  features: Record<string, number | boolean>;
  checks: GeometryCheck[];
  failed_regions: { x: number; y: number; w: number; h: number }[];
}

export interface AnomalyBranch {
  status: StageStatus;
  loaded: boolean;
  model_name: string;
  backend: string;
  score: number;
  threshold: number;
  amap_peak: number;
  amap_area: number;
  detail: string;
  latency_ms: number;
}

export interface YoloBox {
  defect_class: string;
  confidence: number;
  bbox: { x: number; y: number; w: number; h: number };
  bbox_px?: number[];
}

export interface YoloBranch {
  status: StageStatus;
  loaded: boolean;
  backend: string;
  score: number;
  mask_area_frac: number;
  boxes: YoloBox[];
  classes?: string[];
  detail: string;
  latency_ms: number;
}

export interface FusionBranch {
  verdict: InspectionVerdict;
  score: number;
  reason_codes: string[];
  explanation: string;
  branch_statuses: {
    geometry: StageStatus;
    anomaly: StageStatus;
    yolo: StageStatus;
  };
  normalized_features: Record<string, number>;
}

export interface ReviewAuditEntry {
  id: number;
  original_verdict: string;
  reviewer_decision: string;
  reason: string;
  reviewer: string;
  created_at: string;
}

export interface ApiInspection {
  id: string;
  category: string;
  kind: "object" | "texture";
  camera: string;
  operator: string;
  batch_id: string;
  timestamp: string;
  verdict: InspectionVerdict;
  ai_verdict: InspectionVerdict;
  score: number;
  confidence: number;
  latency_ms: number;
  reason_codes: string[];
  explanation: string;
  model_versions: Record<string, string>;
  thresholds: Record<string, number>;
  branch_outputs: {
    auto_category?: { category: string; similarity: number } | null;
    geometry?: GeometryBranch;
    anomaly?: AnomalyBranch;
    yolo?: YoloBranch;
    fusion?: FusionBranch;
  };
  image_url: string;
  heatmap_url: string;
  mask_url: string;
  overlay_url: string;
  review_status: string;
  reviews?: ReviewAuditEntry[];
}

export interface ModelSlotInfo {
  model_type: string;
  category: string;
  loaded: boolean;
  backend: string;
  version: string;
  threshold: number;
  artifact_path: string | null;
  detail: string;
  metrics_val: Record<string, number>;
}

export interface ModelsRegistryResponse {
  models_dir: string;
  loaded_count: number;
  total_slots: number;
  items: ModelSlotInfo[];
}

export interface ValSampleItem {
  category: string;
  kind: "object" | "texture";
  label: "good" | "defective";
  image_path: string;
  filename: string;
  width: number;
  height: number;
  defect_area_frac: number;
  preview_url: string;
}

export interface DashboardResponse {
  total_inspected: number;
  normal: number;
  anomalous: number;
  review_required: number;
  pass_rate: number;
  avg_latency_ms: number;
  loaded_models: number;
  category_breakdown: { category: string; total: number; anomalous: number }[];
  recent: ApiInspection[];
}

export interface DatasetResponse {
  available: boolean;
  detail?: string;
  summary?: {
    total_images: number;
    total_annotations: number;
    total_boxes: number;
    missing_pairs: number;
    num_classes: number;
    image_resolution: string;
    splits: Record<string, number>;
    split_annotations: Record<string, number>;
    split_boxes: Record<string, number>;
    classes: string[];
    class_details: {
      id: number;
      name: string;
      images: number;
      boxes: number;
    }[];
  };
  categories?: {
    category: string;
    kind: string;
    train_images: number;
    val_images: number;
    test_images: number;
    total_images: number;
  }[];
}

export interface SystemHealthResponse {
  status: string;
  subsystems: { name: string; status: "OK" | "WARN" | "DOWN"; detail: string }[];
  resources: { name: string; value: number; unit: string }[];
}

export interface PipelineStage {
  key: string;
  label: string;
  status: "PENDING" | "RUNNING" | "COMPLETE" | "FAILED";
  message: string;
}
