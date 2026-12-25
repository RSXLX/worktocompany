<script setup type="text/babel">
/**
 * VerifyPictureWord
 * @description 输入文字
 * */
import { getCurrentInstance, nextTick, onMounted, reactive, ref, toRefs } from 'vue'

import { getCode, reqCheck } from '@/api/login'

import { resetSize } from '../utils/util'
import { aesEncrypt } from '../utils/aes'

const props = defineProps({
  // 弹出式 pop，固定 fixed
  mode: {
    type: String,
    default: 'fixed'
  },
  captchaType: {
    type: String
  },
  // 间隔
  vSpace: {
    type: Number,
    default: 5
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
  barSize: {
    type: Object,
    default() {
      return {
        width: '310px',
        height: '40px'
      }
    }
  }
})

const { t } = useI18n()
const { mode, captchaType } = toRefs(props)
const { proxy } = getCurrentInstance()
let secretKey = ref(''), // 后端返回的ase加密秘钥
  userCode = ref(''), // 用户输入的验证码 暂存至pointJson，无需加密
  verificationCodeImg = ref(''), // 后端获取到的背景图片
  backToken = ref(''), // 后端返回的token值
  setSize = reactive({
    imgHeight: 0,
    imgWidth: 0,
    barHeight: 0,
    barWidth: 0
  }),
  text = ref(''),
  state = ref('idle'), // 结果：idle 未提交、success 通过、error 未通过
  showRefresh = ref(true),
  // bindingClick = ref(true)
  checking = ref(false)

/** 初始化文字验证码：加载图片并计算尺寸 */
function init() {
  // 加载页面
  getPicture()
  nextTick(() => {
    let { imgHeight, imgWidth, barHeight, barWidth } = resetSize(proxy)
    setSize.imgHeight = imgHeight
    setSize.imgWidth = imgWidth
    setSize.barHeight = barHeight
    setSize.barWidth = barWidth
    proxy.$parent.$emit('ready', proxy)
  })
}

const canvas = ref(null)

/** 提交文字验证码校验 */
function submit() {
  checking.value = true
  // 发送后端请求
  const captchaVerification = secretKey.value
    ? aesEncrypt(backToken.value + '---' + userCode.value, secretKey.value)
    : backToken.value + '---' + userCode.value
  let data = {
    captchaType: captchaType.value,
    pointJson: userCode.value,
    token: backToken.value
  }
  reqCheck(data).then((res) => {
    if (res.repCode === '0000') {
      state.value = 'success'
      text.value = t('captcha.success')
      // bindingClick.value = false
      if (mode.value === 'pop') {
        setTimeout(() => {
          proxy.$parent.clickShow = false
          refresh()
        }, 1500)
      }
      proxy.$parent.$emit('success', { captchaVerification })
    } else {
      proxy.$parent.$emit('error', proxy)
      state.value = 'error'
      text.value = t('captcha.fail')
      setTimeout(() => {
        refresh()
      }, 700)
    }
    checking.value = false
  })
}

/** 刷新验证码 */
async function refresh() {
  state.value = 'idle'
  checking.value = false

  userCode.value = ''

  await getPicture()
  showRefresh.value = true
}

/** 请求背景图片和验证图片 */
async function getPicture() {
  let data = {
    captchaType: captchaType.value
  }
  const res = await getCode(data)
  if (res.repCode === '0000') {
    verificationCodeImg.value = res.repData.originalImageBase64
    backToken.value = res.repData.token
    secretKey.value = res.repData.secretKey
    text.value = t('captcha.code')
  } else {
    text.value = res.repMsg
  }
}

/** 初始化 */
onMounted(() => {
  // 禁止拖拽
  init()
  proxy.$el.onselectstart = function () {
    return false
  }
})
</script>

<template>
  <div style="position: relative">
    <div class="verify-img-out">
      <div
        :style="{
          width: setSize.imgWidth,
          height: setSize.imgHeight,
          'background-size': setSize.imgWidth + ' ' + setSize.imgHeight,
          'margin-bottom': vSpace + 'px'
        }"
        class="verify-img-panel"
      >
        <div v-show="showRefresh" class="verify-refresh" style="z-index: 3" @click="refresh">
          <Icon :size="16" icon="lucide:rotate-cw" />
        </div>
        <img
          @click="refresh"
          ref="canvas"
          :src="'data:image/png;base64,' + verificationCodeImg"
          alt=""
          style="display: block; width: 100%; height: 100%"
        />
      </div>
    </div>
    <div
      :class="`is-${state}`"
      :style="{ width: setSize.imgWidth, 'line-height': '32px' }"
      class="verify-bar-area"
    >
      {{ text }}
    </div>
    <div :style="{ width: setSize.imgWidth }" class="verify-input-bar">
      <ElInput v-model="userCode" @keyup.enter="submit" />
      <ElButton :loading="checking" type="primary" @click="submit">
        {{ t('captcha.verify') }}
      </ElButton>
    </div>
  </div>
</template>
