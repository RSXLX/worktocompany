<!-- 登录页右侧的产品示意：展开的「此刻」浮岛。内容是固定示例，只作展示 -->
<script lang="ts" setup>
import type { StatusTone } from '@/components/app-tag'
import type { IconTone } from '@/components/icon-tile'

defineOptions({ name: 'LoginPreview' })

const { t } = useI18n()

const filters: { icon: string; label: string; count: number; tone: IconTone }[] = [
  { icon: 'lucide:stamp', label: '待审批', count: 3, tone: 'rust' },
  { icon: 'lucide:list-checks', label: '任务', count: 2, tone: 'blue' },
  { icon: 'lucide:bell', label: '消息', count: 1, tone: 'teal' }
]

const rows: {
  title: string
  note: string
  tag: { label: string; icon: string; tone: IconTone }
  user?: { name: string }
  icon?: string
  tone?: IconTone
  status: { label: string; tone: StatusTone }
  time: string
  fresh?: boolean
}[] = [
  {
    title: '年假 2 天，下周一开始',
    note: '苏晴',
    tag: { label: '请假', icon: 'lucide:tree-palm', tone: 'teal' },
    user: { name: '苏晴' },
    status: { label: '等你审批', tone: 'wait' },
    time: '09:42',
    fresh: true
  },
  {
    title: '上海客户现场交付 3 天',
    note: '周屿',
    tag: { label: '出差', icon: 'lucide:plane', tone: 'blue' },
    user: { name: '周屿' },
    status: { label: '等你审批', tone: 'wait' },
    time: '昨天'
  },
  {
    title: '整理第一季度采购清单',
    note: '今天到期',
    tag: { label: '任务', icon: 'lucide:list-checks', tone: 'violet' },
    icon: 'lucide:list-checks',
    tone: 'violet',
    status: { label: '进行中', tone: 'run' },
    time: '今天'
  },
  {
    title: '市内交通与打印，共 286.50 元',
    note: '陈默',
    tag: { label: '报销', icon: 'lucide:receipt-text', tone: 'ochre' },
    user: { name: '陈默' },
    status: { label: '等你审批', tone: 'wait' },
    time: '昨天'
  },
  {
    title: '你的会议室预订已通过',
    note: '三楼会议室，14:00 – 15:00',
    tag: { label: '会议室', icon: 'lucide:presentation', tone: 'plum' },
    icon: 'lucide:presentation',
    tone: 'plum',
    status: { label: '已通过', tone: 'done' },
    time: '周三'
  }
]
</script>

<template>
  <div class="login-preview">
    <div class="login-preview__copy">
      <h2>{{ t('login.slogan') }}</h2>
      <p>{{ t('login.sloganDesc') }}</p>
    </div>

    <!-- 只是示意图：不可聚焦，也不进入读屏 -->
    <div aria-hidden="true" class="login-preview__stage" inert>
      <div class="login-preview__pill">
        <span class="is-todo"><i></i>待审批<b>3</b></span>
        <span class="is-message"><i></i>消息<b>1</b></span>
      </div>
      <section class="login-preview__panel app-force-dark">
        <header>
          <h3>{{ t('island.title') }}</h3>
          <AppTag v-for="item in filters" :key="item.label" :icon="item.icon" :tone="item.tone">
            {{ item.label }} {{ item.count }}
          </AppTag>
        </header>
        <div class="login-preview__rows">
          <NowRow v-for="item in rows" :key="item.title" v-bind="item" />
        </div>
        <footer>
          <span><Icon :size="13" icon="lucide:play" />1 件进行中 · 出差申请等待财务审批</span>
          <em>{{ t('nav.home') }}<Icon :size="14" icon="lucide:arrow-up-right" /></em>
        </footer>
      </section>
    </div>
  </div>
</template>

<style lang="scss" scoped>
.login-preview {
  display: flex;
  height: 100%;
  padding: clamp(28px, 6vh, 72px) clamp(24px, 4vw, 64px);
  overflow: hidden;
  user-select: none;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: clamp(28px, 5vh, 48px);

  &__copy {
    text-align: center;

    h2 {
      margin: 0;
      font-size: clamp(26px, 2.4vw, 34px);
      font-weight: 650;
      line-height: 1.3;
      letter-spacing: -0.02em;
      color: var(--el-text-color-primary);
    }

    p {
      margin: 10px 0 0;
      font-size: 15px;
      line-height: 24px;
      color: var(--el-text-color-secondary);
    }
  }

  &__stage {
    display: grid;
    width: 100%;
    max-width: 600px;
    justify-items: center;
    gap: 14px;
  }

  &__pill {
    display: flex;
    height: 34px;
    padding: 0 16px;
    font-size: 13px;
    font-weight: 500;
    color: #f5f5f7;
    background: #0b0b0d;
    border: 1px solid rgb(255 255 255 / 16%);
    border-radius: 17px;
    align-items: center;
    gap: 16px;

    span {
      display: flex;
      align-items: center;
      gap: 7px;
    }

    i {
      width: 7px;
      height: 7px;
      background: currentcolor;
      border-radius: 50%;
      box-shadow: 0 0 0 3px color-mix(in srgb, currentcolor 26%, transparent);
    }

    b {
      font-weight: 600;
    }

    .is-todo :is(i, b) {
      color: #ffb87d;
    }

    .is-message :is(i, b) {
      color: #70c2ff;
    }
  }

  &__panel {
    width: 100%;
    overflow: hidden;
    color: var(--el-text-color-primary);
    background: #0b0b0d;
    border: 1px solid rgb(255 255 255 / 16%);
    border-radius: 23px;
    box-shadow: 0 28px 80px -20px rgb(0 0 0 / 45%);

    header {
      display: flex;
      height: 52px;
      padding: 0 20px;
      align-items: center;
      gap: 6px;
    }

    h3 {
      margin: 0 8px 0 0;
      font-size: 16px;
      font-weight: 600;
    }

    footer {
      display: flex;
      height: 46px;
      padding: 0 12px;
      margin: 0 9px;
      font-size: 13px;
      color: var(--el-text-color-secondary);
      border-top: 1px solid rgb(255 255 255 / 11%);
      align-items: center;
      gap: 14px;

      span,
      em {
        display: flex;
        align-items: center;
        gap: 7px;
      }

      span {
        min-width: 0;
        flex: 1;
      }

      em {
        font-style: normal;
        font-weight: 500;
        color: var(--app-link-color);
        gap: 4px;
      }
    }
  }

  &__rows {
    display: grid;
    padding: 0 9px 9px;
    gap: 4px;
  }
}
</style>
