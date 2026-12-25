<!-- 商品统计页 -->
<script lang="ts" setup>
import ProductRank from './modules/rank-card.vue'
import ProductSummary from './modules/summary-card.vue'

defineOptions({ name: 'ProductStatistics' })
</script>

<template>
  <!-- 商品概览 -->
  <ProductSummary />
  <!-- 商品排行 -->
  <ProductRank class="mt-16px" />
</template>

<style lang="scss" scoped></style>
