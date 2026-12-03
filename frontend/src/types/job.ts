export interface TrainResult {
  dataset_name: string
  model_name: string
  base_model: string
  epochs: number
  imgsz: number
  train_count: number
  val_count: number
  classes: string[]
  onnx_path: string
  labels_path: string
  run_dir: string
  precision?: number | null
  recall?: number | null
  map50?: number | null
  map50_95?: number | null
  training_summary?: string | null
  training_advice: string[]
  current_model?: string | null
  available_models: string[]
}

export interface TrainTask {
  task_id: string
  dataset_name: string
  status: string
  progress: number
  stage: string
  message: string
  current_epoch?: number | null
  total_epochs?: number | null
  created_at?: string | null
  started_at?: string | null
  updated_at?: string | null
  eta_seconds?: number | null
  estimated_finish_at?: string | null
  error?: string | null
  result?: TrainResult | null
}

export interface TrainStartPayload {
  dataset_name: string
  base_model?: string | null
  model_name?: string | null
  epochs?: number | null
  imgsz?: number | null
  train_ratio?: number | null
}

export const TRAIN_TERMINAL_STATUSES = ['completed', 'failed', 'cancelled', 'interrupted']
