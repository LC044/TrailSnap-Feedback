<template>
  <div class="attachments" @paste="paste">
    <ul v-if="modelValue.length" class="previews" aria-label="待发送附件">
      <li v-for="(item, index) in modelValue" :key="index" :class="{ photo: item.kind === 'image' }">
        <img v-if="item.kind === 'image'" :src="`data:image/jpeg;base64,${item.data}`" :alt="item.name" />
        <template v-else>
          <el-icon aria-hidden="true"><Document /></el-icon>
          <span :title="item.name">{{ item.name }}</span>
        </template>
        <button type="button" :aria-label="`移除 ${item.name}`" :disabled="disabled || busy" @click="remove(index)">×</button>
      </li>
    </ul>
    <slot />
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <div class="toolbar">
      <input ref="imageInput" type="file" :accept="IMAGE_TYPES" multiple hidden @change="pick($event, 'image')" />
      <input ref="fileInput" type="file" :accept="TEXT_EXTENSIONS" multiple hidden @change="pick($event, 'text')" />
      <el-popover v-model:visible="pickerOpen" placement="top-start" trigger="click" :width="234">
        <template #reference>
          <el-button :icon="Plus" circle aria-label="添加附件" :loading="busy" :disabled="disabled" />
        </template>
        <div class="picker">
          <el-button text :icon="Picture" :disabled="disabled || busy || !canImage || imageCount >= MAX_IMAGES" @click="openPicker(imageInput)">
            图片 · {{ imageCount }}/{{ MAX_IMAGES }}
          </el-button>
          <el-button text :icon="Paperclip" :disabled="disabled || busy || fileCount >= MAX_FILES" @click="openPicker(fileInput)">
            文本文件 · {{ fileCount }}/{{ MAX_FILES }}
          </el-button>
          <small v-if="!canImage">{{ capabilityKnown ? '当前模型未启用图片输入' : '正在检查图片支持' }}</small>
          <small>对话文字仅管理员可查阅，附件原件不保存。</small>
        </div>
      </el-popover>
      <slot name="actions" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { Document, Paperclip, Picture, Plus } from '@element-plus/icons-vue'
import { type ChatAttachment, IMAGE_TYPES, MAX_FILES, MAX_IMAGES, MAX_TEXT_BYTES, TEXT_EXTENSIONS, readChatAttachment } from '../chatAttachments'

const props = defineProps<{ modelValue: ChatAttachment[]; disabled: boolean; canImage: boolean; capabilityKnown: boolean }>()
const emit = defineEmits<{ 'update:modelValue': [value: ChatAttachment[]]; busy: [value: boolean] }>()
const busy = ref(false), error = ref(''), pickerOpen = ref(false)
const imageInput = ref<HTMLInputElement>(), fileInput = ref<HTMLInputElement>()
const imageCount = computed(() => props.modelValue.filter(item => item.kind === 'image').length)
const fileCount = computed(() => props.modelValue.length - imageCount.value)

function remove(index: number) {
  emit('update:modelValue', props.modelValue.filter((_, itemIndex) => itemIndex !== index))
  error.value = ''
}
function openPicker(input?: HTMLInputElement) {
  pickerOpen.value = false
  input?.click()
}
function pick(event: Event, kind: ChatAttachment['kind']) {
  const input = event.target as HTMLInputElement
  const files = [...(input.files || [])]
  input.value = ''
  void addFiles(files, kind)
}
function paste(event: ClipboardEvent) {
  const clipboard = event.clipboardData
  if (!clipboard) return
  const files = Array.from(clipboard.files).filter(file => file.type.startsWith('image/'))
  if (!files.length) {
    for (const item of clipboard.items) {
      if (item.kind !== 'file' || !item.type.startsWith('image/')) continue
      const file = item.getAsFile()
      if (file) files.push(file)
    }
  }
  if (!files.length) return
  if (!clipboard.getData('text/plain')) event.preventDefault()
  void addFiles(files, 'image')
}
async function addFiles(files: File[], kind: ChatAttachment['kind']) {
  if (props.disabled || !files.length) return
  if (busy.value) { error.value = '请等当前附件处理完再添加'; return }
  if (kind === 'image' && !props.canImage) {
    error.value = props.capabilityKnown ? '当前模型未启用图片输入' : '正在检查图片支持，请稍后重试'
    return
  }
  if (kind === 'image' && imageCount.value + files.length > MAX_IMAGES) { error.value = '每条消息最多添加 5 张照片'; return }
  if (kind === 'text' && fileCount.value + files.length > MAX_FILES) { error.value = '每条消息最多添加 3 个文本文件'; return }
  busy.value = true
  emit('busy', true)
  error.value = ''
  try {
    if (kind === 'text') {
      const existingBytes = props.modelValue.filter(item => item.kind === 'text').reduce((sum, item) => sum + atob(item.data).length, 0)
      const selectedBytes = files.reduce((sum, file) => sum + file.size, 0)
      if (existingBytes + selectedBytes > MAX_TEXT_BYTES) throw new Error('文本附件合计不能超过 6 KB，请截取相关内容')
    }
    const items: ChatAttachment[] = []
    for (const file of files) items.push(await readChatAttachment(file, kind))
    emit('update:modelValue', [...props.modelValue, ...items])
  } catch (e) {
    error.value = e instanceof Error ? e.message : '无法读取附件'
  } finally {
    busy.value = false
    emit('busy', false)
  }
}
</script>

<style scoped>
.attachments { min-width: 0; }
.toolbar { display: flex; align-items: center; gap: 8px; margin-top: 4px; }
.toolbar > .el-button { flex: none; }
.previews { list-style: none; display: flex; align-items: center; gap: 8px; overflow-x: auto; padding: 2px 3px 4px; margin: 0; }
.previews li { position: relative; flex: none; display: flex; align-items: center; gap: 6px; max-width: 180px; padding: 8px; border: 1px solid var(--rp-border); background: var(--rp-surface-muted); border-radius: 10px; font-size: 12px; }
.previews li.photo { width: clamp(70px, 15vw, 106px); aspect-ratio: 1; padding: 0; }
.previews span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.previews img { width: 100%; height: 100%; object-fit: contain; border-radius: inherit; }
.previews button { flex: none; width: 24px; height: 24px; padding: 0; border: 1px solid var(--rp-border); border-radius: 50%; background: var(--surface); color: var(--rp-text-2); cursor: pointer; font-size: 16px; line-height: 1; }
.photo button { position: absolute; top: 4px; right: 4px; }
.previews button:disabled { cursor: default; opacity: .65; }
.picker { display: grid; gap: 4px; }
.picker .el-button { justify-content: flex-start; margin: 0; }
.picker small { color: var(--rp-text-3); font-size: 11px; line-height: 1.5; }
.error { color: var(--danger); font-size: 12px; margin: 4px 0; }
</style>
