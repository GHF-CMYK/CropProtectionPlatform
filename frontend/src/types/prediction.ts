export interface PredictionItem {
  label: string
  confidence: number
  bbox?: number[] | null
}

export interface AiAdviceData {
  disease_label: string
  summary: string
  advice: string[]
  source: string
  detail?: string | null
}

export interface PredictOptions {
  modelName?: string | null
  includeAiAdvice?: boolean
  datasetName?: string | null
  confidenceThreshold?: number | null
  realtimeMode?: boolean
}

export interface PredictData {
  filename: string
  model_name?: string | null
  predicted_class: string
  predicted_index: number
  confidence: number
  top_predictions: PredictionItem[]
  detections: PredictionItem[]
  ai_advice?: AiAdviceData | null
  ai_advice_included: boolean
  prediction_ms?: number | null
  advice_ms?: number | null
}

export interface AttentionStage {
  rank: number
  title: string
  score: number
}

export interface AttentionSnapshotData {
  label: string
  english_label: string
  attention_score: number
  weight_ratio: number
  stages: AttentionStage[]
  model_name?: string | null
  dataset_name?: string | null
  prediction_ms?: number | null
  image: {
    filename: string
    width: number
    height: number
  }
  generated_at: string
}

export interface RecommendationPayload {
  disease_label: string
  dataset_name?: string | null
  confidence?: number | null
  top_predictions?: PredictionItem[]
}
