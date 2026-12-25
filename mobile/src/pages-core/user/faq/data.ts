/**
 * FAQ 常见问题数据
 */
export interface FaqItem {
  title: string // 问题标题
  content: string // 问题答案
}

export interface FaqCategory {
  icon: string // 分类图标
  title: string // 分类标题
  childList: FaqItem[] // 问题列表
}

export const faqList: FaqCategory[] = [
  {
    icon: 'file',
    title: '日常办公',
    childList: [
      {
        title: '怎么打卡？',
        content: '在工作台顶部点「打卡」，或者进入 [办公协同] - [我的考勤]。上班和下班各打一次。',
      },
      {
        title: '怎么请假、报销？',
        content: '进入 [办公协同] 里的 [请假申请] 或 [费用报销]，点右下角加号填写并提交。进度在 [审批] - [我发起] 里查看。',
      },
      {
        title: '在哪里处理别人提交的审批？',
        content: '工作台顶部会显示最新的待审批，全部待审批在 [审批] - [待审批]。',
      },
      {
        title: '怎么切换深色和浅色？',
        content: '进入 [我的] - [应用设置]，打开或关闭 [浅色外观]。',
      },
    ],
  },
  {
    icon: 'exclamation-circle',
    title: '账号问题',
    childList: [
      {
        title: '如何退出登录？',
        content: '请点击 [我的] - [退出登录] 即可退出登录。',
      },
      {
        title: '如何修改用户头像？',
        content: '请点击 [我的] - [个人资料] - [选择头像] 即可更换用户头像。',
      },
      {
        title: '如何修改登录密码？',
        content: '请点击 [我的] - [账号安全] - [修改密码] 即可修改登录密码。',
      },
      {
        title: '如何切换用户？',
        content: '请先退出当前账号，然后使用其他账号重新登录即可。',
      },
    ],
  },
] // FAQ 数据列表
