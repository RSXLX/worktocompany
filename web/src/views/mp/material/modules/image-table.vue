<script lang="ts" setup>
import type { MpMaterialRespVO } from '@/api/mp/material'

const props = defineProps<{
  list: MpMaterialRespVO[]
  loading: boolean
}>()

const emit = defineEmits<{
  delete: [id: number]
}>()
</script>

<template>
  <div class="waterfall" v-loading="props.loading">
    <div class="waterfall-item" v-for="item in props.list" :key="item.id">
      <a target="_blank" :href="item.url">
        <img class="material-img" :src="item.url" :alt="item.name" />
      </a>
      <div class="mt-8px flex items-center gap-8px text-13px">
        <span class="min-w-0 flex-1 truncate">{{ item.name }}</span>
        <ElButton
          v-hasPermi="['mp:material:delete']"
          link
          type="danger"
          @click="emit('delete', item.id)"
        >
          删除
        </ElButton>
      </div>
    </div>
  </div>
</template>

<style lang="scss" scoped>
@media (width >= 992px) and (width <= 1300px) {
  .waterfall {
    column-count: 3;
  }
}

@media (width >= 768px) and (width <= 991px) {
  .waterfall {
    column-count: 2;
  }
}

@media (width <= 767px) {
  .waterfall {
    column-count: 1;
  }
}

.waterfall {
  width: 100%;
  column-gap: 10px;
  column-count: 5;
  margin-top: 10px;
}

.waterfall-item {
  padding: 10px;
  margin-bottom: 10px;
  break-inside: avoid;
  border: 1px solid var(--el-border-color-light);
  border-radius: var(--app-radius-lg);
}

.material-img {
  display: block;
  width: 100%;
  border-radius: var(--app-radius);
}
</style>
