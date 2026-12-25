<!-- Redis 监控页 -->
<script lang="ts" setup>
import type { RedisMonitorRespVO } from '@/api/infra/redis'
import type { EChartsOption } from 'echarts'

import { getRedisMonitorInfo } from '@/api/infra/redis'

const TOP_COUNT = 12 // 命令按调用次数取前几名

const cache = ref<RedisMonitorRespVO>()
const loading = ref(true)
const info = computed(() => cache.value?.info)

const stats = computed(() => [
  { label: '已用内存', value: info.value?.used_memory_human, hint: getMemoryHint() },
  { label: 'Key 数量', value: cache.value?.dbSize, hint: '当前数据库' },
  { label: '客户端', value: info.value?.connected_clients, hint: '正在连接' },
  {
    label: '运行时间',
    value: info.value?.uptime_in_days,
    suffix: '天',
    hint: `Redis ${info.value?.redis_version ?? ''}`
  }
])

/** 没有配置上限时 maxmemory 为 0B */
function getMemoryHint() {
  const max = info.value?.maxmemory_human
  return !max || max === '0B' ? '没有设置上限' : `上限 ${max}`
}

const details = computed(() => {
  const data = info.value
  return [
    { label: '运行模式', value: data?.redis_mode === 'standalone' ? '单机' : '集群' },
    { label: '端口', value: data?.tcp_port },
    { label: 'CPU 时间', value: data && Number.parseFloat(data.used_cpu_user_children).toFixed(2) },
    { label: 'AOF', value: data?.aof_enabled === '0' ? '未开启' : '已开启' },
    { label: '最近一次 RDB', value: data?.rdb_last_bgsave_status },
    {
      label: '网络入口 / 出口',
      value: `${data?.instantaneous_input_kbps ?? '—'} / ${data?.instantaneous_output_kbps ?? '—'} kbps`
    }
  ]
})

const commandOptions = computed<EChartsOption>(() => {
  const list = [...(cache.value?.commandStats ?? [])]
    .sort((a, b) => b.calls - a.calls)
    .slice(0, TOP_COUNT)
    .reverse()
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 0, right: 56, top: 0, bottom: 0, containLabel: true },
    xAxis: { type: 'value', axisLabel: { show: false }, splitLine: { show: false } },
    yAxis: { type: 'category', data: list.map((item) => item.command), axisLine: { show: false } },
    series: [
      {
        name: '调用次数',
        type: 'bar',
        barMaxWidth: 14,
        data: list.map((item) => item.calls),
        label: { show: true, position: 'right' }
      }
    ]
  }
})

/** 加载 Redis 监控信息 */
async function getRedisInfo() {
  loading.value = true
  try {
    cache.value = await getRedisMonitorInfo()
  } finally {
    loading.value = false
  }
}

/** 初始化 */
onMounted(getRedisInfo)
</script>

<template>
  <StatGroup class="mb-16px">
    <StatItem v-for="item in stats" :key="item.label" :loading="loading" v-bind="item" />
  </StatGroup>
  <ElRow :gutter="16">
    <ElCol :md="15" :span="24" class="mb-16px">
      <ElCard shadow="never">
        <template #header>调用最多的命令</template>
        <Echart :height="380" :options="commandOptions" />
      </ElCard>
    </ElCol>
    <ElCol :md="9" :span="24">
      <ElCard shadow="never">
        <template #header>运行信息</template>
        <ElDescriptions :column="1" border>
          <ElDescriptionsItem v-for="item in details" :key="item.label" :label="item.label">
            {{ item.value }}
          </ElDescriptionsItem>
        </ElDescriptions>
      </ElCard>
    </ElCol>
  </ElRow>
</template>
