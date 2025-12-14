/**
 * Models API / 模型API
 */
import apiClient from './client'
import type { ApiResponse, PaginatedResponse } from './client'
import type { MLModel } from '@/types/models'
import { ModelStatus } from '@/types/enums'

export interface ModelCreateRequest {
  name: string
  description?: string
  type: string
  parameters?: Record<string, unknown>
  feature_config?: Record<string, unknown>
}

export interface ModelTrainRequest {
  model_id: string
  dataset_config: {
    start_date: string
    end_date: string
    symbols?: string[]
    features?: string[]
  }
  train_config?: Record<string, unknown>
}

export interface PredictRequest {
  features: Record<string, number>
}

export interface PredictResponse {
  prediction: number
  confidence?: number
  timestamp: string
}

/**
 * Get models / 获取模型列表
 */
export async function getModels(
  page = 1,
  pageSize = 20,
  status?: ModelStatus
): Promise<PaginatedResponse<MLModel>> {
  const response = await apiClient.get<ApiResponse<PaginatedResponse<MLModel>>>(
    '/models',
    { params: { page, page_size: pageSize, status } }
  )
  return response.data.data
}

/**
 * Get model by ID / 根据ID获取模型
 */
export async function getModel(id: string): Promise<MLModel> {
  const response = await apiClient.get<ApiResponse<MLModel>>(`/models/${id}`)
  return response.data.data
}

/**
 * Create model / 创建模型
 */
export async function createModel(data: ModelCreateRequest): Promise<MLModel> {
  const response = await apiClient.post<ApiResponse<MLModel>>('/models', data)
  return response.data.data
}

/**
 * Train model / 训练模型
 */
export async function trainModel(
  data: ModelTrainRequest
): Promise<{ task_id: string; status: string }> {
  const response = await apiClient.post<
    ApiResponse<{ task_id: string; status: string }>
  >(`/models/${data.model_id}/train`, data)
  return response.data.data
}

/**
 * Get training progress / 获取训练进度
 */
export async function getTrainingProgress(
  modelId: string,
  taskId: string
): Promise<{
  progress: number
  status: string
  metrics?: Record<string, number>
  loss_history?: Array<{ epoch: number; loss: number }>
}> {
  const response = await apiClient.get<
    ApiResponse<{
      progress: number
      status: string
      metrics?: Record<string, number>
      loss_history?: Array<{ epoch: number; loss: number }>
    }>
  >(`/models/${modelId}/train/${taskId}`)
  return response.data.data
}

/**
 * Deploy model / 部署模型
 */
export async function deployModel(
  id: string,
  config?: Record<string, unknown>
): Promise<MLModel> {
  const response = await apiClient.post<ApiResponse<MLModel>>(
    `/models/${id}/deploy`,
    { config }
  )
  return response.data.data
}

/**
 * Undeploy model / 取消部署模型
 */
export async function undeployModel(id: string): Promise<MLModel> {
  const response = await apiClient.post<ApiResponse<MLModel>>(
    `/models/${id}/undeploy`
  )
  return response.data.data
}

/**
 * Predict / 模型预测
 */
export async function predict(
  modelId: string,
  data: PredictRequest
): Promise<PredictResponse> {
  const response = await apiClient.post<ApiResponse<PredictResponse>>(
    `/models/${modelId}/predict`,
    data
  )
  return response.data.data
}

/**
 * Get model versions / 获取模型版本列表
 */
export async function getModelVersions(
  id: string
): Promise<
  Array<{
    version: string
    mlflow_run_id: string
    created_at: string
    metrics: Record<string, number>
  }>
> {
  const response = await apiClient.get<
    ApiResponse<
      Array<{
        version: string
        mlflow_run_id: string
        created_at: string
        metrics: Record<string, number>
      }>
    >
  >(`/models/${id}/versions`)
  return response.data.data
}

/**
 * Get model evaluation / 获取模型评估
 */
export async function getModelEvaluation(
  id: string
): Promise<{
  metrics: Record<string, number>
  feature_importance: Array<{ feature: string; importance: number }>
  confusion_matrix?: number[][]
  roc_curve?: Array<{ fpr: number; tpr: number }>
}> {
  const response = await apiClient.get<
    ApiResponse<{
      metrics: Record<string, number>
      feature_importance: Array<{ feature: string; importance: number }>
      confusion_matrix?: number[][]
      roc_curve?: Array<{ fpr: number; tpr: number }>
    }>
  >(`/models/${id}/evaluation`)
  return response.data.data
}
