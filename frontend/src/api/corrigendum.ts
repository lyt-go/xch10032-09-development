import { request } from './client'

import type { ActionResult, 已发答复, 勘误记录 } from '@/data/types'

async function postJson(path: string, body: unknown): Promise<ActionResult> {
  const response = await request(path, {
    method: 'POST',
    body: JSON.stringify(body),
  })
  if (!response.ok) throw new Error('接口请求失败，数据未更新')
  return await response.json()
}

// 资料整编窗口：归档后提交勘误
export function submitCorrigendum(
  archiveId: number,
  payload: Record<string, unknown>,
): Promise<ActionResult> {
  return postJson(`/api/hydrology_archive/${archiveId}/corrigendum`, payload)
}

// 资料整编窗口：勘误签收
export function acknowledgeCorrigendum(
  archiveId: number,
  payload: { 勘误编号: string; 签收人: string; 签收时间?: string },
): Promise<ActionResult> {
  return postJson(`/api/hydrology_archive/${archiveId}/corrigendum/acknowledge`, payload)
}

// 公众服务窗口：在办答复提交更正（读取整编确认的勘误范围与引用依据）
export function submitReplyCorrection(
  serviceId: number,
  archiveId: number,
): Promise<ActionResult> {
  return postJson(`/api/public_service/${serviceId}/reply-correction`, { 整编档案ID: archiveId })
}

// 公众服务窗口：提供答复（一套引用依据 + 发出材料版本 + 发送回执）
export function provideReply(
  serviceId: number,
  payload: Record<string, unknown>,
): Promise<ActionResult> {
  return postJson(`/api/public_service/${serviceId}/reply`, payload)
}

export type ApplicationReview = {
  申请号: string
  found: boolean
  message?: string
  公众服务记录?: {
    id: number
    申请号?: string
    服务内容?: string
    status?: string
    关联整编档案ID?: number | null
  }
  已发答复?: 已发答复[]
  整编档案?: { id: number; 整编年度?: string; 整编项目?: string; status?: string } | null
  勘误记录?: 勘误记录[]
}

// 两个窗口共用：按原申请号核对当时发送的材料与后来更正的内容
export async function reviewByApplicationNo(applicationNo: string): Promise<ApplicationReview> {
  const response = await request(`/api/application/${encodeURIComponent(applicationNo)}/review`)
  if (!response.ok) throw new Error('申请号核对失败')
  return await response.json()
}
