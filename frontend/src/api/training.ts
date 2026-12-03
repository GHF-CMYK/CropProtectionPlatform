import { request } from './http'
import type { TrainStartPayload, TrainTask } from '@/types/job'
import type { TrainingBasesData } from '@/types/model'

export const trainingApi = {
  bases(): Promise<TrainingBasesData> {
    return request<TrainingBasesData>({ url: '/models/training-bases', method: 'get' })
  },

  start(payload: TrainStartPayload): Promise<TrainTask> {
    return request<TrainTask>({
      url: '/models/train/tasks',
      method: 'post',
      data: payload,
    })
  },

  status(taskId: string): Promise<TrainTask> {
    return request<TrainTask>({
      url: `/models/train/tasks/${encodeURIComponent(taskId)}`,
      method: 'get',
    })
  },
}
