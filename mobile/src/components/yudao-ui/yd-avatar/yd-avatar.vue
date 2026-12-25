<!-- 用户头像：没有上传头像或加载失败时，以姓名后两个字和固定的浅底色代替，规则与网页端 user-avatar 一致 -->
<script lang="ts" setup>
import { computed, ref, watch } from 'vue'

defineOptions({
  name: 'YdAvatar',
  // #ifdef MP-WEIXIN
  virtualHost: true,
  // #endif
})

const props = withDefaults(defineProps<{
  name?: string // 姓名
  src?: string // 头像地址
  size?: number // 边长，单位 rpx
}>(), {
  name: '',
  src: '',
  size: 80,
})

const TONE_COUNT = 6
const SMALL_SIZE = 60 // 小于该尺寸只显示一个字
const DEFAULT_AVATAR = 'default-avatar.png' // 用户没有上传头像时 store 里的占位图

const failed = ref(false)
watch(() => props.src, () => (failed.value = false))

const showImage = computed(() => !!props.src && !failed.value && !props.src.endsWith(DEFAULT_AVATAR))
const text = computed(() => {
  const name = (props.name || '').trim()
  if (/^[\x20-\x7E]+$/.test(name)) {
    return name[0].toUpperCase()
  }
  return name.slice(props.size < SMALL_SIZE ? -1 : -2)
})
const style = computed(() => {
  const sum = Array.from(props.name || '').reduce((total, char) => total + char.codePointAt(0)!, 0)
  const tone = (sum % TONE_COUNT) + 1
  const px = (value: number) => `${uni.upx2px(value)}px`
  return {
    width: px(props.size),
    height: px(props.size),
    fontSize: px(props.size * (text.value.length > 1 ? 0.34 : 0.42)),
    borderRadius: px(props.size * 0.3),
    color: `var(--app-tone-${tone})`,
    backgroundColor: `var(--app-tone-${tone}-tint)`,
  }
})
</script>

<template>
  <view class="yd-avatar" :style="style">
    <image v-if="showImage" class="yd-avatar__image" :src="src" mode="aspectFill" @error="failed = true" />
    <text v-else>{{ text || '?' }}</text>
  </view>
</template>

<style lang="scss" scoped>
.yd-avatar {
  display: inline-flex;
  flex: none;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  font-weight: 600;
  line-height: 1;

  &__image {
    width: 100%;
    height: 100%;
  }
}
</style>
