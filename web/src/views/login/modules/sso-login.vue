<!-- 第三方应用请求授权：选择允许的权限后，带授权结果回到该应用 -->
<script lang="ts" setup>
import { authorize, getAuthorize } from '@/api/login/oauth2'

import { LoginFormTitle } from '../components'
import { LoginStateEnum, useLoginState } from '../use-login'

defineOptions({ name: 'SSOLogin' })

const { t } = useI18n()
const route = useRoute()
const { getLoginState, setLoginState } = useLoginState()
const visible = computed(() => getLoginState.value === LoginStateEnum.SSO)

const client = ref({ name: '', logo: '' }) // 请求授权的应用
const checkedScopes = ref<string[]>([]) // 用户勾选的权限
const status = ref<'loading' | 'ready' | 'failed'>('loading') // 授权请求的校验结果
const loading = ref(false)
const queryParams = reactive({
  responseType: '',
  clientId: '',
  redirectUri: '',
  state: '',
  scopes: [] as string[] // 优先从 query 参数获取；如果未传递，从后端获取
})

/** 初始化授权信息 */
async function init() {
  // 没有授权参数，例如直接打开本页
  if (typeof route.query.client_id === 'undefined') {
    status.value = 'failed'
    return
  }
  // 1. 解析参数。示例：client_id=default&redirect_uri=https%3A%2F%2Fexample.com&response_type=code&scope=user.read%20user.write
  queryParams.responseType = route.query.response_type as string
  queryParams.clientId = route.query.client_id as string
  queryParams.redirectUri = route.query.redirect_uri as string
  queryParams.state = route.query.state as string
  if (route.query.scope) {
    queryParams.scopes = (route.query.scope as string).split(' ')
  }

  // 2. 如果有 scope 参数，先执行一次自动授权，看看是否之前都授权过了
  if (queryParams.scopes.length > 0) {
    const url = await doAuthorize(true, queryParams.scopes, [])
    if (url) {
      location.href = url
      return
    }
  }

  // 3. 展示授权页：传了 scope 时只展示其中的，未传时展示该应用的全部
  const data = await getAuthorize(queryParams.clientId)
  client.value = data.client
  const scopes = queryParams.scopes.length
    ? data.scopes.filter((scope) => queryParams.scopes.includes(scope.key))
    : data.scopes
  if (!queryParams.scopes.length) {
    queryParams.scopes = scopes.map((scope) => scope.key)
  }
  checkedScopes.value = scopes.filter((scope) => scope.value).map((scope) => scope.key)
  status.value = 'ready'
}

/** 同意或拒绝授权；拒绝时所有权限都视为取消 */
async function handleAuthorize(approved: boolean) {
  const checked = approved ? checkedScopes.value : []
  const unchecked = queryParams.scopes.filter((scope) => !checked.includes(scope))
  loading.value = true
  try {
    const url = await doAuthorize(false, checked, unchecked)
    if (url) {
      location.href = url
    }
  } finally {
    loading.value = false
  }
}

/** 调用授权接口，返回授权后的跳转地址 */
function doAuthorize(autoApprove: boolean, checked: string[], unchecked: string[]) {
  return authorize(
    queryParams.responseType,
    queryParams.clientId,
    queryParams.redirectUri,
    queryParams.state,
    autoApprove,
    checked,
    unchecked
  )
}

/** 权限说明；没有说明的显示原始标识 */
function formatScope(scope: string) {
  switch (scope) {
    case 'user.read':
      return t('login.scopeRead')
    case 'user.write':
      return t('login.scopeWrite')
    default:
      return scope
  }
}

watch(
  () => route.name,
  (name) => {
    if (name === 'SSOLogin') {
      setLoginState(LoginStateEnum.SSO)
      init().catch(() => (status.value = 'failed'))
    }
  },
  { immediate: true }
)
</script>

<template>
  <section v-show="visible" class="login-form">
    <template v-if="status === 'failed'">
      <LoginFormTitle
        :back="false"
        :description="t('login.ssoInvalidDesc')"
        :title="t('login.ssoInvalid')"
      />
      <RouterLink to="/">
        <ElButton class="login-submit" size="large">{{ t('login.ssoHome') }}</ElButton>
      </RouterLink>
    </template>
    <ElSkeleton v-else-if="status === 'loading'" :rows="4" animated />
    <template v-else>
      <LoginFormTitle
        :back="false"
        :description="t('login.ssoDesc', { name: client.name })"
        :title="t('login.ssoTitle')"
      />
      <div class="sso-login__scopes">
        <ElCheckboxGroup v-model="checkedScopes">
          <ElCheckbox v-for="scope in queryParams.scopes" :key="scope" :value="scope">
            {{ formatScope(scope) }}
          </ElCheckbox>
        </ElCheckboxGroup>
      </div>
      <ElButton
        :loading="loading"
        class="login-submit"
        size="large"
        type="primary"
        @click="handleAuthorize(true)"
      >
        {{ t('login.ssoApprove') }}
      </ElButton>
      <ElButton
        :disabled="loading"
        class="login-submit !ml-0 !mt-10px"
        size="large"
        @click="handleAuthorize(false)"
      >
        {{ t('login.ssoReject') }}
      </ElButton>
    </template>
  </section>
</template>

<style lang="scss" scoped>
.sso-login__scopes {
  padding: 6px 16px;
  margin-bottom: 20px;
  background: var(--app-surface-color);
  border: 1px solid var(--el-border-color);
  border-radius: var(--app-radius-lg);

  .el-checkbox {
    display: flex;
    height: 40px;
    margin: 0;
  }
}
</style>
