import SHA256 from 'crypto-js/sha256'
import { defineStore } from 'pinia'

import { store } from '@/store'

interface LockInfo {
  isLock?: boolean
  password?: string // 锁屏密码的摘要，不保存原文
}

interface LockState {
  lockInfo: LockInfo
}

const digest = (password: string) => SHA256(password).toString()

export const useLockStore = defineStore('lock', {
  state: (): LockState => ({
    lockInfo: {}
  }),
  getters: {
    getLockInfo(): LockInfo {
      return this.lockInfo
    }
  },
  actions: {
    /** 锁定屏幕 */
    lock(password: string) {
      this.lockInfo = { isLock: true, password: digest(password) }
    },
    /** 解锁；密码不正确返回 false */
    unLock(password: string) {
      if (this.lockInfo?.password !== digest(password)) {
        return false
      }
      this.resetLockInfo()
      return true
    },
    resetLockInfo() {
      this.lockInfo = {}
    }
  },
  persist: true
})

/** 在 setup 外获取锁屏 Store */
export const useLockStoreWithOut = () => {
  return useLockStore(store)
}
