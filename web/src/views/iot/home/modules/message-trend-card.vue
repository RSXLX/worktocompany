<script lang="ts" setup>
import type { EChartsOption } from 'echarts'
import type {
  IotStatisticsDeviceMessageReqVO,
  IotStatisticsDeviceMessageSummaryByDateRespVO
} from '@/api/iot/statistics'

import { getDeviceMessageSummaryByDate } from '@/api/iot/statistics'
import { DICT_TYPE } from '@/utils/constants'
import { getIntDictOptions } from '@/utils/dict'
import { formatDateTime, beginOfDay, defaultShortcuts, endOfDay } from '@/utils/date'

defineOptions({ name: 'MessageTrendCard' })

const loading = ref(false)
const messageData = ref<IotStatisticsDeviceMessageSummaryByDateRespVO[]>([])
const queryParams = reactive<IotStatisticsDeviceMessageReqVO>({
  interval: 1, // DAY, 日
  times: [
    // 默认显示最近一周的数据
    formatDateTime(beginOfDay(new Date(new Date().getTime() - 3600 * 1000 * 24 * 7))),
    formatDateTime(endOfDay(new Date(new Date().getTime() - 3600 * 1000 * 24)))
  ]
})

const hasData = computed(() => messageData.value && messageData.value.length > 0)

/** 搜索消息趋势 */
function handleQuery() {
  fetchMessageData()
}

/** 加载消息趋势数据 */
async function fetchMessageData() {
  loading.value = true
  try {
    messageData.value = await getDeviceMessageSummaryByDate(queryParams)
  } catch (error) {
    console.error('获取消息统计数据失败:', error)
    messageData.value = []
  } finally {
    loading.value = false
  }
}

const options = computed<EChartsOption>(() => ({
  tooltip: { trigger: 'axis' },
  legend: { data: ['上行消息', '下行消息'], top: 0, left: 0 },
  grid: { left: 0, right: 8, top: 40, bottom: 0, containLabel: true },
  xAxis: { type: 'category', boundaryGap: false, data: messageData.value.map((item) => item.time) },
  yAxis: { type: 'value', minInterval: 1 },
  series: [
    { name: '上行消息', type: 'line', data: messageData.value.map((item) => item.upstreamCount) },
    { name: '下行消息', type: 'line', data: messageData.value.map((item) => item.downstreamCount) }
  ]
}))

/** 初始化 */
onMounted(fetchMessageData)
</script>

<template>
  <ElCard shadow="never">
    <template #header>
      <div class="flex items-center justify-between">
        <span>消息量</span>
        <div class="flex flex-wrap items-center gap-4">
          <ElFormItem label="时间范围" class="!mb-0">
            <ElDatePicker
              v-model="queryParams.times"
              :clearable="false"
              :default-time="[new Date('1 00:00:00'), new Date('1 23:59:59')]"
              :shortcuts="defaultShortcuts"
              class="!w-240px"
              end-placeholder="结束日期"
              start-placeholder="开始日期"
              type="daterange"
              value-format="YYYY-MM-DD HH:mm:ss"
              @change="handleQuery"
            />
          </ElFormItem>
          <ElFormItem label="时间间隔" class="!mb-0">
            <ElSelect
              v-model="queryParams.interval"
              class="!w-120px"
              placeholder="间隔类型"
              @change="handleQuery"
            >
              <ElOption
                v-for="dict in getIntDictOptions(DICT_TYPE.DATE_INTERVAL)"
                :key="dict.value"
                :label="dict.label"
                :value="dict.value"
              />
            </ElSelect>
          </ElFormItem>
        </div>
      </div>
    </template>
    <ElSkeleton v-if="loading && !hasData" :rows="6" animated class="h-300px" />
    <EmptyState v-else-if="!hasData" class="h-300px" compact title="这段时间没有消息" />
    <Echart v-else :options="options" />
  </ElCard>
</template>
