<script type="text/babel">
/**
 * Verify 验证码组件
 * @description 分发验证码使用
 * */
import { computed, ref, toRefs, watchEffect } from 'vue'

import { VerifyPictureWord, VerifyPoints, VerifySlide } from './verify'

export default {
  name: 'Vue3Verify',
  components: {
    VerifySlide,
    VerifyPoints,
    VerifyPictureWord
  },
  props: {
    captchaType: {
      type: String,
      required: true
    },
    figure: {
      type: Number
    },
    arith: {
      type: Number
    },
    mode: {
      type: String,
      default: 'pop'
    },
    vSpace: {
      type: Number
    },
    explain: {
      type: String
    },
    imgSize: {
      type: Object,
      default() {
        return {
          width: '310px',
          height: '155px'
        }
      }
    },
    blockSize: {
      type: Object
    },
    barSize: {
      type: Object
    }
  },
  setup(props) {
    const { t } = useI18n()
    const { captchaType, mode } = toRefs(props)
    const clickShow = ref(false)
    const verifyType = ref(undefined)
    const componentType = ref(undefined)

    const instance = ref({})

    const showBox = computed(() => {
      if (mode.value == 'pop') {
        return clickShow.value
      } else {
        return true
      }
    })
    /**
     * refresh
     * @description 刷新
     * */
    const refresh = () => {
      if (instance.value.refresh) {
        instance.value.refresh()
      }
    }

    /** 关闭验证码弹窗并刷新 */
    const closeBox = () => {
      clickShow.value = false
      refresh()
    }

    /** 弹出式验证码时显示弹窗 */
    const show = () => {
      if (mode.value == 'pop') {
        clickShow.value = true
      }
    }
    watchEffect(() => {
      switch (captchaType.value) {
        case 'pictureWord':
          verifyType.value = '3'
          componentType.value = 'VerifyPictureWord'
          break
        case 'blockPuzzle':
          verifyType.value = '2'
          componentType.value = 'VerifySlide'
          break
        case 'clickWord':
          verifyType.value = ''
          componentType.value = 'VerifyPoints'
          break
      }
    })

    return {
      t,
      clickShow,
      verifyType,
      componentType,
      instance,
      showBox,
      closeBox,
      show
    }
  }
}
</script>

<template>
  <div v-show="showBox" :class="['v-captcha', { 'v-captcha--pop': mode == 'pop' }]">
    <div
      :style="{ 'max-width': parseInt(imgSize.width) + 34 + 'px' }"
      class="v-captcha__box"
      role="dialog"
    >
      <div v-if="mode == 'pop'" class="v-captcha__header">
        {{ t('captcha.verification') }}
        <button :aria-label="t('common.close')" type="button" @click="closeBox">
          <Icon :size="17" icon="lucide:x" />
        </button>
      </div>
      <!-- 验证码容器 -->
      <component
        :is="componentType"
        v-if="componentType"
        ref="instance"
        :arith="arith"
        :barSize="barSize"
        :blockSize="blockSize"
        :captchaType="captchaType"
        :explain="explain"
        :figure="figure"
        :imgSize="imgSize"
        :mode="mode"
        :type="verifyType"
        :vSpace="vSpace"
      />
    </div>
  </div>
</template>

<!-- 三种验证码共用；尺寸由脚本按图片宽度计算，滑动条和图片保持 content-box -->
<style lang="scss">
.v-captcha {
  &--pop {
    position: fixed;
    z-index: 2001;
    display: grid;
    padding: 16px;
    background: var(--el-overlay-color-lighter);
    inset: 0;
    place-items: center;

    .v-captcha__box {
      padding: 14px 16px 16px;
      background: var(--app-surface-color);
      border: 1px solid var(--el-border-color-light);
      border-radius: var(--app-radius-xl);
      box-shadow: var(--app-shadow-lg);
    }
  }

  &__header {
    display: flex;
    margin-bottom: 12px;
    font-size: 15px;
    font-weight: 600;
    line-height: 28px;
    color: var(--el-text-color-primary);
    align-items: center;
    justify-content: space-between;

    button {
      display: grid;
      width: 28px;
      height: 28px;
      padding: 0;
      color: var(--el-text-color-secondary);
      cursor: pointer;
      background: transparent;
      border: 0;
      border-radius: var(--app-radius-sm);
      place-items: center;

      &:hover {
        color: var(--el-text-color-primary);
        background: var(--el-fill-color-light);
      }
    }
  }

  // ---------- 图片 ----------
  .verify-img-panel {
    position: relative;
    margin: 0;
    background: var(--el-fill-color-light);
    border-radius: var(--app-radius);
    box-sizing: content-box;

    > img {
      border-radius: inherit;
    }
  }

  .verify-refresh {
    position: absolute;
    top: 8px;
    right: 8px;
    z-index: 2;
    display: grid;
    width: 30px;
    height: 30px;
    color: #fff;
    cursor: pointer;
    background: rgb(0 0 0 / 38%);
    border-radius: var(--app-radius);
    place-items: center;

    &:hover {
      background: rgb(0 0 0 / 56%);
    }
  }

  // 图片底部的结果提示，叠在照片上，固定用白字
  .verify-tips {
    position: absolute;
    bottom: 0;
    left: 0;
    width: 100%;
    height: 32px;
    padding: 0 12px;
    font-size: 13px;
    line-height: 32px;
    color: #fff;
    border-radius: 0 0 var(--app-radius) var(--app-radius);
    box-sizing: border-box;

    &.is-success {
      background: rgb(35 108 75 / 88%);
    }

    &.is-error {
      background: rgb(172 52 35 / 88%);
    }
  }

  .tips-enter-active,
  .tips-leave-active {
    transition: opacity 0.2s;
  }

  .tips-enter-from,
  .tips-leave-to {
    opacity: 0;
  }

  .verify-point {
    position: absolute;
    width: 22px;
    height: 22px;
    font-size: 12px;
    line-height: 22px;
    color: #fff;
    text-align: center;
    pointer-events: none;
    background: #2b67ab;
    border: 2px solid #fff;
    border-radius: 50%;
    transform: translate(-50%, -50%);
  }

  // ---------- 滑动条、提示栏 ----------
  .verify-left-bar {
    position: absolute;
    top: 0;
    left: 0;
    background: var(--app-blue-tint);
    border-radius: var(--app-radius);
    box-sizing: content-box;
  }

  .verify-move-block {
    position: absolute;
    top: 0;
    left: 0;
    display: grid;
    color: var(--el-text-color-primary);
    touch-action: none;
    cursor: grab;
    background: var(--app-surface-color);
    border-radius: var(--app-radius);
    box-shadow:
      inset 0 0 0 1px var(--el-border-color),
      var(--app-shadow-sm);
    box-sizing: content-box;
    place-items: center;
  }

  .verify-bar-area {
    position: relative;
    font-size: 13px;
    color: var(--el-text-color-secondary);
    text-align: center;
    background: var(--el-fill-color-light);
    border-radius: var(--app-radius);
    box-sizing: content-box;

    &.is-moving .verify-move-block {
      color: var(--app-on-primary);
      cursor: grabbing;
      background: var(--el-color-primary);
    }

    &.is-success {
      color: var(--el-color-success);

      .verify-left-bar {
        background: var(--app-success-tint);
      }

      .verify-move-block {
        color: #fff;
        background: var(--el-color-success);
        box-shadow: none;
      }
    }

    &.is-error {
      color: var(--el-color-danger);

      .verify-left-bar {
        background: var(--app-danger-tint);
      }

      .verify-move-block {
        color: #fff;
        background: var(--el-color-danger);
        box-shadow: none;
      }
    }
  }

  .verify-sub-block {
    position: absolute;
    left: 0;
    z-index: 3;
  }

  // ---------- 输入文字 ----------
  .verify-input-bar {
    display: flex;
    margin-top: 10px;
    gap: 8px;
  }
}
</style>
