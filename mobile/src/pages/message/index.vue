<!-- 我的消息列表页 -->
<script lang="ts" setup>
import type { NotifyMessageMyPageReqVO, NotifyMessageRespVO } from '@/api/system/notify/message'

import { ref } from 'vue'

import { useDialog } from '@wot-ui/ui/components/wd-dialog'
import { useToast } from '@wot-ui/ui/components/wd-toast'

import {
  getMyNotifyMessagePage,
  updateAllNotifyMessageRead,
  updateNotifyMessageRead,
} from '@/api/system/notify/message'
import { formatPast } from '@/utils/date'

import DetailPopup from './components/detail-popup.vue'
import SearchForm from './modules/search-form.vue'

definePage({
  style: {
    navigationBarTitleText: '',
    navigationStyle: 'custom',
  },
})

const toast = useToast()
const dialog = useDialog()
const list = ref<NotifyMessageRespVO[]>([])
const pagingRef = ref<ZPagingRef<NotifyMessageRespVO>>()
const queryParams = ref<NotifyMessageMyPageReqVO>({})
const detailPopupRef = ref<InstanceType<typeof DetailPopup>>()

/** 加载分页数据 */
async function queryList(pageNo: number, pageSize: number) {
  try {
    const params = {
      ...queryParams.value,
      pageNo,
      pageSize,
    }
    const data = await getMyNotifyMessagePage(params)
    pagingRef.value?.completeByTotal(data.list, data.total)
  } catch {
    pagingRef.value?.complete(false)
  }
}

/** 搜索按钮操作 */
function handleQuery(data?: NotifyMessageMyPageReqVO) {
  queryParams.value = { ...data }
  reload()
}

/** 重置按钮操作 */
function handleReset() {
  handleQuery()
}

/** 重新加载 */
function reload() {
  pagingRef.value?.reload()
}

/** 查看详情 */
function handleDetail(item: NotifyMessageRespVO) {
  // 如果未读，先标记已读
  if (!item.readStatus) {
    handleReadOne(item)
  }
  // 打开详情弹窗
  detailPopupRef.value?.open(item)
}

/** 查看时标记已读 */
async function handleReadOne(item: NotifyMessageRespVO) {
  await updateNotifyMessageRead(item.id)
  // 更新本地状态
  item.readStatus = true
  item.readTime = new Date()
}

/** 标记全部已读 */
async function handleReadAll() {
  try {
    await dialog.confirm({
      title: '提示',
      msg: '确定要将所有消息标记为已读吗？',
    })
  } catch {
    return
  }
  await updateAllNotifyMessageRead()
  toast.success('全部已读成功')
  // 刷新列表
  reload()
}
</script>

<template>
  <view class="yd-page-container yd-page-container-paging">
    <!-- 导航栏 -->
    <wd-navbar
      title="消息"
      placeholder safe-area-inset-top fixed
    />

    <!-- 搜索 -->
    <SearchForm @search="handleQuery" @reset="handleReset" @read-all="handleReadAll" />

    <!-- 消息列表 -->
    <z-paging
      ref="pagingRef"
      v-model="list"
      :fixed="false"
      class="min-h-0 flex-1"
      :default-page-size="10"
      :refresher-enabled="true"
      :inside-more="true"
      :loading-more-default-as-loading="true"
      empty-view-text="暂无消息"
      @query="queryList"
    >
      <view class="px-24rpx pb-24rpx pt-8rpx">
        <view
          v-for="item in list"
          :key="item.id"
          class="message-row"
          :class="{ 'is-read': item.readStatus }"
          @click="handleDetail(item)"
        >
          <yd-avatar :name="item.templateNickname" :size="76" />
          <view class="min-w-0 flex-1">
            <view class="flex items-center gap-12rpx">
              <text class="message-row__title">{{ item.templateNickname }}</text>
              <text class="shrink-0 text-24rpx text-[#999]">{{ formatPast(item.createTime) }}</text>
              <view v-if="!item.readStatus" class="message-row__dot" />
            </view>
            <view class="line-clamp-2 mt-6rpx text-26rpx text-[#666]">
              {{ item.templateContent }}
            </view>
          </view>
        </view>
      </view>
    </z-paging>

    <!-- 详情弹窗 -->
    <DetailPopup ref="detailPopupRef" />
  </view>
</template>

<style lang="scss" scoped>
.message-row {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  padding: 14px;
  margin-bottom: 10px;
  background-color: var(--app-surface-color);
  border-radius: var(--app-card-radius);
  box-shadow: var(--app-ring);

  &:active {
    background-color: var(--app-fill-color-light);
  }

  &__title {
    flex: 1;
    overflow: hidden;
    font-size: 15px;
    font-weight: 600;
    color: var(--app-text-color-primary);
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__dot {
    flex: none;
    width: 8px;
    height: 8px;
    background-color: var(--app-tone-2);
    border-radius: 50%;
  }

  &.is-read {
    background-color: transparent;
  }

  &.is-read &__title {
    font-weight: 400;
  }
}
</style>
