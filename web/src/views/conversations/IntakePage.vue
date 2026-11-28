<template>
  <section class="intake-page">
    <header class="assistant-head">
      <div class="assistant-id">
        <span class="orb" aria-hidden="true">✦</span>
        <div class="ai-copy">
          <h1>行影集 AI 助手</h1>
          <p>反馈想法、排查问题，或了解使用方法。</p>
        </div>
      </div>
      <div class="header-actions">
        <el-button v-if="draft" @click="showPreview = !showPreview">需求单 <span aria-hidden="true">↗</span></el-button>
        <el-button @click="router.push({ name: 'submit' })">填写表单</el-button>
      </div>
    </header>

    <div class="intake-workspace" :class="{ 'preview-open': draft && showPreview }">
      <div class="chat-area">
        <div ref="timeline" class="timeline" role="log" aria-label="提交前需求讨论" aria-live="polite">
          <div v-if="!messages.length" class="welcome">
            <span class="welcome-orb" aria-hidden="true"><span class="welcome-glyph">✦</span></span>
            <h2>{{ mode === 'consultation' ? '想了解什么？' : mode === 'bug' ? '遇到了什么问题？' : '哪里可以更好？' }}</h2>
            <p class="welcome-sub">{{ mode === 'consultation' ? '我会基于最新源码与官方文档回答。' : '说清场景，我会帮你整理成一条可跟进的需求。' }}</p>
            <div class="starter-options">
              <button v-for="sample in samples" :key="sample" type="button" @click="content = sample">
                <el-icon :size="14"><ArrowRight /></el-icon><span>{{ sample }}</span>
              </button>
            </div>
          </div>

          <article v-for="(message, index) in messages" :key="index" :class="message.role">
            <div v-if="message.role === 'assistant'" class="msg-head">
              <span class="mini-orb" aria-hidden="true">✦</span>行影集 AI 助手
            </div>
            <ChatActivity v-if="message.activities?.length" :items="message.activities" />
            <div v-if="message.role === 'assistant'" class="response" v-html="renderConversationMarkdown(message.text)"></div>
            <p v-else class="user-text">{{ message.text }}</p>
            <details v-if="message.sources?.length" class="sources">
              <summary>参考资料 · {{ message.sources.length }}</summary>
              <a v-for="source in message.sources" :key="source.url" :href="source.url" target="_blank" rel="noopener noreferrer">
                {{ source.kind === 'code' ? '源码' : '文档' }} · {{ source.path }}<span v-if="source.kind === 'code'">:{{ source.line }}</span>
              </a>
            </details>
          </article>

          <article v-if="sending" class="assistant">
            <div class="msg-head"><span class="mini-orb" aria-hidden="true">✦</span>行影集 AI 助手</div>
            <ChatActivity :items="activities" active />
            <ThinkingDots label="正在处理，请稍候" />
          </article>
        </div>

        <form class="composer" @submit.prevent="send">
          <ChatAttachments v-model="attachments" :disabled="sending" :can-image="canImage" :capability-known="capabilityKnown" @busy="attachmentBusy = $event">
            <el-input v-model="content" type="textarea" :autosize="{ minRows: 1, maxRows: 5 }" :readonly="sending"
              resize="none" maxlength="2000" aria-label="讨论内容" placeholder="聊聊行影集…" @keydown="chatEnter($event, send)" />
            <p v-if="composerStatus" class="composer-status" role="status">{{ composerStatus }}</p>
            <template #actions>
              <el-dropdown trigger="click" :disabled="sending" @command="mode = $event">
                <el-button text :disabled="sending" aria-label="切换对话模式">{{ modeLabel }}<el-icon class="mode-arrow"><ArrowDown /></el-icon></el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item v-for="item in modes" :key="item.value" :command="item.value">
                      {{ item.label }}<el-icon v-if="mode === item.value"><Check /></el-icon>
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
              <span class="toolbar-spacer"></span>
              <el-popover v-if="quota" placement="top-end" trigger="click" :width="230">
                <template #reference>
                  <el-button text circle :icon="InfoFilled" aria-label="查看对话额度" />
                </template>
                <ChatQuota :quota="quota" />
              </el-popover>
              <el-button class="send-button" type="primary" native-type="submit" :icon="ArrowUp" circle
                aria-label="发送" :loading="sending" :disabled="(!content.trim() && !attachments.length) || attachmentBusy || sending || submitting || cooldown > 0 || quota?.exhausted" />
            </template>
          </ChatAttachments>
        </form>
      </div>

      <section v-if="draft" v-show="showPreview" class="panel preview" :class="{ expanded: showPreview }" aria-label="AI 整理的需求单">
        <div class="preview-title">
          <h2>需求单</h2>
          <span class="draft-status" role="status">待确认</span>
          <button class="preview-close" type="button" aria-label="关闭需求预览" @click="showPreview = false">×</button>
        </div>
        <el-form label-position="top" @submit.prevent="submit">
          <el-form-item label="需求类型"><el-select v-model="draft.type"><el-option label="问题修复" value="bug" /><el-option label="体验优化" value="improvement" /><el-option label="新功能" value="feature" /></el-select></el-form-item>
          <el-form-item label="需求标题" required><el-input v-model="draft.title" maxlength="160" /></el-form-item>
          <el-form-item label="需求描述" required><el-input v-model="draft.description" type="textarea" :rows="5" maxlength="4000" /></el-form-item>
          <el-form-item label="期望行为"><el-input v-model="draft.expected_behavior" type="textarea" maxlength="1000" /></el-form-item>
          <el-form-item label="复现步骤"><el-input v-model="draft.steps_to_reproduce" type="textarea" maxlength="1000" /></el-form-item>
          <RequirementContact v-model:email="email" v-model:opt-in="optIn" />
          <p class="privacy-note">需求单公开，邮箱与对话保密。</p>
          <el-button native-type="submit" type="primary" :loading="submitting" :disabled="sending || submitted">确认并提交需求</el-button>
        </el-form>
      </section>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowDown, ArrowRight, ArrowUp, Check, InfoFilled } from '@element-plus/icons-vue'
import { api, type Requirement } from '../../api'
import { intake, type Draft, type ChatMode, type Source } from '../../api/intake'
import type { Quota } from '../../api/collaboration'
import { newEditToken, useAnonymousReceipts } from '../../stores/anonymousReceipts'
import { renderConversationMarkdown } from '../../conversationMarkdown'
import RequirementContact from '../../components/RequirementContact.vue'
import ChatQuota from '../../components/ChatQuota.vue'
import ThinkingDots from '../../components/ThinkingDots.vue'
import { chatEnter } from '../../chatKeyboard'
import ChatActivity from '../../components/ChatActivity.vue'
import ChatAttachments from '../../components/ChatAttachments.vue'
import type { ChatAttachment } from '../../chatAttachments'
import type { ChatActivity as Activity } from '../../api/chatStream'

const router = useRouter(), receipts = useAnonymousReceipts()
const content = ref(''), email = ref(''), optIn = ref(false), sending = ref(false), submitting = ref(false), submitted = ref(false)
const draft = ref<Draft | null>(null), quota = ref<Quota>(), cooldown = ref(0)
const messages = ref<{ role: string; text: string; sources?: Source[]; activities?: Activity[] }[]>([])
const activities = ref<Activity[]>([])
const attachments = ref<ChatAttachment[]>([]), attachmentBusy = ref(false), canImage = ref(false), capabilityKnown = ref(false)
let controller: AbortController | undefined, stopped = false
function updateActivity(event: Activity) {
  if (stopped || activities.value.length >= 24) return
  const last = activities.value[activities.value.length - 1]
  if (last?.kind === event.kind && last.status === 'running') Object.assign(last, event)
  else activities.value.push(event)
  void scrollToEnd()
}
const mode = ref<ChatMode>('feedback')
const modes: { value: ChatMode; label: string }[] = [
  { value: 'feedback', label: '需求反馈' },
  { value: 'bug', label: '问题排查' },
  { value: 'consultation', label: '使用咨询' },
]
const modeLabel = computed(() => modes.find(item => item.value === mode.value)?.label)
const composerStatus = computed(() => {
  if (quota.value?.exhausted) return quota.value.global_exhausted ? '服务今日额度已用完' : '今日个人额度已用完'
  return cooldown.value > 0 ? `还需等待 ${cooldown.value} 秒` : ''
})
const samples = computed(() => mode.value === 'consultation' ? ['行影集如何添加照片目录？', '行影集如何开启人脸识别？', '如何在飞牛 NAS 安装行影集？'] : mode.value === 'bug' ? ['行影集照片导出失败', '行影集登录后出现报错', '行影集地图轨迹有问题'] : ['行影集想增加批量操作', '想改进人物相册', '行影集照片导出体验优化'])
const timeline = ref<HTMLElement | null>(null), showPreview = ref(false)
let key = newEditToken(), state: string | undefined, creationKey = newEditToken()
let pendingSubmission: Record<string, unknown> | undefined
try {
  const saved = JSON.parse(sessionStorage.getItem('rp_intake') || 'null')
  if (saved?.key && saved?.state) { key = saved.key; state = saved.state; messages.value = saved.messages || []; draft.value = saved.draft; creationKey = saved.creationKey || creationKey; if (modes.some(m => m.value === saved.mode)) mode.value = saved.mode }
} catch { /* The current tab also keeps a copy in memory. */ }
const timer = setInterval(() => { if (cooldown.value > 0) cooldown.value-- }, 1000)
function persist() {
  try { sessionStorage.setItem('rp_intake', JSON.stringify({ key, state, messages: messages.value, draft: draft.value, creationKey, mode: mode.value })) } catch { /* Continue in memory. */ }
}
function reason(e: any) { return e?.response?.data?.msg || '暂时无法连接，请稍后重试，也可以填写表单提交' }
async function scrollToEnd() { await nextTick(); if (timeline.value) timeline.value.scrollTop = timeline.value.scrollHeight }
async function send() {
  if (sending.value || submitting.value || cooldown.value || quota.value?.exhausted || attachmentBusy.value || (!content.value.trim() && !attachments.value.length)) return
  sending.value = true
  activities.value = []
  controller = new AbortController()
  const text = content.value.trim()
  const names = attachments.value.map(item => item.name).join('、')
  messages.value.push({ role: 'user', text: [text, names ? `附件：${names}` : ''].filter(Boolean).join('\n') })
  await scrollToEnd()
  try {
    const result = await intake.stream(key, text, state, mode.value, updateActivity, controller.signal, attachments.value)
    if (stopped) return
    for (const activity of activities.value) if (activity.status === 'running') activity.status = 'completed'
    messages.value.push({ role: 'assistant', text: result.reply, sources: result.sources, activities: [...activities.value] })
    if (result.draft && !draft.value && window.innerWidth > 1000) showPreview.value = true
    draft.value = result.draft; quota.value = result.quota; state = result.state; content.value = ''; attachments.value = []
    cooldown.value = (result.quota as Quota & { retry_after_seconds?: number }).retry_after_seconds || 0
    pendingSubmission = undefined; persist()
  } catch (e: any) {
    if (stopped) return
    messages.value.pop()
    cooldown.value = Number(e?.response?.headers?.['retry-after']) || 0
    ElMessage.error(reason(e))
    try { quota.value = await intake.quota(key) } catch { /* Preserve prior quota on network failure. */ }
  } finally { sending.value = false; await scrollToEnd() }
}
async function submit() {
  if (!draft.value || sending.value || submitting.value || submitted.value) return
  if (draft.value.title.trim().length < 4 || draft.value.description.trim().length < 10) { ElMessage.error('请补充需求标题和描述'); return }
  if (optIn.value && !email.value.trim()) { ElMessage.error('请填写联系邮箱，或取消订阅'); return }
  submitting.value = true
  try {
    pendingSubmission ||= { ...draft.value, client_edit_token: creationKey, submitter_contact: email.value.trim(), notification_email: email.value.trim() || null, notification_opt_in: optIn.value }
    const created: Requirement = await api.createRequirement(pendingSubmission)
    if (created.edit_token && !receipts.save(created, created.edit_token)) ElMessage.warning('请在需求详情保存修改入口，以免丢失访问权限')
    submitted.value = true
    try { sessionStorage.removeItem('rp_intake') } catch { /* Submission already succeeded. */ }
    ElMessage.success(`感谢参与共创！REQ-${created.public_number} 已提交，可以继续讨论细节`)
    await router.push(`/requirements/REQ-${created.public_number}/conversation`)
  } catch (e) { ElMessage.error(reason(e)) } finally { submitting.value = false }
}
onMounted(async () => {
  void intake.capabilities().then(result => { canImage.value = result.image_input }).catch(() => {}).finally(() => { capabilityKnown.value = true })
  try {
    quota.value = await intake.quota(key)
    cooldown.value = quota.value.retry_after_seconds || 0
  } catch (e) {
    ElMessage.error(reason(e))
  }
})
onBeforeUnmount(() => { stopped = true; controller?.abort(); clearInterval(timer) })
</script>

<style scoped>
.intake-page { height: 100%; min-height: 0; display: flex; flex-direction: column; width: 100%; }

/* ---------------- 头部 ---------------- */
.assistant-head {
  flex: none;
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
  padding: 20px 32px 10px;
}
.assistant-id { display: flex; align-items: center; gap: 12px; min-width: 0; }
.orb {
  display: grid; place-items: center; flex: none;
  width: 40px; height: 40px; border-radius: 13px;
  color: var(--primary-deep); font-size: 19px;
  background: var(--primary-soft);
}
.ai-copy { min-width: 0; }
.ai-copy h1 { margin: 0; font-size: 19px; font-weight: 750; letter-spacing: -.025em; }
.ai-copy p { margin: 3px 0 0; font-size: 12.5px; color: var(--ink-3); }
.header-actions { display: flex; gap: 8px; flex: none; }
.header-actions .el-button { margin: 0; }

/* ---------------- 工作区 ---------------- */
.intake-workspace { position: relative; flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(0, 1fr); }
.intake-workspace.preview-open { grid-template-columns: minmax(0, 1fr) 392px; }
.chat-area { min-width: 0; min-height: 0; display: flex; flex-direction: column; }
.timeline {
  flex: 1; min-height: 0; overflow-y: auto; overscroll-behavior: contain;
  padding: 16px max(28px, calc((100% - 800px) / 2)) 8px;
  scrollbar-width: thin;
}
.timeline article { margin: 0 0 26px; padding: 0; overflow-wrap: anywhere; animation: arrive .3s var(--ease-out); }
.timeline article strong { font-weight: 600; }

/* 欢迎页 */
.welcome {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  min-height: 100%; gap: 14px; padding: 28px 0 40px; text-align: center;
}
.welcome-orb {
  display: grid; place-items: center;
  width: 72px; height: 72px;
  border-radius: 22px;
  background: var(--primary-soft);
  color: var(--primary-deep);
}
.welcome-glyph { font-size: 32px; line-height: 1; }
.welcome h2 { margin: 0; font-size: 26px; font-weight: 800; letter-spacing: -.03em; }
.welcome-sub { margin: 0; color: var(--ink-3); font-size: 12.5px; }
.starter-options { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; max-width: 620px; margin-top: 6px; }
.starter-options button {
  display: inline-flex; align-items: center; gap: 7px;
  min-height: 40px; padding: 8px 14px;
  border: 1px solid var(--line); border-radius: 12px;
  background: var(--surface); color: var(--ink-2);
  font-size: 12.5px; cursor: pointer;
  box-shadow: var(--shadow-xs);
  transition: transform .18s var(--ease), border-color var(--dur) var(--ease), color var(--dur) var(--ease), box-shadow var(--dur) var(--ease);
}
.starter-options button .el-icon { color: var(--ink-4); transition: color var(--dur) var(--ease), transform .18s var(--ease); }
.starter-options button:hover {
  transform: translateY(-2px);
  border-color: color-mix(in srgb, var(--primary) 40%, var(--line));
  color: var(--primary-deep);
  box-shadow: var(--shadow-sm);
}
.starter-options button:hover .el-icon { color: var(--primary); transform: translateX(2px); }

/* 消息 */
.msg-head {
  display: flex; align-items: center; gap: 7px;
  margin-bottom: 9px; color: var(--ink-4); font-size: 11.5px; font-weight: 600;
}
.mini-orb {
  display: grid; place-items: center;
  width: 20px; height: 20px; border-radius: 7px;
  background: linear-gradient(135deg, var(--primary), var(--brand-teal));
  color: #fff; font-size: 11px;
}
article.user {
  width: fit-content; max-width: 84%; margin-left: auto;
  padding: 12px 17px;
  border-radius: 18px 18px 5px 18px;
  color: #fff;
  background: linear-gradient(135deg, var(--primary), var(--primary-bright));
  box-shadow: 0 12px 26px -18px color-mix(in srgb, var(--primary) 95%, transparent);
}
.user-text { white-space: pre-wrap; margin: 0; line-height: 1.7; font-size: 13.5px; }
.response { line-height: 1.85; font-size: 14.5px; color: var(--ink); }
.response :deep(p) { margin: 8px 0; }
.response :deep(h1), .response :deep(h2), .response :deep(h3) { font-size: 1.08em; margin: 20px 0 10px; }
.response :deep(pre) { overflow: auto; padding: 14px; border-radius: 12px; background: var(--surface-2); border: 1px solid var(--line); }
.response :deep(table) { display: block; max-width: 100%; overflow: auto; border-collapse: collapse; }
.response :deep(th), .response :deep(td) { border: 1px solid var(--line); padding: 6px 10px; }
.response :deep(a), .sources a { color: var(--primary); }
.response :deep(ul), .response :deep(ol) { padding-left: 22px; }
.sources { font-size: 11.5px; color: var(--ink-4); margin-top: 12px; }
.sources summary { cursor: pointer; padding: 7px 0; }
.sources a { display: block; padding: 6px 0; overflow-wrap: anywhere; }

/* 输入区 */
.composer {
  flex: none;
  width: calc(100% - 56px); max-width: 800px; align-self: center;
  margin: 8px 28px max(18px, env(safe-area-inset-bottom));
  padding: 10px 16px 12px;
  border: 1px solid var(--line);
  border-radius: 22px;
  background: var(--surface);
  box-shadow: var(--rp-shadow);
  transition: border-color var(--dur) var(--ease), box-shadow var(--dur) var(--ease);
}
.composer:focus-within {
  border-color: color-mix(in srgb, var(--primary) 42%, var(--line));
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--primary) 9%, transparent);
}
.composer :deep(.el-textarea__inner) {
  box-shadow: none;
  background: transparent;
  padding: 8px 0;
  font-size: 15px;
  line-height: 1.65;
}
.composer :deep(.el-textarea__inner:focus) { box-shadow: none !important; }
.composer-status { margin: 2px 0; font-size: 12px; color: var(--rp-text-3); }
.mode-arrow { margin-left: 4px; }
.toolbar-spacer { flex: 1; }
.composer .el-button { margin: 0; }
.send-button { width: 36px; height: 36px; font-size: 17px; }

/* 需求单预览 */
.preview {
  min-height: 0; overflow-y: auto; overscroll-behavior: contain;
  margin: 0; padding: 22px;
  border-radius: 0; border-width: 0 0 0 1px;
  background: var(--surface);
  box-shadow: none;
}
.preview-title { display: flex; align-items: center; gap: 10px; margin-bottom: 20px; }
.preview-title h2 { margin: 0; font-size: 17px; }
.draft-status {
  padding: 2px 8px; border-radius: 99px;
  background: var(--accent-soft); color: var(--accent);
  font-size: 11px; font-weight: 650;
}
.preview-close {
  margin-left: auto; border: 0; background: var(--surface-2); color: var(--ink-2);
  width: 32px; height: 32px; font-size: 20px; border-radius: 9px; cursor: pointer;
}
.preview-close:hover { background: var(--surface-3); }
.preview :deep(.el-select) { width: 100%; }
.preview :deep(.el-button[type=submit]) { width: 100%; min-height: 44px; }
.privacy-note { font-size: 11.5px; color: var(--ink-4); }
button:focus-visible { outline: 2px solid var(--primary); outline-offset: 3px; }
@keyframes arrive { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }

@media (max-width: 1000px) {
  .intake-workspace.preview-open { grid-template-columns: minmax(0, 1fr); }
  .preview { position: absolute; inset: 0 0 0 auto; width: min(100%, 440px); z-index: 5; box-shadow: var(--shadow-lg); border-left: 1px solid var(--line); }
}
@media (max-width: 600px) {
  .assistant-head { padding: 12px 16px 8px; gap: 8px; }
  .orb { width: 34px; height: 34px; border-radius: 11px; font-size: 16px; }
  .ai-copy h1 { font-size: 16px; }
  .ai-copy p { display: none; }
  .header-actions .el-button { padding: 8px 10px; font-size: 12px; }
  .timeline { padding: 14px 16px 6px; }
  .welcome { gap: 10px; padding: 18px 0 28px; }
  .welcome-orb { width: 62px; height: 62px; border-radius: 21px; }
  .welcome-glyph { font-size: 27px; }
  .welcome h2 { font-size: 22px; }
  .starter-options { flex-direction: column; width: 100%; max-width: 340px; }
  .starter-options button { text-align: left; justify-content: flex-start; }
  article.user { max-width: 92%; padding: 11px 14px; }
  .composer {
    width: calc(100% - 24px);
    margin: 6px 12px max(10px, env(safe-area-inset-bottom));
    padding: 8px 10px;
    border-radius: 18px;
  }
  .preview { padding: 16px; }
}
@media (max-height: 600px) {
  .timeline { padding-top: 8px; padding-bottom: 8px; }
}
@media (prefers-reduced-motion: reduce) {
  .timeline article { animation: none; }
  .starter-options button { transition: none; }
}
</style>