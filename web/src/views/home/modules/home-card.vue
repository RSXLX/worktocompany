<!-- 工作台卡片：标题、计数、查看全部，以及加载、失败状态 -->
<script lang="ts" setup>
defineOptions({ name: 'HomeCard' })

const props = withDefaults(
  defineProps<{
    title: string
    count?: number // 标题旁的计数，0 不显示
    routeName?: string // 「全部」跳转的路由；当前账号没有该页面时不显示
    ready: boolean
    failed?: boolean
    rows?: number // 骨架行数
  }>(),
  { count: 0, routeName: '', rows: 3 }
)

defineEmits<{ retry: [] }>()

const router = useRouter()

const canOpen = computed(() => !!props.routeName && router.hasRoute(props.routeName))
</script>

<template>
  <section class="home-card">
    <header class="home-card__header">
      <h2>
        {{ title }}
        <em v-if="count">{{ count }}</em>
      </h2>
      <div class="home-card__extra">
        <slot name="extra"></slot>
        <RouterLink v-if="canOpen" :to="{ name: routeName }">全部</RouterLink>
      </div>
    </header>
    <slot name="tabs"></slot>
    <div class="home-card__body">
      <div v-if="failed" class="home-card__failed">
        加载失败
        <ElButton link type="primary" @click="$emit('retry')">重试</ElButton>
      </div>
      <ElSkeleton v-else-if="!ready" :rows="rows" animated class="home-card__skeleton" />
      <slot v-else></slot>
    </div>
  </section>
</template>

<style lang="scss" scoped>
.home-card {
  display: flex;
  min-width: 0;
  background: var(--app-surface-color);
  border: 1px solid var(--el-border-color-light);
  border-radius: var(--app-radius-lg);
  flex-direction: column;

  &__header {
    display: flex;
    min-height: 48px;
    padding: 6px 12px 0 20px;
    align-items: center;
    justify-content: space-between;
    gap: 12px;

    h2 {
      display: flex;
      margin: 0;
      font-size: 15px;
      font-weight: 600;
      line-height: 22px;
      color: var(--el-text-color-primary);
      align-items: center;
      gap: 8px;
    }

    em {
      font-size: 13px;
      font-style: normal;
      font-weight: 400;
      color: var(--el-text-color-secondary);
    }
  }

  &__extra {
    display: flex;
    align-items: center;
    gap: 4px;

    a {
      padding: 4px 8px;
      font-size: 13px;
      color: var(--el-text-color-secondary);
      text-decoration: none;
      border-radius: 6px;

      &:hover {
        color: var(--el-text-color-primary);
        background: var(--el-fill-color-light);
      }
    }
  }

  &__body {
    min-width: 0;
    padding: 2px 8px 10px;
    flex: 1;
  }

  &__skeleton {
    padding: 10px 12px 14px;
  }

  &__failed {
    display: flex;
    min-height: 72px;
    font-size: 13px;
    color: var(--el-text-color-secondary);
    align-items: center;
    justify-content: center;
    gap: 8px;
  }
}
</style>
