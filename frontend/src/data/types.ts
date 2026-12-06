/** 工作台的记录、分页结果与操作回执。 */

export type EntryRow = {
  id: number
  status: string
  pending: boolean
  abnormal: boolean
  申请号?: string
  关联整编档案ID?: number | null
  勘误记录?: 勘误记录[]
  在办更正?: 在办更正 | null
  已发答复?: 已发答复[]
  附件清单?: 勘误附件项[]
  [field: string]: string | number | boolean | object | null | undefined
}

export type 在办更正 = {
  勘误编号: string
  申请号: string
  更正表号: string
  原单位: string
  更正单位: string
  勘误范围: string
  引用依据: 引用依据项[]
  附件清单: 勘误附件项[]
  更正附件: string[]
}

export type ModuleMeta = {
  key: string
  name: string
  entity: string
  desc: string
  fields: string[]
  statuses: string[]
  actions: string[]
  actionTargets: Record<string, string>
  hold?: { action: string; source: string; match_field: string; source_status: string; message: string } | null
  metrics: string[]
}

export type PageResult = {
  items: EntryRow[]
  total: number
  page: number
  size: number
}

export type ActionResult = {
  ok: boolean
  message: string
  entry?: EntryRow | null
}

export type 引用依据项 = {
  依据编号: string
  依据内容: string
}

export type 勘误附件项 = {
  附件名称: string
  是否更正: boolean
  原版本号?: string
  新版本号?: string
  版本号?: string
  原单位?: string
  更正单位?: string
}

export type 勘误记录 = {
  勘误编号: string
  申请号: string
  更正表号: string
  原单位: string
  更正单位: string
  勘误范围: string
  勘误说明?: string
  引用依据: 引用依据项[]
  附件清单: 勘误附件项[]
  更正附件: string[]
  状态: string
  档案签收人?: string
  档案签收时间?: string
  与本申请同号?: boolean
}

export type 发出材料项 = {
  附件名称: string
  表号: string
  单位: string
  版本号: string
}

export type 已发答复 = {
  发送回执号: string
  经办人: string
  发送时间: string
  表号: string
  单位: string
  发出材料: 发出材料项[]
  引用依据: 引用依据项[]
  依据勘误编号: string
  需继续补答: boolean
}

export type OverviewResult = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}
