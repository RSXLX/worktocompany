<script lang="ts" setup>
import type { CropperAvatarProps, CropperChangeResult } from './types'
import { useI18n } from 'vue-i18n'

import { useDesign } from '@/hooks/web/useDesign'

import CropperModal from './cropper-modal.vue'

defineOptions({ name: 'CropperAvatar' })

const props = withDefaults(defineProps<CropperAvatarProps>(), {
  value: '',
  name: '',
  width: 200,
  showBtn: true,
  btnProps: () => ({}),
  btnText: '',
  size: 5
})
const emit = defineEmits<{
  'update:value': [value: string]
  change: [result: CropperChangeResult]
}>()
const { t } = useI18n()
const message = useMessage()
const { getPrefixCls } = useDesign()
const prefixCls = getPrefixCls('cropper-avatar')

const sourceValue = ref(props.value) // 当前展示的图片 URL
const cropperModalRef = ref<InstanceType<typeof CropperModal>>()

watchEffect(() => {
  sourceValue.value = props.value
})

watch(
  () => sourceValue.value,
  (v: string) => {
    emit('update:value', v)
  }
)

/** 上传成功：回显上传后的 URL，提示后发出 change */
function handleUploadSuccess(result: CropperChangeResult) {
  sourceValue.value = result.data
  message.success(t('cropper.uploadSuccess'))
  emit('change', result)
}

/** 打开裁剪弹窗 */
function open() {
  cropperModalRef.value?.open()
}

/** 关闭裁剪弹窗 */
function close() {
  cropperModalRef.value?.close()
}

defineExpose({ open, close })
</script>

<template>
  <div :class="prefixCls">
    <div class="user-info-head" @click="open()">
      <UserAvatar :name="name" :size="Number(`${width}`.replace(/px/, ''))" :src="sourceValue" />
    </div>
    <ElButton v-if="showBtn" :class="`${prefixCls}-upload-btn`" v-bind="btnProps" @click="open()">
      {{ btnText ? btnText : t('cropper.selectImage') }}
    </ElButton>
    <CropperModal
      ref="cropperModalRef"
      :size="size"
      :src="sourceValue"
      :upload-api="uploadApi"
      @upload-success="handleUploadSuccess"
    />
  </div>
</template>

<style lang="scss" scoped>
$prefix-cls: #{$namespace}-cropper-avatar;

.#{$prefix-cls} {
  display: inline-block;
  text-align: center;

  &-image-wrapper {
    overflow: hidden;
    cursor: pointer;
    border: 1px solid;
    border-radius: 50%;

    img {
      width: 100%;
    }
  }

  &-image-mask {
    position: absolute;
    width: inherit;
    height: inherit;
    cursor: pointer;
    background: rgb(0 0 0 / 40%);
    border: inherit;
    border-radius: inherit;
    opacity: 0;
    transition: opacity 0.4s;

    ::v-deep(svg) {
      margin: auto;
    }
  }

  &-image-mask:hover {
    opacity: 40;
  }

  &-upload-btn {
    margin: 10px auto;
  }
}

.user-info-head {
  position: relative;
  display: inline-block;
}

.user-info-head:hover::after {
  position: absolute;
  display: flex;
  font-size: 24px;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  font-style: normal;
  color: #eee;
  cursor: pointer;
  background: rgb(0 0 0 / 50%);
  border-radius: 29%;
  content: '+';
  inset: 0;
  align-items: center;
  justify-content: center;
}
</style>
