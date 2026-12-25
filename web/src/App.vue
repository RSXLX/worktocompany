<script lang="ts" setup>
import { useAppStore } from '@/store/modules/app'

defineOptions({ name: 'APP' })

const appStore = useAppStore()

appStore.renderTheme()
</script>

<template>
  <ConfigGlobal :size="appStore.getCurrentSize">
    <RouterView :class="{ 'v-app-grey-mode': appStore.getGreyMode }" />
  </ConfigGlobal>
</template>

<style lang="scss">
html,
body,
#app {
  width: 100%;
  height: 100%;
}

html,
body {
  padding: 0 !important;
  margin: 0;
  overflow: hidden;
}

.v-app-grey-mode {
  filter: grayscale(100%);
}
</style>
