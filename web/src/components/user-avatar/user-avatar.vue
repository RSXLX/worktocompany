<!-- 用户头像：没有上传头像或加载失败时，以姓名后两个字和固定的浅底色代替 -->
<script lang="ts" setup>
defineOptions({ name: 'UserAvatar' })

const props = withDefaults(
  defineProps<{
    name?: string
    src?: string
    size?: number
  }>(),
  {
    name: '',
    src: '',
    size: 32
  }
)

const TONE_COUNT = 6 // 与图表分类色数量一致
const SMALL_SIZE = 30 // 小于该尺寸只显示一个字

const failed = ref(false)
watch(
  () => props.src,
  () => (failed.value = false)
)

const text = computed(() => {
  const name = props.name.trim()
  // 英文名取首字母，中文名取后两个字（小尺寸取最后一个字）
  if (/^[\u0020-\u007e]+$/.test(name)) {
    const words = name.split(/\s+/).slice(0, props.size < SMALL_SIZE ? 1 : 2)
    return words.map((word) => word[0].toUpperCase()).join('')
  }
  return name.slice(props.size < SMALL_SIZE ? -1 : -2)
})

const style = computed(() => {
  const sum = [...props.name].reduce((total, char) => total + char.codePointAt(0)!, 0)
  return {
    '--user-avatar-size': `${props.size}px`,
    '--user-avatar-color': `var(--app-tone-${(sum % TONE_COUNT) + 1})`
  }
})
</script>

<template>
  <span :style="style" :title="name || undefined" class="user-avatar">
    <img v-if="src && !failed" :src="src" alt="" @error="failed = true" />
    <template v-else-if="text">{{ text }}</template>
    <Icon v-else :size="size * 0.5" icon="lucide:user" />
  </span>
</template>

<style lang="scss" scoped>
.user-avatar {
  display: inline-flex;
  flex: none;
  width: var(--user-avatar-size);
  height: var(--user-avatar-size);
  overflow: hidden;
  font-size: calc(var(--user-avatar-size) * 0.36);
  font-weight: 500;
  line-height: 1;
  color: color-mix(in srgb, var(--user-avatar-color) 72%, var(--el-text-color-primary));
  white-space: nowrap;
  background: color-mix(in srgb, var(--user-avatar-color) 18%, var(--app-surface-color));
  border-radius: calc(var(--user-avatar-size) * 0.29);
  align-items: center;
  justify-content: center;

  img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }
}
</style>
