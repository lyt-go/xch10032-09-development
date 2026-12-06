<template>
  <section ref="rootEl" class="corr-panel">
    <header class="corr-head">
      <h3>档案勘误与公众查阅答复接续</h3>
      <p class="corr-hint">
        资料整编归档后办理勘误并签收；公众服务按原申请号读取勘误范围与引用依据提供答复，
        发出材料版本与发送回执固化留痕，禁止新旧版本混搭。
      </p>
    </header>

    <div class="corr-tabs">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        class="btn"
        :class="{ primary: activeTab === tab.key }"
        type="button"
        :data-testid="`corr-tab-${tab.key}`"
        @click="activeTab = tab.key"
      >
        {{ tab.label }}
      </button>
    </div>

    <!-- ============ 资料整编窗口 ============ -->
    <div v-if="activeTab === 'archive'" class="corr-body">
      <h4>整编档案（仅「已归档」可办理勘误）</h4>
      <div class="card-list">
        <article v-for="row in archiveRows" :key="String(row.id)" class="corr-card" :data-testid="`archive-card-${row.id}`">
          <div class="card-title">
            <strong>#{{ row.id }} {{ row.整编项目 }}</strong>
            <span class="tag" :class="{ muted: row.status !== '已归档' }">{{ row.status }}</span>
          </div>
          <p class="card-line">整编年度：{{ row.整编年度 }} ｜ 整编人：{{ row.整编人 }}</p>
          <p class="card-line">整编成果：{{ row.整编成果 }}</p>
          <div v-if="row.勘误记录?.length" class="corr-records">
            <div
              v-for="record in row.勘误记录"
              :key="record.勘误编号"
              class="corr-record"
              :data-testid="`corr-record-${record.勘误编号}`"
            >
              <div class="card-title">
                <span>{{ record.勘误编号 }} · 表号 {{ record.更正表号 }}</span>
                <span class="tag" :class="{ signed: record.状态 === '已签收' }">{{ record.状态 }}</span>
              </div>
              <p class="card-line">
                申请号 {{ record.申请号 }} ｜ 单位 {{ record.原单位 }} → {{ record.更正单位 }}
              </p>
              <p class="card-line">勘误范围：{{ record.勘误范围 }}</p>
              <p class="card-line">
                引用依据：{{ record.引用依据[0]?.依据编号 }} — {{ record.引用依据[0]?.依据内容 }}
              </p>
              <ul class="attach-list">
                <li v-for="att in record.附件清单" :key="att.附件名称">
                  <span :class="{ affected: att.是否更正 }">
                    {{ att.附件名称 }}（{{ att.是否更正 ? `更正 ${att.原版本号} → ${att.新版本号}` : `无须更改 ${att.版本号}` }}）
                  </span>
                </li>
              </ul>
              <p v-if="record.状态 === '已签收'" class="card-line signed-line">
                签收人：{{ record.档案签收人 }} ｜ 签收时间：{{ record.档案签收时间 }}
              </p>
            </div>
          </div>
          <div class="card-actions">
            <button
              class="btn primary"
              type="button"
              :disabled="row.status !== '已归档'"
              :data-testid="`open-corrigendum-${row.id}`"
              @click="openCorrigendum(row)"
            >
              提交勘误
            </button>
            <button
              class="btn"
              type="button"
              :disabled="!pendingCorrigendum(row)"
              :data-testid="`open-ack-${row.id}`"
              @click="openAcknowledge(row)"
            >
              勘误签收
            </button>
          </div>
        </article>
      </div>
    </div>

    <!-- ============ 公众服务窗口 ============ -->
    <div v-if="activeTab === 'public'" class="corr-body">
      <h4>公众查阅答复（按申请号衔接整编勘误）</h4>
      <div class="card-list">
        <article v-for="row in publicRows" :key="String(row.id)" class="corr-card" :data-testid="`public-card-${row.id}`">
          <div class="card-title">
            <strong>#{{ row.id }} {{ row.服务内容 }}</strong>
            <span class="tag">{{ row.status }}</span>
          </div>
          <p class="card-line">申请号：{{ row.申请号 || '（历史记录未编号）' }} ｜ 服务对象：{{ row.服务对象 }}</p>
          <p v-if="row.关联整编档案ID" class="card-line">关联整编档案：#{{ row.关联整编档案ID }}</p>

          <div v-if="row.在办更正" class="corr-record pending-corr">
            <div class="card-title"><span>在办更正（取自整编确认）</span><span class="tag signed">已衔接</span></div>
            <p class="card-line">
              {{ row.在办更正.勘误编号 }} · 表号 {{ row.在办更正.更正表号 }} ·
              单位 {{ row.在办更正.原单位 }} → {{ row.在办更正.更正单位 }}
            </p>
            <p class="card-line">勘误范围：{{ row.在办更正.勘误范围 }}</p>
            <p class="card-line">引用依据：{{ row.在办更正.引用依据[0]?.依据编号 }}</p>
          </div>

          <div v-if="row.已发答复?.length" class="reply-list">
            <div v-for="reply in row.已发答复" :key="reply.发送回执号" class="corr-record reply-record">
              <div class="card-title">
                <span>发送回执 {{ reply.发送回执号 }}</span>
                <span class="tag" :class="{ signed: !reply.需继续补答 }">
                  {{ reply.需继续补答 ? '待补答' : '已固化' }}
                </span>
              </div>
              <p class="card-line">
                发出时间：{{ reply.发送时间 }} ｜ 经办人：{{ reply.经办人 }} ｜ 表号：{{ reply.表号 }} ｜ 单位：{{ reply.单位 }}
              </p>
              <ul class="attach-list">
                <li v-for="mat in reply.发出材料" :key="mat.附件名称">
                  {{ mat.附件名称 }} · {{ mat.表号 }} · {{ mat.单位 }} · 版本 {{ mat.版本号 }}
                </li>
              </ul>
              <p class="card-line">
                引用依据：{{ reply.引用依据[0]?.依据编号 }}<span v-if="reply.依据勘误编号">（勘误 {{ reply.依据勘误编号 }}）</span>
              </p>
            </div>
          </div>

          <div class="card-actions">
            <button
              class="btn"
              type="button"
              :disabled="!canCorrect(row)"
              :data-testid="`open-reply-correction-${row.id}`"
              @click="openReplyCorrection(row)"
            >
              提交答复更正
            </button>
            <button
              class="btn primary"
              type="button"
              :disabled="!canReply(row)"
              :data-testid="`open-reply-${row.id}`"
              @click="openReply(row)"
            >
              提供答复
            </button>
          </div>
        </article>
      </div>
    </div>

    <!-- ============ 跨窗口核对 ============ -->
    <div v-if="activeTab === 'review'" class="corr-body">
      <h4>按原申请号核对当时发送材料与后来更正内容</h4>
      <form class="review-form" @submit.prevent="runReview">
        <input v-model="reviewNo" class="review-input" data-testid="review-input" placeholder="输入原申请号，如 GZ-2025-FLOW-009" />
        <button class="btn primary" data-testid="review-submit" type="submit">核对</button>
      </form>
      <div v-if="reviewResult" class="review-result" data-testid="review-result">
        <p v-if="!reviewResult.found" class="error-text">{{ reviewResult.message }}</p>
        <template v-else>
          <p class="card-line">
            服务记录 #{{ reviewResult.公众服务记录?.id }} ｜ {{ reviewResult.公众服务记录?.服务内容 }} ｜
            当前状态：{{ reviewResult.公众服务记录?.status }}
          </p>
          <p v-if="reviewResult.整编档案" class="card-line">
            整编档案 #{{ reviewResult.整编档案.id }} ｜ {{ reviewResult.整编档案.整编项目 }} ｜ {{ reviewResult.整编档案.status }}
          </p>

          <h5>已发答复（保留发出当时的表号、单位与回执）</h5>
          <div v-for="reply in reviewResult.已发答复" :key="String(reply.发送回执号)" class="corr-record reply-record">
            <p class="card-line">
              回执 {{ reply.发送回执号 }} ｜ 表号 {{ reply.表号 }} ｜ 单位 {{ reply.单位 }} ｜ {{ reply.发送时间 }}
            </p>
            <ul class="attach-list">
              <li v-for="mat in reply.发出材料" :key="String(mat.附件名称)">
                {{ mat.附件名称 }} · 版本 {{ mat.版本号 }} · {{ mat.单位 }}
              </li>
            </ul>
          </div>
          <p v-if="!reviewResult.已发答复?.length" class="card-line muted-text">暂无已发答复。</p>

          <h5>整编勘误（后来更正的内容）</h5>
          <div v-for="record in reviewResult.勘误记录" :key="String(record.勘误编号)" class="corr-record">
            <p class="card-line">
              {{ record.勘误编号 }}（{{ record.状态 }}<span v-if="record.与本申请同号"> · 本申请触发</span>）｜
              表号 {{ record.更正表号 }} ｜ 单位 {{ record.原单位 }} → {{ record.更正单位 }}
            </p>
            <ul class="attach-list">
              <li v-for="att in record.附件清单" :key="String(att.附件名称)">
                <span :class="{ affected: att.是否更正 }">
                  {{ att.附件名称 }}（{{ att.是否更正 ? `更正 ${att.原版本号} → ${att.新版本号}` : `无须更改 ${att.版本号}` }}）
                </span>
              </li>
            </ul>
          </div>
          <p v-if="!reviewResult.勘误记录?.length" class="card-line muted-text">该档案暂无勘误记录。</p>
        </template>
      </div>
    </div>

    <!-- ============ 弹窗：提交勘误 ============ -->
    <div v-if="corrModal.show" class="modal-backdrop" data-testid="corrigendum-modal">
      <form class="modal" @submit.prevent="submitCorrForm">
        <h3>提交归档后勘误（档案 #{{ corrModal.archiveId }}）</h3>
        <label class="create-field"><span>申请号 *</span><input v-model="corrModal.form.申请号" data-testid="corr-申请号" required /></label>
        <label class="create-field"><span>更正表号 *</span><input v-model="corrModal.form.更正表号" data-testid="corr-更正表号" required /></label>
        <div class="form-grid">
          <label class="create-field"><span>原单位 *</span><input v-model="corrModal.form.原单位" data-testid="corr-原单位" required /></label>
          <label class="create-field"><span>更正单位 *</span><input v-model="corrModal.form.更正单位" data-testid="corr-更正单位" required /></label>
        </div>
        <label class="create-field"><span>勘误范围 *</span><input v-model="corrModal.form.勘误范围" data-testid="corr-勘误范围" required /></label>
        <label class="create-field"><span>勘误说明</span><input v-model="corrModal.form.勘误说明" data-testid="corr-勘误说明" /></label>
        <div class="sub-block">
          <h5>引用依据（一套，必填）</h5>
          <div class="form-grid">
            <label class="create-field"><span>依据编号 *</span><input v-model="corrModal.basis.依据编号" data-testid="corr-basis-no" required /></label>
            <label class="create-field"><span>依据内容 *</span><input v-model="corrModal.basis.依据内容" data-testid="corr-basis-text" required /></label>
          </div>
        </div>
        <div class="sub-block">
          <div class="sub-head">
            <h5>附件清单 *</h5>
            <button class="btn" type="button" data-testid="corr-add-attach" @click="addCorrAttachment">添加附件</button>
          </div>
          <div v-for="(att, index) in corrModal.attachments" :key="index" class="attach-row" :data-testid="`corr-attach-${index}`">
            <input v-model="att.附件名称" placeholder="附件名称" required />
            <label class="check-line">
              <input v-model="att.是否更正" type="checkbox" @change="onAttachToggle(att)" />
              需要更正
            </label>
            <template v-if="att.是否更正">
              <input v-model="att.原版本号" placeholder="原版本号" required />
              <input v-model="att.新版本号" placeholder="新版本号" required />
            </template>
            <template v-else>
              <input v-model="att.版本号" placeholder="版本号（保持不变）" required />
            </template>
            <button class="btn ghost" type="button" @click="corrModal.attachments.splice(index, 1)">删除</button>
          </div>
        </div>
        <p v-if="corrModal.error" class="error-text">{{ corrModal.error }}</p>
        <div class="page-actions">
          <button class="btn" type="button" @click="corrModal.show = false">取消</button>
          <button class="btn primary" data-testid="corr-submit" type="submit" :disabled="corrModal.saving">
            {{ corrModal.saving ? '提交中…' : '提交勘误' }}
          </button>
        </div>
      </form>
    </div>

    <!-- ============ 弹窗：勘误签收 ============ -->
    <div v-if="ackModal.show" class="modal-backdrop" data-testid="ack-modal">
      <form class="modal" @submit.prevent="submitAckForm">
        <h3>勘误签收（档案 #{{ ackModal.archiveId }}）</h3>
        <label class="create-field"><span>勘误编号 *</span>
          <select v-model="ackModal.勘误编号" data-testid="ack-no" required>
            <option v-for="record in ackModal.options" :key="record.勘误编号" :value="record.勘误编号">
              {{ record.勘误编号 }}（表号 {{ record.更正表号 }}）
            </option>
          </select>
        </label>
        <div class="form-grid">
          <label class="create-field"><span>签收人 *</span><input v-model="ackModal.签收人" data-testid="ack-person" required /></label>
          <label class="create-field"><span>签收时间</span><input v-model="ackModal.签收时间" data-testid="ack-time" type="date" /></label>
        </div>
        <p v-if="ackModal.error" class="error-text">{{ ackModal.error }}</p>
        <div class="page-actions">
          <button class="btn" type="button" @click="ackModal.show = false">取消</button>
          <button class="btn primary" data-testid="ack-submit" type="submit" :disabled="ackModal.saving">确认签收</button>
        </div>
      </form>
    </div>

    <!-- ============ 弹窗：在办答复更正 ============ -->
    <div v-if="correctModal.show" class="modal-backdrop" data-testid="reply-correction-modal">
      <form class="modal" @submit.prevent="submitCorrectForm">
        <h3>在办答复提交更正（服务 #{{ correctModal.serviceId }}）</h3>
        <label class="create-field"><span>关联整编档案ID *</span>
          <input v-model.number="correctModal.archiveId" data-testid="correct-archive-id" type="number" required />
        </label>
        <p class="corr-hint">提交后读取资料整编已签收勘误的勘误范围与引用依据，旧版答复材料将被标记停用。</p>
        <p v-if="correctModal.error" class="error-text">{{ correctModal.error }}</p>
        <div class="page-actions">
          <button class="btn" type="button" @click="correctModal.show = false">取消</button>
          <button class="btn primary" data-testid="correct-submit" type="submit" :disabled="correctModal.saving">提交更正</button>
        </div>
      </form>
    </div>

    <!-- ============ 弹窗：提供答复 ============ -->
    <div v-if="replyModal.show" class="modal-backdrop" data-testid="reply-modal">
      <form class="modal wide" @submit.prevent="submitReplyForm">
        <h3>提供答复（服务 #{{ replyModal.serviceId }} · {{ replyModal.applicationNo }}）</h3>
        <div v-if="replyModal.correction" class="sub-block pending-corr">
          <h5>整编确认的勘误衔接</h5>
          <p class="card-line">
            {{ replyModal.correction.勘误编号 }} ｜ 表号 {{ replyModal.correction.更正表号 }} ｜
            单位 {{ replyModal.correction.原单位 }} → {{ replyModal.correction.更正单位 }}
          </p>
          <p class="card-line">勘误范围：{{ replyModal.correction.勘误范围 }}</p>
          <p class="card-line">
            规定引用依据：{{ replyModal.correction.引用依据[0]?.依据编号 }} — {{ replyModal.correction.引用依据[0]?.依据内容 }}
          </p>
        </div>
        <div v-else class="sub-block">
          <h5>引用依据（一份在办答复只能提交一套）</h5>
          <div class="form-grid">
            <label class="create-field"><span>依据编号 *</span><input v-model="replyModal.basis.依据编号" data-testid="reply-basis-no" required /></label>
            <label class="create-field"><span>依据内容 *</span><input v-model="replyModal.basis.依据内容" data-testid="reply-basis-text" required /></label>
          </div>
        </div>

        <div class="sub-block">
          <div class="sub-head">
            <h5>实际发出材料（登记版本，禁止混搭）</h5>
            <button class="btn" type="button" data-testid="reply-add-material" @click="addReplyMaterial">添加材料</button>
          </div>
          <div v-for="(mat, index) in replyModal.materials" :key="index" class="attach-row" :data-testid="`reply-material-${index}`">
            <input v-model="mat.附件名称" placeholder="附件名称" required />
            <input v-model="mat.表号" placeholder="表号" required />
            <input v-model="mat.单位" placeholder="单位" required />
            <input v-model="mat.版本号" placeholder="版本号" required />
            <button class="btn ghost" type="button" @click="replyModal.materials.splice(index, 1)">删除</button>
          </div>
        </div>

        <div class="sub-block">
          <h5>发送回执</h5>
          <div class="form-grid">
            <label class="create-field"><span>发送回执号 *</span><input v-model="replyModal.发送回执号" data-testid="reply-receipt" required /></label>
            <label class="create-field"><span>经办人 *</span><input v-model="replyModal.经办人" data-testid="reply-sender" required /></label>
            <label class="create-field"><span>发送时间 *</span><input v-model="replyModal.发送时间" data-testid="reply-time" type="date" required /></label>
          </div>
          <label class="check-line">
            <input v-model="replyModal.需继续补答" type="checkbox" data-testid="reply-followup" />
            需要继续补答（状态置为「需跟进」，可在原窗口再次提交答复请求）
          </label>
        </div>
        <p v-if="replyModal.error" class="error-text">{{ replyModal.error }}</p>
        <div class="page-actions">
          <button class="btn" type="button" @click="replyModal.show = false">取消</button>
          <button class="btn primary" data-testid="reply-submit" type="submit" :disabled="replyModal.saving">
            {{ replyModal.saving ? '提交中…' : '发出并登记回执' }}
          </button>
        </div>
      </form>
    </div>
  </section>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import {
  acknowledgeCorrigendum,
  provideReply,
  reviewByApplicationNo,
  submitCorrigendum,
  submitReplyCorrection,
  type ApplicationReview,
} from '@/api/corrigendum'
import { listEntries } from '@/api/backend-service'
import type {
  EntryRow,
  勘误记录,
  发出材料项,
  已发答复,
  引用依据项,
} from '@/data/types'

const emit = defineEmits<{
  (event: 'error', message: string): void
  (event: 'refresh'): void
}>()

const tabs = [
  { key: 'archive', label: '资料整编窗口' },
  { key: 'public', label: '公众服务窗口' },
  { key: 'review', label: '申请号核对' },
] as const
type TabKey = (typeof tabs)[number]['key']
const activeTab = ref<TabKey>('archive')
const rootEl = ref<HTMLElement | null>(null)

const archiveRows = ref<EntryRow[]>([])
const publicRows = ref<EntryRow[]>([])

async function loadAll() {
  const [archives, services] = await Promise.all([
    listEntries('hydrology_archive'),
    listEntries('public_service'),
  ])
  archiveRows.value = archives.items
  publicRows.value = services.items
}

onMounted(loadAll)

function pendingCorrigendum(row: EntryRow): boolean {
  return row.勘误记录?.some((record) => record.状态 === '待签收') ?? false
}

function canCorrect(row: EntryRow): boolean {
  return (row.status === '已受理' || row.status === '需跟进') && Boolean(row.申请号)
}

function canReply(row: EntryRow): boolean {
  return row.status === '已受理' || row.status === '需跟进'
}

function focusPanel() {
  rootEl.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

// 供工作台行内动作按钮调用
function openArchiveFlow(action: '提交勘误' | '勘误签收', row: EntryRow) {
  activeTab.value = 'archive'
  focusPanel()
  if (action === '提交勘误') openCorrigendum(row)
  else openAcknowledge(row)
}

function openPublicFlow(action: '提交答复更正' | '提供答复', row: EntryRow) {
  activeTab.value = 'public'
  focusPanel()
  if (action === '提交答复更正') openReplyCorrection(row)
  else openReply(row)
}

defineExpose({ loadAll, openArchiveFlow, openPublicFlow })

// ---- 提交勘误弹窗 ----
type CorrAttachment = {
  附件名称: string
  是否更正: boolean
  原版本号: string
  新版本号: string
  版本号: string
}
const emptyCorrAttachment = (): CorrAttachment => ({
  附件名称: '', 是否更正: true, 原版本号: '', 新版本号: '', 版本号: '',
})
const corrModal = reactive({
  show: false,
  saving: false,
  error: '',
  archiveId: 0,
  form: { 申请号: '', 更正表号: '', 原单位: '', 更正单位: '', 勘误范围: '', 勘误说明: '' },
  basis: { 依据编号: '', 依据内容: '' } as 引用依据项,
  attachments: [emptyCorrAttachment()],
})

function openCorrigendum(row: EntryRow) {
  corrModal.archiveId = Number(row.id)
  corrModal.form = { 申请号: '', 更正表号: '', 原单位: '', 更正单位: '', 勘误范围: '', 勘误说明: '' }
  corrModal.basis = { 依据编号: '', 依据内容: '' }
  corrModal.attachments = [emptyCorrAttachment()]
  corrModal.error = ''
  corrModal.show = true
}

function addCorrAttachment() {
  corrModal.attachments.push(emptyCorrAttachment())
}

function onAttachToggle(att: CorrAttachment) {
  if (att.是否更正) att.版本号 = ''
  else { att.原版本号 = ''; att.新版本号 = '' }
}

async function submitCorrForm() {
  corrModal.saving = true
  corrModal.error = ''
  try {
    const result = await submitCorrigendum(corrModal.archiveId, {
      ...corrModal.form,
      引用依据: [corrModal.basis],
      附件清单: corrModal.attachments.map((att) => (
        att.是否更正
          ? { 附件名称: att.附件名称, 是否更正: true, 原版本号: att.原版本号, 新版本号: att.新版本号 }
          : { 附件名称: att.附件名称, 是否更正: false, 版本号: att.版本号 }
      )),
    })
    if (!result.ok) throw new Error(result.message)
    corrModal.show = false
    await loadAll()
    emit('refresh')
  } catch (error) {
    corrModal.error = error instanceof Error ? error.message : '勘误提交失败'
  } finally {
    corrModal.saving = false
  }
}

// ---- 勘误签收弹窗 ----
const ackModal = reactive({
  show: false,
  saving: false,
  error: '',
  archiveId: 0,
  勘误编号: '',
  签收人: '',
  签收时间: '',
  options: [] as 勘误记录[],
})

function openAcknowledge(row: EntryRow) {
  ackModal.archiveId = Number(row.id)
  ackModal.options = row.勘误记录?.filter((record) => record.状态 === '待签收') ?? []
  ackModal.勘误编号 = ackModal.options[0]?.勘误编号 ?? ''
  ackModal.签收人 = ''
  ackModal.签收时间 = new Date().toISOString().slice(0, 10)
  ackModal.error = ''
  ackModal.show = true
}

async function submitAckForm() {
  ackModal.saving = true
  ackModal.error = ''
  try {
    const result = await acknowledgeCorrigendum(ackModal.archiveId, {
      勘误编号: ackModal.勘误编号,
      签收人: ackModal.签收人,
      签收时间: ackModal.签收时间,
    })
    if (!result.ok) throw new Error(result.message)
    ackModal.show = false
    await loadAll()
    emit('refresh')
  } catch (error) {
    ackModal.error = error instanceof Error ? error.message : '勘误签收失败'
  } finally {
    ackModal.saving = false
  }
}

// ---- 在办答复更正弹窗 ----
const correctModal = reactive({
  show: false,
  saving: false,
  error: '',
  serviceId: 0,
  archiveId: 0,
})

function openReplyCorrection(row: EntryRow) {
  correctModal.serviceId = Number(row.id)
  correctModal.archiveId = Number(row.关联整编档案ID ?? 0)
  correctModal.error = ''
  correctModal.show = true
}

async function submitCorrectForm() {
  correctModal.saving = true
  correctModal.error = ''
  try {
    const result = await submitReplyCorrection(correctModal.serviceId, correctModal.archiveId)
    if (!result.ok) throw new Error(result.message)
    correctModal.show = false
    await loadAll()
    emit('refresh')
  } catch (error) {
    correctModal.error = error instanceof Error ? error.message : '答复更正失败'
  } finally {
    correctModal.saving = false
  }
}

// ---- 提供答复弹窗 ----
type ReplyMaterial = { 附件名称: string; 表号: string; 单位: string; 版本号: string }
const emptyMaterial = (): ReplyMaterial => ({ 附件名称: '', 表号: '', 单位: '', 版本号: '' })
const replyModal = reactive({
  show: false,
  saving: false,
  error: '',
  serviceId: 0,
  applicationNo: '',
  correction: null as EntryRow['在办更正'],
  basis: { 依据编号: '', 依据内容: '' } as 引用依据项,
  materials: [emptyMaterial()] as ReplyMaterial[],
  发送回执号: '',
  经办人: '',
  发送时间: new Date().toISOString().slice(0, 10),
  需继续补答: false,
})

function openReply(row: EntryRow) {
  replyModal.serviceId = Number(row.id)
  replyModal.applicationNo = String(row.申请号 ?? '')
  replyModal.correction = row.在办更正 ?? null
  replyModal.basis = { 依据编号: '', 依据内容: '' }
  replyModal.materials = replyModal.correction
    ? replyModal.correction.附件清单.map((att) => ({
        附件名称: att.附件名称,
        表号: replyModal.correction?.更正表号 ?? '',
        单位: att.是否更正 ? replyModal.correction?.更正单位 ?? '' : '',
        版本号: att.是否更正 ? att.新版本号 ?? '' : att.版本号 ?? '',
      }))
    : [emptyMaterial()]
  replyModal.发送回执号 = ''
  replyModal.经办人 = String(row.服务人 ?? '')
  replyModal.发送时间 = new Date().toISOString().slice(0, 10)
  replyModal.需继续补答 = false
  replyModal.error = ''
  replyModal.show = true
}

function addReplyMaterial() {
  replyModal.materials.push(emptyMaterial())
}

async function submitReplyForm() {
  replyModal.saving = true
  replyModal.error = ''
  try {
    const basis: 引用依据项[] = replyModal.correction
      ? replyModal.correction.引用依据.map((item) => ({ ...item }))
      : [{ ...replyModal.basis }]
    const materials: 发出材料项[] = replyModal.materials.map((mat) => ({ ...mat }))
    const result = await provideReply(replyModal.serviceId, {
      引用依据: basis,
      发出材料: materials,
      发送回执号: replyModal.发送回执号,
      经办人: replyModal.经办人,
      发送时间: replyModal.发送时间,
      需继续补答: replyModal.需继续补答,
    })
    if (!result.ok) throw new Error(result.message)
    replyModal.show = false
    await loadAll()
    emit('refresh')
  } catch (error) {
    replyModal.error = error instanceof Error ? error.message : '答复发出失败'
  } finally {
    replyModal.saving = false
  }
}

// ---- 申请号核对 ----
const reviewNo = ref('')
const reviewResult = ref<ApplicationReview | null>(null)

async function runReview() {
  if (!reviewNo.value.trim()) return
  try {
    reviewResult.value = await reviewByApplicationNo(reviewNo.value.trim())
  } catch (error) {
    emit('error', error instanceof Error ? error.message : '申请号核对失败')
  }
}
</script>

<style scoped>
.corr-panel {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 14px 16px;
  margin: 16px 0;
}
.corr-head h3 { margin: 0 0 6px; font-size: 16px; }
.corr-hint { color: var(--muted); font-size: 12px; margin: 4px 0; }
.corr-tabs { display: flex; gap: 8px; margin: 10px 0; }
.corr-body h4 { margin: 8px 0; font-size: 14px; }
.corr-body h5 { margin: 10px 0 6px; font-size: 13px; }
.card-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 12px; }
.corr-card { border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; background: #fbfdfc; }
.card-title { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 13px; }
.card-line { font-size: 12px; color: #334155; margin: 4px 0; word-break: break-all; }
.muted, .muted-text { color: var(--muted); }
.tag { font-size: 11px; padding: 2px 8px; border-radius: 999px; background: #e2e8f0; color: #334155; white-space: nowrap; }
.tag.signed { background: #dcfce7; color: #166534; }
.tag.muted { background: #f1f5f9; color: var(--muted); }
.corr-records, .reply-list { display: flex; flex-direction: column; gap: 8px; margin: 8px 0; }
.corr-record { border: 1px dashed var(--border); border-radius: 6px; padding: 8px; background: #fff; }
.corr-record.pending-corr, .pending-corr { background: #fffbeb; border-color: #f59e0b; }
.reply-record { background: #f8fafc; }
.signed-line { color: #166534; }
.attach-list { margin: 6px 0; padding-left: 18px; font-size: 12px; color: #475569; }
.attach-list .affected { color: #b45309; font-weight: 600; }
.card-actions { display: flex; gap: 8px; margin-top: 8px; }
.card-actions .btn:disabled { opacity: 0.45; cursor: not-allowed; }
.review-form { display: flex; gap: 8px; margin-bottom: 12px; }
.review-input { flex: 1; max-width: 360px; padding: 8px 10px; border: 1px solid var(--border); border-radius: 6px; }
.review-result { border: 1px solid var(--border); border-radius: 8px; padding: 12px; background: #fbfdfc; }
.modal.wide { width: min(760px, 100%); }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.sub-block { border-top: 1px solid #eef2f0; padding-top: 8px; margin-top: 10px; }
.sub-head { display: flex; justify-content: space-between; align-items: center; }
.attach-row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 6px; }
.attach-row input { flex: 1 1 120px; min-width: 100px; padding: 6px 8px; border: 1px solid var(--border); border-radius: 6px; }
.check-line { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #334155; white-space: nowrap; }
</style>
