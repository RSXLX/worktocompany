"""50_fms_im_system.py 用到的聊天数据：群、好友、对话、频道素材、表情和敏感词。

文件名用连字符，run.py 不会把它当成模块执行。人名一律写用户名；日期都是相对的，写法见 CHATS 上面的说明。
"""

# ========== 群 ==========

# created 用 CHATS 里的日期写法；names 是群昵称，remarks 是个人给群起的备注，quiet 是设了免打扰的人
GROUPS = {
    '示例科技全员群': dict(
        owner='songhe', admins='admin zhaoheng', members='*', created='d-1080 10:00', quiet='guomingyuan mengqiu luchuan bailu',
        notice='正式通知看系统公告，群里只发当天要知道的事。\n报修、领用、用车请在系统里提单，前台不接口头申请。'),
    '四楼搬迁小组': dict(
        owner='admin', admins='zhaoheng', members='songhe luoxiaoman suqing mengqiu yaolan', created='-12 14:00', approval=True,
        names={'zhaoheng': '赵珩（搬运、餐食）', 'mengqiu': '孟秋（网络、电源）'},
        notice='四楼测试组搬到靠窗一侧，半天完成，不影响周一上班。'),
    '产品研发群': dict(
        owner='guomingyuan', admins='zhouyining jiangwen', members='hesiyu bailu shenzhixing fangzhou yejun linyichen hanfei mengqiu '
        'luoxiaoman suqing chengan admin', created='d-412 11:20', quiet='bailu chengan', remarks={'fangzhou': '研发大群', 'chengan': '产品研发（只看结论）'},
        notice='需求和缺陷以项目里的记录为准，群里说过的事也要补一条。\n线上问题直接 @ 负责人，10 分钟没有回应就打电话。'),
    '客户问题响应': dict(
        owner='chengan', admins='qinzhu', members='luchuan gaoyang weiran jiangwen guomingyuan linyichen suqing fangzhou xutang',
        created='d-268 09:40', approval=True, quiet='guomingyuan', names={'gaoyang': '高扬（餐饮、物流客户）', 'weiran': '魏然（教育、服务业客户）'},
        remarks={'fangzhou': '客户问题'},
        notice='反馈问题请写清三件事：哪家客户、什么现象、什么时候开始。\n有截图的先发截图，处理完由秦竹补到常见问题里。'),
    '周末羽毛球': dict(
        owner='zhaoheng', admins='gaoyang', members='admin qinzhu fangzhou yejun hanfei duheng suqing weiran', created='d-153 12:30',
        quiet='fangzhou suqing', names={'zhaoheng': '赵珩（订场）'}, remarks={'admin': '打球'},
        notice='每周六 9:00 到 11:00，体育馆二层。周四中午报名，场地费按人数分。'),
    '闲置交换': dict(
        owner='duheng', admins='', members='panyue bailu hesiyu yejun qinzhu hanfei weiran', created='d-121 12:40', quiet='weiran',
        notice='只换个人闲置，自取，当面看好再付钱。', banned=('-9 14:20', '群里出现了转让公司资产的信息，先暂停使用。群主补充规则后恢复。')),
    '秋季团建报名': dict(
        owner='admin', admins='zhaoheng', members='chenyu fangzhou hesiyu mengqiu suqing gaoyang qinzhu yaolan panyue linyichen',
        created='d-75 09:30', notice='报名截止后由赵珩统计人数和班车。', dissolved='d-52 18:00'),
}

# 入群申请：群, 申请人, 时间, 说明, 处理人（不写是还没处理）, 同意, 处理时间, 回复
GROUP_REQUESTS = [
    ('四楼搬迁小组', 'panyue', '-1 15:20', '展板要用搬迁的平板车，想进群看时间。'),
    ('四楼搬迁小组', 'hesiyu', '-7 10:12', '我的座位也在四楼，需要搬吗？', 'admin', False, '-7 10:20', '设计组的位置不动，不用进群。'),
    ('四楼搬迁小组', 'jiangwen', '-4 11:32', '想知道搬迁当天会不会断网。', 'zhaoheng', False, '-4 11:50', '不断网，具体时间看公告就行。'),
    ('客户问题响应', 'hanfei', '0 10:42', '维护当晚我在线待命，想进群同步进度。'),
    ('客户问题响应', 'duheng', '-13 16:10', '想收集几个客户案例写稿子。', 'qinzhu', False, '-13 16:40', '案例我单独整理给你，这个群只处理问题。'),
    ('客户问题响应', 'fangzhou', 'd-140 14:05', '看板屏的问题由我来处理。', 'chengan', True, 'd-140 14:12', None),
    ('客户问题响应', 'suqing', 'd-96 10:30', '客户报的缺陷由我复现。', 'chengan', True, 'd-96 10:33', None),
    ('产品研发群', 'yejun', 'd-73 11:05', '新来的前端，知行让我申请加入。', 'guomingyuan', True, 'd-73 11:20', '欢迎。'),
    ('产品研发群', 'admin', '-6 09:30', '内部试用由我来组织，需要同步发布时间。', 'jiangwen', True, '-6 09:36', None),
    ('周末羽毛球', 'yejun', 'd-66 12:20', '我也打球，能参加吗？', 'zhaoheng', True, 'd-66 12:24', '周六见。'),
    ('周末羽毛球', 'hanfei', 'd-101 12:15', '好久没运动了，想跟着练练。', 'zhaoheng', True, 'd-101 12:31', None),
    ('周末羽毛球', 'panyue', 'd-88 18:10', '周末有时间可以来吗？', 'gaoyang', False, 'd-88 18:40', '这周场地满了，下周我再拉你。'),
    ('闲置交换', 'weiran', 'd-90 13:00', '有两本专业书想送人。', 'duheng', True, 'd-90 13:06', None),
]

# ========== 好友 ==========

# 每行：用户: 他的好友，两边都会建立关系
FRIENDS = '''
admin: songhe zhaoheng chenyu tangke yaolan mengqiu xutang luchuan chengan zhouyining guomingyuan jiangwen fangzhou panyue qinzhu luoxiaoman bailu
fangzhou: shenzhixing suqing hesiyu yejun linyichen hanfei zhaoheng gaoyang
guomingyuan: linyichen mengqiu shenzhixing zhouyining chenyu luoxiaoman
chenyu: zhouyining luchuan songhe tangke xutang chengan
tangke: yaolan luchuan
luchuan: gaoyang weiran chengan
chengan: qinzhu jiangwen
qinzhu: gaoyang linyichen
xutang: panyue duheng bailu
panyue: duheng hanfei
jiangwen: hesiyu zhouyining linyichen
bailu: hesiyu
hanfei: linyichen
yaolan: weiran gaoyang
zhaoheng: weiran yejun
suqing: luoxiaoman
duheng: gaoyang
'''

# 单方面的设置：用户, 好友, 设置（置顶、免打扰、拉黑、删除，或“备注 某某”）
FRIEND_MARKS = [
    ('admin', 'songhe', '置顶'), ('admin', 'zhaoheng', '置顶'), ('admin', 'zhaoheng', '备注 赵珩（前台）'),
    ('admin', 'mengqiu', '备注 孟秋 运维'), ('admin', 'panyue', '免打扰'), ('fangzhou', 'shenzhixing', '置顶'),
    ('fangzhou', 'suqing', '备注 苏晴（测试）'), ('guomingyuan', 'mengqiu', '置顶'), ('tangke', 'yaolan', '置顶'),
    ('luchuan', 'gaoyang', '备注 高扬 华东'), ('weiran', 'yaolan', '备注 姚岚（开票）'), ('gaoyang', 'yaolan', '备注 姚岚（开票）'),
    ('linyichen', 'guomingyuan', '置顶'), ('bailu', 'xutang', '免打扰'), ('gaoyang', 'duheng', '拉黑'), ('hanfei', 'panyue', '删除'),
]

# 好友申请里没有成为好友的：申请人, 对方, 时间, 说明, 处理结果（None 是还没处理）, 处理时间, 回复
FRIEND_REQUESTS = [
    ('weiran', 'admin', '0 16:48', '我是销售部魏然，下周有客户来参观，想和你约会客室。', None, None, None),
    ('hanfei', 'admin', '-1 18:06', '我是后端组韩霏，想问一下搬迁那天四楼会不会断电。', None, None, None),
    ('duheng', 'mengqiu', '-13 10:20', '想请你在直播里讲一段设备安装。', False, '-13 11:05', '这周在准备数据库维护，抽不出时间。'),
    ('panyue', 'linyichen', '-8 15:32', '展会演示用的账号想请你开一个。', False, '-8 15:50', '账号找秦竹开，我没有权限。'),
    ('yejun', 'jiangwen', '-2 17:15', '常用应用的几个细节想当面问你。', None, None, None),
]

# ========== 对话 ==========

# “== 群名”或“== 用户 用户”开始一段对话，“[…]”换日期，“时:分 发送人 内容”是一条消息，“-- 用户”表示他只看到这里。
# 日期  [-3] 三个工作日前，[0] 今天，休息日取上一个工作日；[thu-1] 上一周的周四，[sat0] 这一周的周六；[d-74] 74 天前。
#       还没到的时刻会自动略过。
# 内容  开头的 <…> 是特殊消息：图、文件、表情、名片、群名片、素材、转发、语音通话、视频通话、公告、邀请、退出；
#       “^2”引用往上数第 2 条；结尾的 <撤回>、<置顶>、<回执> 是对这条消息的操作。
# 日期词 {sat} 是搬迁和数据库维护的那个周六，{+2} 是 [0] 往后第 2 个工作日，会按说话那天写成“明天”“周六”“下周二”。
CHATS = '''
== 示例科技全员群
[-21]
09:20 zhaoheng 前台有 6 个快递，放在右手边的架子上，路过的同事顺手拿一下。
10:05 admin 三楼会客室的投影线换好了，今天可以正常用。
[-19]
09:30 songhe 今天有两位新同事来办入职手续，在三楼会客室，路过时声音小一点。
[-18]
10:00 zhaoheng 年度体检的三个时段发在公告里了，选好以后直接回我，我来登记。
10:12 fangzhou 我选第二个时段。
10:13 hesiyu 第一个时段，谢谢。
10:40 weiran 我下周出差，第三个时段可以。
10:52 zhaoheng <表情 收到>
[-15]
16:30 zhaoheng 体检时段明天截止，还没选的有 4 位：@高扬 @杜衡 @孟秋 @陆川
16:33 gaoyang 第三个时段。
16:41 luchuan 我也选第三个，和高扬一起。
16:55 mengqiu 第一个时段，刚才在机房没看到。
17:20 duheng 第二个，抱歉拖到现在。
[-12]
10:30 admin 改密码的提醒发在公告里了。超过半年没换过的同事，今天抽两分钟改一下，在个人中心里操作。
10:36 yejun 已改。
10:48 bailu 改好了。
11:02 songhe 改完记得把手机上保存的旧密码也换掉，不然会一直提示登录失败。
[-9]
09:15 zhaoheng 物业今天 14:00 到 16:00 检修五楼空调，要开会的可以改到四楼，云杉和白桦下午都空着。
16:08 zhaoheng 五楼空调修好了，已经恢复。
[-7]
11:40 admin 茶水间的咖啡豆换了一家，今天可以试喝，合不合口味直接在群里说。
11:52 guomingyuan 比上一款好，不酸。
11:58 xutang 偏苦，加奶刚好。
12:03 shenzhixing 支持这一款。
12:20 admin 那就先订两个月。
[-5]
14:06 yaolan 季度关账的时间表发在公告里了，报销单{+2} 17:00 截止。出差票据还压在手里的同事，请尽快提交。
14:12 weiran 上周的差旅我今天交。
14:20 yaolan <素材 差旅报销怎么填最快>
14:26 qinzhu 这个写得清楚，我按步骤填了一遍，五分钟。
[-3]
10:08 admin @所有人 四楼工位{sat}搬迁，测试组搬到靠窗一侧。四楼的同事前一天下班前把个人物品装箱、贴好标签，其他楼层不受影响。 <回执> <置顶>
10:10 zhaoheng 纸箱和标签在前台，每人先领两个，不够再来。
10:24 suqing 收到，测试组要几个箱子我来统计。
10:31 luoxiaoman 测试机由行政统一搬，大家只管个人物品。
10:45 chenyu 辛苦行政的同事。
[-2]
15:15 admin 年会形式的投票开始了，在公告里点链接就能投，{+4}截止。
15:22 duheng 已投。什么时候公布结果？
15:26 admin 截止后第二天。
15:40 hanfei <表情 收到>
[-1]
09:05 zhaoheng 培训室在换投影幕布，这几天的培训请改到多功能厅或者银杏会议室。
16:05 songhe 放假安排发在公告里了。想连着休年假的同事，请在{+3}前提交请假单，方便安排值班。
16:58 songhe 参加搬迁的同事{sat} 8:30 到四楼集合，加班按调休处理，午饭公司订。有忌口的告诉赵珩。
17:02 mengqiu 我不吃香菜。
17:05 zhaoheng 记下了。
[0]
09:12 zhaoheng 前台捡到一把车钥匙，挂着蓝色布条，是谁的？
09:20 jiangwen 我的，马上来拿，谢谢。
11:35 admin 六楼仓库今天下午清点，要取东西的同事请在 14:00 前去。
-- admin
17:36 panyue @林晓 多功能厅的桌椅能不能先不复位？{+1}上午我们想彩排一次，中午前还原。
17:42 duheng 只用前半场，不影响下午的安排。
17:50 zhaoheng 四楼茶水间还有点心，加班的同事可以拿。

== 四楼搬迁小组
[-12]
14:02 admin 四楼搬迁的事都在这个群里说。测试组 22 件设备、6 个工位，搬到靠窗一侧，前端组的位置微调。目标是半天搬完，不影响周一上班。
14:06 luoxiaoman 有 8 台测试机要一直开着跑用例，搬之前我们先停任务。
14:10 mengqiu 网口我来看，先把现有点位数一遍。
14:15 songhe 加班的调休我来登记，名单定了发我。
[-11]
10:20 mengqiu 数完了，靠窗一侧现有 18 个网口，按 6 个工位加 8 台测试机算，还差 4 个。
10:24 admin 加点位要走墙面还是地面？
10:31 mengqiu 走地面线槽就行，不用开墙，一天能做完。
10:33 admin 好，线槽和面板让赵珩一起采购。
10:40 zhaoheng 已经记到采购清单里了。
[-10]
15:20 admin <图 四楼工位图>
15:21 admin 第一版工位图，靠窗从左到右是测试组 6 个位置，中间一排是前端组。
15:34 suqing 最左边的位置挨着空调出风口，能不能换成放设备？
15:38 admin 可以，那里改放测试机架，人往右挪一格。
15:52 luoxiaoman 这样好，测试机离网口也近。
[-8]
11:05 admin <邀请 shenzhixing fangzhou yejun>
11:06 admin 前端组的位置也要动，把知行、方舟、叶钧拉进来。
11:12 shenzhixing 前端组没问题，椅子和显示器支架跟人走就行。
11:20 fangzhou 我那块外接屏是自己的，我自己拿。
11:24 admin 好，个人设备单独贴蓝色标签，搬运公司不碰。
[-7]
16:10 zhaoheng 搬运公司定了，{sat} 8:40 到，四个人加一台平板车，走货梯。物业那边已经登记。
16:18 admin 费用和上次报的一样吗？
16:20 zhaoheng 一样，1,800 元，开专票。
16:26 yaolan 票开公司抬头，备注写“四楼搬迁”，到了直接给我。
[-5]
10:15 admin <文件 四楼搬迁工位表.xlsx>
10:16 admin 新的工位表，请各组核对姓名和工位号，有错的今天告诉我。
10:42 suqing 测试组没问题。
11:03 shenzhixing 叶钧和方舟的工位号写反了。
11:08 admin 已经改过来了，以系统公告里的第二版为准。
[-4]
14:00 mengqiu 新加的 4 个网口测过了，都是千兆。42 个点位全部贴了标签，和图上一致。
14:05 admin <表情 辛苦了>
[-3]
09:50 admin <公告 {sat} 8:30 四楼集合，8:40 搬运公司到。顺序：测试设备、测试组纸箱、前端组纸箱。现场找林晓，搬运公司找赵珩，网络和电源找孟秋。>
10:02 admin <文件 搬迁当天分工.docx>
10:03 admin 分工在这里，分三批搬，时间有冲突的今天说。
10:11 luoxiaoman 苏晴当天晚上还要参加数据库维护后的验证，上午搬完让她先回去休息。
10:13 admin 好，苏晴只负责清点，搬完就可以走。
10:15 suqing 谢谢，那我把清点表提前填好。
[-1]
15:30 suqing 22 件设备都贴了编号，清点表打印了两份。
15:36 zhaoheng 货梯那天 8:00 到 12:00 归我们用，钥匙找物业拿。
16:02 admin <语音通话 12:40 zhaoheng luoxiaoman mengqiu !suqing>
16:18 mengqiu 按刚才说的，交换机最后断电，先搬机架再搬人。
17:10 admin @沈知行 @方舟 @叶钧 前端组今天能装完箱吗？
17:14 shenzhixing 我和叶钧装好了。
17:20 fangzhou 还剩一点，明天上午收尾。
[0]
10:05 fangzhou 装完了，两箱，都贴了 B07。
10:07 admin 好。
14:20 mengqiu 今晚我先给测试机的接线拍照留底，搬过去照着插。
14:25 luoxiaoman 我 18:30 停掉用例任务。
16:40 zhaoheng 搬运公司确认了时间，带队的师傅姓周。
17:05 admin @所有人 下班前关掉显示器和主机，拔下的线放进同一个箱子。{sat} 8:30 四楼见。
-- admin
17:08 suqing 收到。
17:12 yejun 收到，我的箱子放在过道右边了。
[sat0]
08:32 admin 我到了，货梯口有早餐。
08:45 zhaoheng 搬运公司到了，先搬测试机架。
09:50 suqing 22 件清点完，都对得上。
10:20 mengqiu 8 台测试机通电了，网络正常。
11:35 admin 全部搬完，大家可以去三楼吃饭，剩下的纸箱周一再拆。
11:40 songhe 加班时间按 8:30 到 12:00 登记，周一记得在系统里补申请。

== 产品研发群
[-21]
17:22 luoxiaoman 用普通员工账号搜“预算”，能看到财务私有文件夹的标题。缺陷已经提了，@林一辰 先看这条。
17:30 linyichen 看到了，索引里没有存文件夹权限，今晚重建。
17:33 guomingyuan 重建期间搜索会慢一点，20:00 以后再开始。
[-20]
09:18 linyichen 昨晚 21:40 重建完，22 万条记录，用了 38 分钟。现在只返回有权限的内容。
09:35 suqing 我换了三个角色的账号验证，都正常了。
09:36 luoxiaoman <表情 辛苦了>
[-19]
16:40 zhouyining 搜索的结论补一下：先不做日程，等文档标签上线以后再看使用数据。
16:45 jiangwen 好，我写进需求的备注里。
[-17]
10:10 jiangwen 文档评论和标签今天开始开发，需求都在项目里，改动的地方标了黄色。
10:22 hanfei 评论要支持回复吗？
10:25 jiangwen 支持一层回复，不做多层。
10:41 yejun 那列表按时间正序，回复缩进一格，可以吗？
10:44 hesiyu 可以，超过三条回复先收起。
[-14]
15:00 shenzhixing 表格页面切换几十次以后内存一直涨，叶钧定位到了，是离开页面时没有清理监听。
15:06 yejun 修复已经合并，连续切换 50 次，内存稳定在 90 MB 左右。
15:12 guomingyuan 写一段复盘放到知识库，其他页面照着查一遍。
15:14 yejun 好，明天写完。
[-12]
11:25 chengan 有客户把月份写成“9/10 月”，文档一导出就报错。
11:33 hanfei ^1 斜杠被当成目录了，明天修。
11:34 chengan 好，我先告诉客户改成“至”。
[-10]
14:50 jiangwen 首页待办的评审 15:00 开始，在五楼银杏，不在公司的同事从这里进。
15:01 jiangwen <视频通话 46:20 zhouyining hesiyu guomingyuan fangzhou linyichen suqing>
15:55 jiangwen 结论：超时的待办排最前并标红，写明超时多久；不做手动拖动；移动端放到下个迭代。
15:58 zhouyining 同意，按这个范围做。
[-8]
16:20 hesiyu <图 首页待办设计稿>
16:21 hesiyu 首页待办的设计稿更新了，超时用红字加图标，不只靠颜色区分。
16:30 fangzhou ^2 左上角的数字是待办总数还是超时数？
16:33 hesiyu 总数，超时数放在旁边的小标签里。
[-6]
09:40 jiangwen 林晓加进来了，内部试用由她来组织。
09:42 admin 大家好，发布时间定了告诉我一声，我提前通知试用的同事。
09:45 guomingyuan 好，发布前两天在群里说。
[-5]
10:05 linyichen 待办接口统一返回截止时间和超时标记，字段说明写在接口文档里。
10:20 fangzhou 收到，我下午开始联调。
[-3]
11:22 mengqiu <图 监控截图>
11:23 mengqiu 同一个账号 10 秒内刷新 5 次首页，待办接口从 120 毫秒涨到 1.8 秒，数据库连接数也跟着涨。
11:28 guomingyuan 时间点对得上，是统计未读数的那条查询，我来改。
11:40 bailu 1280 宽度的屏幕，首页下面有横向滚动条，是同一批改动吗？
11:43 yejun 不是，是常用应用那一排没换行，我来修。
[-2]
17:38 guomingyuan 未读数改成只在数据变化时重算，读取走缓存，已经发到预发环境，先观察一晚。
17:45 mengqiu 我盯着监控，22:00 和明早各看一次。
[-1]
09:10 mengqiu 昨晚到今早接口都在 150 毫秒以内，连接数平稳。
09:14 guomingyuan <表情 点赞>
09:50 yejun 滚动条修好了，1280 和 1366 都试过。
11:30 suqing 待办数量和列表条数对不上的问题验过了，撤销的单据不再计入，首页和列表都是 11 条。
15:45 guomingyuan {sat} 22:00 数据库维护，预计次日 00:30 前结束，期间系统只读。值班安排在公告里，21:30 在线集合。 <置顶>
15:50 hanfei 收到。
15:52 linyichen 收到，核对清单我再过一遍。
[0]
10:20 fangzhou 切换标签后超时数量不刷新，原因找到了，是切换时没有重新取数，下午合并。
10:35 suqing 合并后叫我，我一起回归。
11:10 mengqiu <文件 数据库升级步骤.docx>
11:11 mengqiu 升级步骤按演练结果改了两处，回退条件写在第 4 步。
14:50 admin 试用名单还在收，人事行政和财务已经报了，销售部下周给我。
14:58 jiangwen 好，反馈统一提到项目的缺陷里，不要在群里零散收。
-- admin
16:40 fangzhou 已合并，预发环境可以验了。
17:20 suqing 切换标签的问题验证通过。
17:35 jiangwen @林晓 试用的部门，能不能每个部门至少有一位主管？批量处理主要是给主管用的。
17:38 zhouyining 同意，主管的意见更要紧。
[sat0]
21:32 mengqiu 人齐了，我先看一遍备份。
22:04 mengqiu 已切换到只读，开始执行。
23:01 mengqiu 升级脚本跑完了，没有报错，@林一辰 可以核对数据。

== 客户问题响应
[-20]
10:15 qinzhu 堇禾药房反馈，月底导出全店工时要等一分多钟。48 家门店，一次导出三个月。
10:22 linyichen 数据量确实大，先建议他们按月导出，十几秒能出来。
10:25 qinzhu 好，我先这样回复客户。
10:40 guomingyuan 长期方案是异步导出，排期里已经有了。
[-16]
14:05 gaoyang 栖陌酒店问，员工在两家店之间支援，工时能不能分开算？
14:12 jiangwen 现在只能算在原门店。跨店借调第一期会支持，下季度上线。
14:15 gaoyang 有准确时间吗？客户想写进续约方案。
14:20 jiangwen 先写“下季度”，评审完我给你具体日期。
[-13]
09:40 qinzhu 砚禾餐饮有 3 家门店的考勤机显示离线。
09:48 linyichen 看了心跳记录，都是今天 7:20 断的，三台在同一个网络下，应该是路由器的问题。
10:30 qinzhu 客户重启路由器后恢复了，打卡记录也补传上来了。
10:32 chengan 写到常见问题里，下次先请客户看路由器。
[-11]
16:10 weiran 北栀美业想试用两周，先开 20 个账号，找谁开？
16:14 chengan <名片 qinzhu>
16:15 chengan 找秦竹，把公司名称和管理员手机号发给她。
[-9]
11:20 qinzhu 临汐政务大厅的 6 块看板屏装好了，有一块偶尔黑屏。
11:26 fangzhou 黑屏的时候是整块不亮，还是只有页面变白？
11:31 qinzhu 整块不亮，过几秒自己恢复。
11:35 fangzhou 那不是页面的问题，请厂家查一下电源。
15:10 qinzhu 换了电源适配器，观察到现在没再出现。
[-7]
14:22 xutang 展会这段时间我不看这个群了，客户案例的事直接找杜衡。
14:23 xutang <退出>
[-4]
11:45 chengan <文件 客户维护通知模板.docx>
11:46 chengan {sat} 22:00 到次日 00:30 系统只读，118 家客户都要确认收到。一天内没回邮件的，打电话。
11:52 qinzhu 前 60 家我来，剩下的按客户经理分。
11:55 luchuan 销售部的两位今天下班前把自己名下的确认完。@高扬 @魏然
12:01 gaoyang 好。
[-3]
17:00 qinzhu 确认了 96 家，还有 22 家没有回音。
17:05 weiran 我这边剩 4 家，明天上午打电话。
[-2]
16:30 qinzhu 115 家已确认，3 家希望改时间。
16:34 chengan 这 3 家我来沟通，都是有夜班的，给他们发一份只读期间的操作说明。
[-1]
10:50 chengan 3 家都同意了，夜班排班提前导出来打印，00:30 以后再补录。
10:53 guomingyuan 感谢，维护结束后我在这里说一声。
[0]
09:45 gaoyang 砺川机械的 8 台考勤机到货了，客户问{+2}能不能派人去装。
09:52 qinzhu 可以，我去，上午 10 点前到。
15:20 weiran 青岑生物的洁净车间问，戴着口罩和帽子能不能识别？
15:28 linyichen ^1 露出眼睛就能识别，准确率会低一些，建议同时发工牌。
15:31 weiran 好，我把工牌加到报价里。

== 周末羽毛球
[thu-4]
12:10 zhaoheng 周六上午两块场地，来的回个 1。
12:12 gaoyang 1
12:15 qinzhu 1
12:20 yejun 1，我带一副新拍子，谁想试可以借。
12:31 admin 这周家里有事，下周来。
[sat-4]
08:52 zhaoheng 到了，7 号和 8 号场。
11:20 gaoyang 今天输给秦竹三局，下周再来。
11:24 qinzhu 你发球别总往一个地方发。
11:40 zhaoheng 场地费每人 28 元，直接给我。
[thu-3]
12:05 zhaoheng 周六照旧，还是两块场地，报名？
12:08 admin 1
12:09 hanfei 1
12:13 duheng 1
12:40 fangzhou 我来不了，周六要陪家人。
[sat-3]
09:05 zhaoheng 正门的停车位满了，后门还有。
11:15 admin 好久没动，胳膊都抬不起来了。
11:18 hanfei 下午热敷一下，明天会好很多。
[thu-2]
12:02 zhaoheng 周六 9 点，人多的话加一块场地。
12:06 weiran 1
12:07 suqing 1
12:11 gaoyang 1
12:12 yejun 1
12:14 qinzhu 1
12:30 zhaoheng 8 个人了，我再订一块。
[sat-2]
11:08 suqing 今天双打配合得不错，下次还和韩霏一组。
11:12 hanfei <表情 没问题>
[thu-1]
12:04 zhaoheng 周六只订到一块场地，先到先打。
12:10 admin 1
12:16 duheng 1，我可能晚到十分钟。
[sat-1]
10:58 admin 今天的球不错，就是场地滑，下次记得带防滑的鞋。
11:03 gaoyang 我下次多带一筒球。
[thu0]
12:08 zhaoheng 这周六四楼搬迁，我和林晓来不了。想打的同事还是 9 点，7 号场，高扬带队。
-- admin
12:11 gaoyang 好，报名的回 1。
12:12 qinzhu 1
12:14 duheng 1
12:20 weiran 1
12:26 gaoyang 四个人正好一块场。@林晓 你的护腕还在我这里，下周带给你。
[sat0]
08:55 gaoyang 到了，7 号场。
11:06 qinzhu 今天二比二，下周决胜负。

== 闲置交换
[-19]
12:40 duheng 出一个九成新的显示器支架，夹桌款，30 元，自取。
12:46 yejun 我要。
12:47 duheng 好，下班给你。
[-15]
12:50 bailu 有人要绿植吗？搬家带不走，两盆龟背竹，送。
12:55 qinzhu 给我一盆。
12:58 hesiyu 另一盆我要，谢谢。
[-10]
13:05 hanfei 想收一个二手显示器，24 寸以上。
13:20 panyue 我家里有一台 27 寸的，明天拍照给你。
[-9]
12:45 panyue 六楼仓库有两把多出来的椅子，有人要吗？ <撤回>
12:52 duheng 仓库的椅子是公司资产，不能转让，先问一下行政。
12:53 panyue 明白，是我没弄清楚。

== 秋季团建报名
[d-74]
10:00 admin 团建定在城西的湿地公园，周六一天，午饭自助。报名的写上要不要坐班车。
10:05 fangzhou 报名，坐班车。
10:06 hesiyu 报名，坐班车。
10:12 mengqiu 报名，自己开车。
10:15 linyichen 报名，坐孟秋的车。
[d-73]
16:20 zhaoheng 目前 23 个人，班车订了一辆，周六 8:00 在公司楼下上车。
[d-53]
17:30 admin 照片都传到企业云盘的“团建”文件夹了。这个群明天解散，谢谢大家。

== admin zhaoheng
[-21]
09:40 zhaoheng 晓姐，打印纸只剩 4 箱了，这周要补吗？
09:43 admin 补，按上次的量订 10 箱，和墨盒一起下单。
09:44 zhaoheng 好，今天就提采购。
[-18]
14:10 zhaoheng 体检机构说可以加一个时段，但要凑满 10 个人。
14:15 admin 先不加，三个时段够了，选不到的同事个别沟通。
14:16 zhaoheng <表情 好的>
[-14]
17:05 zhaoheng 体检时段都收齐了，名单发你。
17:06 zhaoheng <文件 体检时段名单.xlsx>
17:20 admin 收到。第二个时段有 12 个人，提醒机构多安排一位护士。
[-11]
11:00 admin 线槽和 4 个网口面板记到采购清单里，孟秋等着用。
11:02 zhaoheng 已经加了，供应商说明天能送到。
[-7]
15:40 admin <语音通话 03:12>
15:46 zhaoheng 刚和搬运公司谈定，1,800 元，四个人。
15:48 admin 可以，合同我看一眼再签。
[-5]
09:25 zhaoheng 前台的访客证少了两张，我补做了 5 张。
09:31 admin 好，访客离开时记得提醒交回。
[-3]
16:50 zhaoheng 纸箱领走了 26 个，还剩 14 个。
16:52 admin 够用。标签还有吗？
16:53 zhaoheng 有，多打了一版。
[-1]
17:30 admin 搬迁那天的午饭订了吗？一共 9 个人。
17:33 zhaoheng 订了 10 份，有一份不放香菜。
17:35 admin <表情 收到>
[0]
09:10 zhaoheng 物业把货梯钥匙给我了。
09:12 admin 好，先放你那里。
-- admin
17:45 zhaoheng 绿植养护那两家的报价都到了，一家每月 380 元，一家每月 420 元、含换盆。你看选哪家？
17:46 zhaoheng <文件 绿植养护报价对比.xlsx>

== admin songhe
[-20]
10:30 songhe 有两位候选人来面试，帮我留两个小会议室，周二和周四下午。
10:36 admin 订好了，周二 14:00 云杉，周四 15:00 白桦。
[-16]
09:15 songhe 新人培训的资料袋还有多少？
09:20 admin 还有 6 份，这次 3 个人够用。
[-9]
16:00 songhe 下季度的行政预算什么时候能给我初稿？
16:05 admin 后天。办公用品和车辆的数字已经有了，保洁合同还在等报价。
[-7]
11:30 admin <文件 下季度行政预算初稿.xlsx>
11:31 admin 预算初稿，合计 6.8 万元，比这个季度少 4,000 元。
14:20 songhe 看完了。两辆车的保养分开写，唐可会问。
14:28 admin 好，下午改。
[-3]
10:20 songhe 绩效沟通要用两间会议室，从下周一开始，每天上午九点半到十一点半。
10:24 admin 留了白桦和云杉，已经锁住了。
[0]
11:20 songhe 搬迁加班的名单确认一下：你、赵珩、罗小满、苏晴、孟秋，对吗？
11:24 admin 再加上沈知行，他来看前端组的位置。
11:25 songhe 好。
17:48 songhe <语音通话 无人接听>
-- admin
17:52 songhe 陈总问，搬完以后四楼空出来的两个位置给谁用？
17:53 songhe 我想先留给下个月入职的后端同事，你觉得呢？

== admin chenyu
[-17]
09:05 chenyu 周四上午有 6 位客户来访，帮我安排会客室和停车位。
09:08 admin 会客室留好了，停车位登记了两个，车牌发我就行。
09:30 chenyu 车牌还没给，到了再说。
09:32 admin 好，我和保安打过招呼。
[-6]
17:40 chenyu 年会预算你和宋禾先出一版，控制在 8 万以内。
17:45 admin 好，这两天给您。
[-2]
14:00 admin 年会预算：场地 2.6 万、餐饮 3.2 万、礼品 1.4 万，合计 7.2 万。形式等投票结果。
14:30 chenyu 可以。礼品选实用的，标志印小一点。
14:31 admin 明白。
[-1]
18:04 admin <转发 四楼搬迁小组 3>
18:05 admin 搬迁今天的进度，供您参考。
18:10 chenyu 辛苦了，需要我出面协调的直接说。

== admin yaolan
[-15]
15:30 yaolan 上个月的办公用品发票少一张，亮格办公的，金额 1,286 元。
15:38 admin 我找一下，应该在赵珩那里。
16:05 admin 找到了，夹在送货单后面，明天给你。
[-6]
10:10 yaolan 固定资产盘点有 3 件对不上：两台显示器和一把椅子。
10:16 admin 显示器一台在六楼，一台借给市场部做展示，椅子我查一下。
10:50 admin 椅子坏了，月初报废的，单子补给你。
10:52 yaolan 好，我把台账改过来。
[-1]
14:40 yaolan 搬运费的电子发票直接发我邮箱就可以。
14:45 admin 好。

== admin mengqiu
[-13]
11:15 admin 叶钧的电脑内存不够，编译的时候卡，能加一条吗？
11:18 mengqiu 可以，备件里还有两条 16G 的，下午给他装。
15:50 mengqiu 装好了，现在是 32G。
15:52 admin 谢谢，台账我来更新。
[-4]
16:20 mengqiu 四楼交换机的端口快满了，搬完只剩 3 个。下季度预算里加一台？
16:24 admin 加上，型号和价格发我。
16:40 mengqiu 24 口带供电的，2,100 元左右。

== admin jiangwen
[-5]
10:30 jiangwen 你提的“用车要能看到车牌和还车时间”已经写进需求了，列表里加两列。
10:34 admin 太好了，没有这两列我真不敢批量点。
10:36 jiangwen 内部试用的时候你多试试这个功能。

== admin fangzhou
[-10]
14:20 fangzhou 我的椅子扶手松了，可以报修吗？
14:24 admin 可以，在系统里提一张报修单，赵珩会带工具过去。
15:40 fangzhou 已经修好了，谢谢。
[0]
15:05 fangzhou 新工位的插座在左边还是右边？我的显示器电源线比较短。
15:12 admin 右边。线不够长的话，前台有 3 米的插排。
15:13 fangzhou 好，那我不用另外买了。

== admin tangke
[-8]
11:10 tangke 六楼扩容的第二笔进度款，施工方今天来催了。验收单签了吗？
11:18 admin 还差一项，踢脚线补完再签。
11:20 tangke 那等验收单到了再付。
[-2]
17:00 admin 踢脚线补完了，验收单刚上传，在付款申请的附件里。
17:12 tangke 看到了，明天付。

== admin panyue
[-5]
16:10 panyue 展板和易拉宝快到公司了，能不能放在四楼靠电梯的空位？
16:15 admin 四楼要搬迁，先放六楼仓库，钥匙找赵珩。
16:16 admin <名片 zhaoheng>
16:18 panyue 好的，一共 4 块展板、6 个易拉宝。
[0]
16:20 panyue 宣传册印了 800 本，今天送到了，签收人写的你。
16:31 admin 看到了，已经放进六楼仓库。

== admin chengan
[-12]
09:50 chengan 明天上午望岳装备有 5 位客户来访，需要投影和茶水。
09:55 admin 会客室留好了，投影也调过。需要备午饭吗？
09:57 chengan 不用，他们 11:30 走。
[-11]
11:45 chengan 客户说前台接待很细致。
11:50 admin 我转告赵珩。

== admin luoxiaoman
[-8]
13:40 luoxiaoman 测试机架要不要一起换新的？现在的层板有点弯。
13:46 admin 这次先不换，记到下季度预算里。
-- admin
[0]
18:02 luoxiaoman 测试机的任务已经停了，可以断电。

== fangzhou shenzhixing
[-19]
10:00 shenzhixing 组件库 2.6 的迁移说明看了吗？表格的列宽写法变了。
10:06 fangzhou 看了，我列了受影响的页面，一共 12 个。
10:08 shenzhixing 好，你负责排班的 7 个，报表那 5 个给叶钧。
[-15]
14:30 fangzhou 拖拽换班跨月的时候会丢一天，我先写了一条用例复现。
14:36 shenzhixing 是月份从 0 开始算的问题吧？
14:52 fangzhou 对，改好了。跨天、跨月、撤销都过了一遍。
14:53 shenzhixing <表情 点赞>
[-6]
16:45 shenzhixing 叶钧那几个报表页面，你帮忙多看一眼。
16:47 fangzhou 好，我们约了每天下班前过十五分钟。
[-3]
15:42 shenzhixing 待办那个任务的截止时间我往后顺延了，不影响发布，别赶到太晚。
15:45 fangzhou 谢谢。接口今天刚联调上，明天能收尾。
[0]
11:30 shenzhixing 首屏加载现在到多少了？
11:36 fangzhou 2.1 秒，目标是 1.5 秒。图表改成滚动到可见再加载以后还能降一些。
11:37 fangzhou <图 首屏加载对比>
11:41 shenzhixing 不错，剩下的放到下周。

== fangzhou suqing
[-14]
11:20 suqing 批量选择以后翻页，已选的数量是对的，但是回到第一页，勾选框没有亮。
11:25 fangzhou 翻页后没有恢复选中状态，今天改。
16:20 fangzhou <视频通话 09:02>
17:10 fangzhou 改好了，麻烦再验一次。
17:32 suqing 通过。
[-2]
16:20 suqing 切换标签以后超时数量不变，已经提了缺陷，录屏在附件里。
16:26 fangzhou 能复现，明天改。
[0]
17:22 suqing 验证通过了，缺陷我关掉。
17:25 fangzhou 辛苦。

== fangzhou hesiyu
[-8]
17:00 hesiyu 空状态的插图换了新版，白鹭已经上传，直接替换就行。
17:06 fangzhou 好。超时的图标用哪一个？
17:09 hesiyu 用时钟那个，别用感叹号，看着像报错。

== fangzhou zhaoheng
[-10]
14:35 zhaoheng 看到你的报修单了，我三点半过来，工位上留个人就行。
14:37 fangzhou 好，我一直在。

== linyichen guomingyuan
[-13]
10:10 linyichen 报表预计算的方案写好了，每晚 2 点跑一次，失败重试三次。
10:25 guomingyuan 看了。重试之间隔开十分钟，别一直压着数据库。
10:28 linyichen 好，再加一条告警，三次都失败就发消息给我和孟秋。
[-5]
15:10 guomingyuan <语音通话 08:46>
15:22 linyichen 按刚才说的，超时标记放到服务端算。
[0]
17:50 guomingyuan 维护当晚的 18 项检查，你和孟秋对过了吗？
17:55 linyichen 对过了，每一项都写了预期结果。

== guomingyuan mengqiu
[-9]
14:30 mengqiu 测试环境演练完了，全程 47 分钟，比计划少 13 分钟。
14:36 guomingyuan 回退试过吗？
14:38 mengqiu 试过，11 分钟能回到旧版本。
14:40 guomingyuan 好，那两个半小时的窗口足够。
[-1]
16:52 guomingyuan <语音通话 取消>
17:00 mengqiu 刚才在机房。备份做完了，也恢复到另一台机器上验证过。
17:03 guomingyuan <表情 点赞>

== hanfei linyichen
[-16]
11:00 hanfei 评论接口的分页，按时间还是按编号？
11:04 linyichen 按编号，时间可能重复。
[-1]
17:40 hanfei 公告到期以后，首页还会显示几分钟，应该是缓存没清。
17:46 linyichen 到期任务跑完以后把首页的缓存一起清掉。
17:48 hanfei <语音通话 异常 00:41>
17:50 hanfei 信号不好，我打字说。明天先改这条。

== tangke yaolan
[-20]
09:30 tangke 上个月的结转做完了吗？
09:36 yaolan 做完了，还有 3 张凭证等您审核。
09:50 tangke 审完了，可以关账。
[-12]
16:10 yaolan 澄砾电子的实施款到账了六成，剩下的说月底付。
16:15 tangke 提醒陆川那边盯一下。
[-5]
14:10 tangke 供应商的发票还差几张？
14:14 yaolan 还差 3 张，今天逐个催。
[-1]
11:00 yaolan 到了 2 张，云资源那张要等账单。
11:05 tangke 先按上月金额预提。
11:06 yaolan <文件 费用预提明细.xlsx>
[0]
16:05 yaolan 本月的凭证录到昨天了，最近几张请您有空审核。
16:20 tangke 好，我下周一上午集中看。

== tangke luchuan
[-12]
16:20 tangke 澄砾电子的实施款还有四成没到，麻烦你们跟一下。
16:28 luchuan 好，这周我亲自打电话。

== luchuan gaoyang
[-10]
09:10 luchuan 砺川机械二期谈得怎么样？
09:18 gaoyang 客户确认了 8 台考勤机、2 台门禁，合同这周走审批。
09:20 luchuan 好，价格别再让了。
[-6]
11:12 gaoyang <语音通话 拒绝>
11:14 luchuan 在开会，打字说。
11:16 gaoyang 砺川机械的合同已经提交审批，付款分两笔，客户没有意见。
11:40 luchuan <表情 好的>
[-3]
09:25 luchuan 季度回款还剩 5 家，你这边 3 家。今天给我一个准确的付款日期。
09:40 gaoyang 两家说这周付，另一家要重新开票，我已经找姚岚了。
09:41 luchuan <表情 收到>
[0]
17:15 gaoyang 有两家今天到账了，还剩重新开票的那家。
17:18 luchuan 好，辛苦。

== weiran yaolan
[-3]
09:50 weiran 葭屿餐饮要重新开票，抬头少了“管理”两个字。
09:55 yaolan 原来的票请客户退回来，新的今天开。
14:30 yaolan 开好了，电子票发到你邮箱。
14:32 weiran 谢谢，马上转给客户。

== weiran luchuan
[-14]
18:12 weiran <语音通话 忙线>
18:20 weiran 沅汀农业的报价我按标准价出，没有给折扣，您看可以吗？
18:33 luchuan 可以，先看客户反应。

== chengan qinzhu
[-17]
09:20 chengan 上周的客户回访记录整理好了吗？
09:26 qinzhu 整理好了，放在“客户回访”文件夹，按客户分了页。
[-12]
17:10 qinzhu 堇禾药房和筱原便利都说待办列表太长，快到期的容易漏。
17:15 chengan 我明天提给江雯。
[-6]
15:00 chengan <视频通话 17:25>
15:20 qinzhu 季度报告的模板我按刚才说的改，先写数据，再写建议。
[0]
10:10 chengan {+2}去砺川机械，记得带备用电源和工牌样品。
10:12 qinzhu 好，今天下午去领。

== gaoyang qinzhu
[0]
10:20 gaoyang <语音通话 02:05>
10:24 gaoyang 砺川机械那边的联系人姓名和电话写在客户资料里了，到了先找设备科。
10:26 qinzhu 看到了，谢谢。

== chenyu zhouyining
[-7]
10:00 chenyu 客户访谈的结论什么时候能看？
10:05 zhouyining 江雯在整理，下次分享会上讲。先说结论：换班审批和报表导出是提得最多的两件事。
10:08 chenyu 好，下季度的重点就围绕这两件事排。

== chenyu luchuan
[-8]
18:20 chenyu <语音通话 无人接听>
18:41 luchuan 刚才在客户那里，没听到。
18:43 luchuan <语音通话 05:31>
18:50 chenyu 旻川物业续约，折扣不要超过去年。
18:52 luchuan 明白，明天上午给您方案。

== chenyu songhe
[-9]
10:00 songhe 后端工程师的终面约在下周二，由顾明远来面。
10:08 chenyu 好，薪资超过预算的先和我说。

== xutang panyue
[-14]
10:20 xutang 展会主视觉选第二个方向，颜色再沉一点。
10:24 panyue 好，明天出新版。
[-13]
17:30 panyue <图 展板主视觉>
17:31 panyue 新版在这里，主标题放大了一号。
17:45 xutang 可以，按这个做展板和易拉宝。
[-2]
14:16 xutang <视频通话 06:18>
14:25 panyue 宣传册第 6 页的二维码换成新的，印厂还来得及改。

== duheng panyue
[-1]
15:05 duheng 直播要用的背景板，和展板用同一套图吗？
15:10 panyue 用同一套，我裁一版竖的给你。

== jiangwen hesiyu
[-18]
13:50 hesiyu 评论区的回复要不要显示头像？
13:55 jiangwen 要，头像小一号。
[-4]
14:32 hesiyu 超时文案定为“已超时 2 天”，不足一天的写小时数。
14:35 jiangwen 好，我更新到需求里。

== bailu hesiyu
[-7]
15:30 bailu 空状态插图画好了，一共 5 张。
15:34 hesiyu 好看，第三张的人物再小一点。
16:10 bailu <表情 好的>

== zhaoheng weiran
[-18]
12:20 weiran 听说你们周末打球，还收人吗？
12:24 zhaoheng <群名片 周末羽毛球>
12:25 zhaoheng 收，周四中午在群里报名就行。

== luoxiaoman suqing
[-11]
17:05 luoxiaoman 待办的回归范围写好了吗？
17:12 suqing <文件 首页改版回归用例.xlsx>
17:13 suqing 四个模块、三类账号，一共 46 条。
17:30 luoxiaoman 再补两条撤销单据的，其他没问题。
[-4]
10:15 luoxiaoman 冻结前还有 4 个一般缺陷，你先盯导出那两个。
10:18 suqing 好，今天下午能验完。
'''

# ========== 频道 ==========

# 编码, 名称, 头像上的字, 颜色, 状态（0 开启 1 关闭）
CHANNELS = [
    ('company-news', '公司动态', '动', '#1F6F8B', 0),
    ('admin-service', '行政服务', '行', '#2E7D5B', 0),
    ('product-release', '产品更新', '新', '#4A5FA5', 0),
    ('finance-tips', '财务提醒', '财', '#9A6B2F', 0),
    ('learning', '内部课堂', '课', '#7A5C8E', 0),
    ('weekly-digest', '每周摘要', '周', '#6B7280', 1),
]

# 频道编码, 标题, 摘要, 推送时间（None 是还没推送）, 接收人（* 是所有人）, 正文；正文只有一个网址时是链接素材
MATERIALS = [
    ('company-news', '下季度只做三件事', '跨店调度第一期、报表导出提速、续约率 92%。', '-6 11:30', '*', '''
        和各部门讨论后，下季度的重点定为三件事。
        # 跨店调度第一期上线
        先支持借调，不做跨店结算。负责人：周以宁。
        # 报表导出缩短到十秒以内
        先做异步导出，再优化查询。负责人：顾明远。
        # 续约率做到 92%
        按客户规模分三档跟进。负责人：程安。
        其他工作照常进行，和这三件事冲突时，先保证这三件事。'''),
    ('company-news', '六家客户告诉我们的事', '换班审批和报表导出，是提得最多的两件事。', '-1 17:20', '*', '''
        过去两周，产品组访谈了 6 家客户，覆盖便利店、诊所和书店。
        # 换班审批要三步，太长
        门店经理每天要处理十几张换班单，多数只需要一个人点头。改进方案是把三步减到两步。
        # 月底导出工时要等一分多钟
        门店越多越慢，48 家门店导出三个月的数据时最明显。
        # 跨店支援没有办法记工时
        现在只能算在原门店，财务要手工调整。
        完整记录在企业云盘“客户访谈”文件夹。'''),
    ('company-news', '月度分享会回顾：客户现场看到的问题', '三个现场案例，和对应的改法。', '-16 10:00', '*', '''
        上一期分享会由程安主讲，讲了三个客户现场的案例。
        - 考勤机装在逆光的门口，识别要两次以上，改到侧墙后恢复正常
        - 排班表贴在后厨，打印字号太小，改成 A3 横版
        - 店长离职后没有人能审批，建议每家店设两位审批人
        下一期的主题在群里征集。'''),
    ('admin-service', '四楼搬迁须知', '装箱、贴标签、断电，三步做完就可以下班。', '-3 11:00', '*', '''
        {sat_date}上午搬迁四楼工位，测试组搬到靠窗一侧，前端组微调。
        # 前一天下班前
        - 个人物品装进纸箱，贴上姓名和新工位号
        - 关掉显示器和主机，拔下的线放进同一个箱子
        - 贵重物品自己带走
        # 搬迁当天
        搬运从 8:40 开始，预计中午前完成。需要加班的同事可以用三楼会客室。
        现场找林晓，搬运公司找赵珩，网络和电源找孟秋。'''),
    ('admin-service', '报修、领用、用车，分别在哪里提交', '都在“工作台”，三张单子各管一件事。', '-15 09:40', '*', '''
        - 报修：桌椅、灯、空调、打印机坏了，写清位置，拍一张照片
        - 领用：文具、键鼠、转接头，当天 16:00 前提交的当天能领
        - 用车：至少提前半天，写清目的地和预计还车时间
        提交后可以在“我发起的”里看进度。急事直接到前台找赵珩，事后补单。'''),
    ('admin-service', '年度体检前要知道的四件事', '空腹、证件、时段、报告。', '-17 15:00', '*', '''
        - 前一天晚上十点后不要进食，可以喝少量清水
        - 带身份证，按预约的时段到，早到也要排队
        - 体检当天上午算正常出勤，不用请假
        - 报告约两周后寄到公司，由本人签收'''),
    ('admin-service', '会议室预定的三处变化', '10 分钟没人到场会自动释放。', 'd-68 10:30', '*', '''
        - 预定开始 10 分钟后没有人到场，会议室自动释放
        - 单次最长两小时，需要更久的请联系林晓
        - 离开时关掉投影和空调，把白板擦干净'''),
    ('product-release', '全局搜索：审批、文档、人员一次搜全', '顶部只留一个搜索框，结果按类型分组。', '-18 10:20', '*', '''
        # 能搜到什么
        审批单、知识库文档和同事。支持单据编号、标题和正文关键词。
        # 看到的内容和权限一致
        没有权限的文档不会出现在结果里。
        # 找不到的时候
        没有结果时，会给出按部门找人的入口。'''),
    ('product-release', '文档可以评论和打标签了', '讨论留在文档下面，不用再翻聊天记录。', '-8 09:50', '*', '''
        - 每篇文档下面可以评论和回复，被提到的同事会收到通知
        - 文档可以加标签，在列表里按标签筛选
        - 标题里带斜杠的文档，现在可以正常导出'''),
    ('product-release', '预告：首页待办按紧急程度排序', '超时的排最前，今天到期的其次。', '0 09:30', '*', '''
        下一次更新会改首页待办的顺序。
        # 新的顺序
        - 已超时的排最前，标红并写明超时多久
        - 今天到期的其次
        - 其余按截止时间从近到远，没有截止时间的放最后
        # 还有
        常用应用可以自己增删和排序，换一台电脑登录也一致。
        内部试用由林晓组织，想提前试的同事可以找她报名。'''),
    ('product-release', '首页待办使用说明', '帮助中心的图文说明，发布后开放。', None, '', 'https://example.com/help/home-todo'),
    ('finance-tips', '差旅报销怎么填最快', '先传行程单，再填金额，五分钟填完。', '-13 10:10', '*', '''
        - 先上传行程单和发票，日期和金额对着填，不容易错
        - 市内交通按月汇总成一份，不用每次打车都提一张
        - 发票还没有收到的，在备注里写明金额和预计到票时间
        提交前看一眼抬头和税号，退回重填最花时间。'''),
    ('finance-tips', '季度关账前，请先看这三条', '报销单、供应商发票、费用预提的截止时间。', '-5 14:30', '*', '''
        - 报销单：{+2_date} 17:00 前提交，逾期的计入下一季度
        - 供应商发票：{+3_date}前交给姚岚
        - 费用预提：{+4_date}前由各部门确认金额
        有拿不准的，直接问姚岚。'''),
    ('finance-tips', '部门预算执行情况说明', '只发给部门负责人，用于下周的沟通会。', '-2 16:10', 'chenyu zhouyining guomingyuan xutang luchuan chengan songhe admin', '''
        各部门本季度的预算执行情况已经放到企业云盘“预算”文件夹，只有部门负责人能打开。
        - 超过 90% 的科目标了黄色，请准备说明
        - 下季度要调整的，沟通会前把理由写在表里
        沟通会每个部门 15 分钟，由唐可主持。'''),
    ('learning', '新人第一课：公司的产品和客户', '江雯讲产品结构，程安讲客户服务流程。', '-4 16:00', 'yejun qinzhu panyue zhaoheng jiangwen chengan songhe', '''
        培训在三楼培训室，两个小时，带笔记本就可以。
        - 江雯：产品由哪几部分组成，各解决什么问题
        - 程安：客户从签约到上线，要经过哪几步
        - 最后留 30 分钟答疑'''),
    ('learning', '写清楚一条缺陷，只要四句话', '罗小满整理，附两个例子。', '-10 11:00', '*', '''
        - 在哪个页面、用什么账号
        - 做了哪几步
        - 实际看到什么
        - 本来应该看到什么
        能录屏就录屏。复现不了的，写明出现过几次、大概什么时间。'''),
    ('learning', '跨店调度讲解稿', '等方案评审通过后推送。', None, '', '''
        讲三件事：借出、借入、归还。
        评审结束后，由江雯补充示例和截图。'''),
    ('weekly-digest', '第 32 周摘要', '这个频道已经停用，内容并入“公司动态”。', 'd-134 17:30', '*', '''
        - 组件库升级到 2.5
        - 客户服务热线的接听时间改为 9:00 到 21:00
        - 欢迎三位新同事'''),
]

# 特别指定谁还没看哪篇；没有列出的人，最近一天半的推送随机有一部分没看
CHANNEL_UNREAD = {'admin': ['预告：首页待办按紧急程度排序', '六家客户告诉我们的事'], 'fangzhou': ['预告：首页待办按紧急程度排序']}

# ========== 敏感词 ==========

# 开启的词会拦住消息，所以都写成完整的说法，免得误伤正常聊天
SENSITIVE_WORDS = [
    '代开发票', '虚开发票', '刷单返利', '高息贷款', '无抵押放款', '信用卡套现', '网络赌博', '兼职日结五百', '代办证件',
    '出售客户名单', '购买客户数据', '泄露源代码', '私下转账', '绕过审批', '借用工号', '代打卡',
]
SENSITIVE_WORDS_OFF = ['加微信详聊', '内部价转让']

# ========== 表情 ==========

# 表情包：名称, 状态（0 开启 1 关闭）, 图标用哪个表情, 表情
FACE_PACKS = [
    ('办公日常', 0, '收到', ['收到', '好的', '没问题', '辛苦了', '谢谢', '稍等', '开会中', '在路上', '已完成', '请看一下', '加油', '下班了']),
    ('小圆', 0, '微笑', ['微笑', '大笑', '眨眼', '点赞', '思考', '惊讶', '委屈', '困了']),
    ('节日祝福', 1, '新年好', ['新年好', '中秋快乐', '生日快乐']),
]

# 个人收藏的表情
USER_FACES = {
    'admin': ['已阅', '马上到', '先吃饭'], 'zhaoheng': ['快递到了', '马上到'], 'fangzhou': ['在改了', '已合并'],
    'suqing': ['复现了', '已验证'], 'gaoyang': ['合同签了', '在客户这'], 'hanfei': ['在改了'], 'qinzhu': ['已回复'], 'panyue': ['改好了'],
}


# ========== 图片 ==========
# 都用 SVG 现画，体积小，放大也清楚

FONT = 'font-family="PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif"'


def _svg(width, height, *parts):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{"".join(parts)}</svg>'


def _box(x, y, w, h, fill, radius=0, line=None):
    stroke = f' stroke="{line}" stroke-width="2"' if line else ''
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}"{stroke}/>'


def _text(x, y, content, size=24, fill='#1F2933', anchor='middle', weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" {FONT}>{content}</text>'


def _line(points, color, width=3, fill='none'):
    return (f'<polyline points="{" ".join(f"{x},{y}" for x, y in points)}" fill="{fill}" stroke="{color}" stroke-width="{width}" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


# 每个词一个图形和一种底色；图形画在 120×70 的格子里
_SHAPES = {
    'check': _line([(34, 36), (54, 56), (90, 14)], '#fff', 11),
    'clock': '<circle cx="60" cy="35" r="30" fill="none" stroke="#fff" stroke-width="8"/>' + _line([(60, 18), (60, 36), (74, 44)], '#fff', 7),
    'bubble': _box(22, 6, 76, 46, '#fff', 16) + '<path d="M44 48 L40 68 L62 50 Z" fill="#fff"/>',
    'road': _line([(20, 60), (50, 8)], '#fff', 8) + _line([(100, 60), (70, 8)], '#fff', 8) + _line([(60, 60), (60, 46)], '#fff', 6)
            + _line([(60, 32), (60, 20)], '#fff', 5),
    'cup': _box(32, 20, 44, 40, '#fff', 8) + '<path d="M76 28 h8 a10 10 0 0 1 0 22 h-8" fill="none" stroke="#fff" stroke-width="7"/>'
           + _line([(44, 4), (44, 12)], '#fff', 5) + _line([(62, 4), (62, 12)], '#fff', 5),
    'star': '<path d="M60 2 L70 25 L95 27 L76 43 L82 67 L60 54 L38 67 L44 43 L25 27 L50 25 Z" fill="#fff"/>',
    'moon': '<path d="M72 4 a32 32 0 1 0 22 50 a26 26 0 0 1 -22 -50 Z" fill="#fff"/>',
    'eye': '<path d="M20 35 Q60 -4 100 35 Q60 74 20 35 Z" fill="none" stroke="#fff" stroke-width="7"/><circle cx="60" cy="35" r="11" fill="#fff"/>',
    'box': _box(30, 16, 60, 46, '#fff', 5) + _line([(30, 32), (90, 32)], '#0002', 4) + _line([(60, 16), (60, 32)], '#0002', 4),
    'pen': _line([(34, 58), (42, 38), (80, 6), (90, 16), (52, 50), (34, 58)], '#fff', 7),
}
_LABELS = {
    '收到': ('check', '#2F7A6B'), '好的': ('bubble', '#3D7EA6'), '没问题': ('check', '#4C8C4A'), '辛苦了': ('cup', '#B7791F'),
    '谢谢': ('star', '#B4536A'), '稍等': ('clock', '#6B7A8F'), '开会中': ('bubble', '#5B5EA6'), '在路上': ('road', '#3B7C8C'),
    '已完成': ('check', '#2C6E9B'), '请看一下': ('eye', '#8A5FA8'), '加油': ('star', '#C05B3C'), '下班了': ('moon', '#3F4A6B'),
    '新年好': ('star', '#B03A2E'), '中秋快乐': ('moon', '#8A6D2F'), '生日快乐': ('star', '#B4536A'), '已阅': ('eye', '#37738F'),
    '马上到': ('road', '#4C8C4A'), '先吃饭': ('cup', '#B7791F'), '快递到了': ('box', '#8C6239'), '在改了': ('pen', '#5B5EA6'),
    '已合并': ('check', '#6A4C93'), '复现了': ('eye', '#A14A3B'), '已验证': ('check', '#2F7A6B'), '合同签了': ('pen', '#2C6E9B'),
    '在客户这': ('road', '#7A5C8E'), '已回复': ('bubble', '#2E7D5B'), '改好了': ('pen', '#C05B3C'),
}
# 圆脸：（眼睛，嘴）
_EYES = '<circle cx="85" cy="108" r="10" fill="#5B3A1A"/><circle cx="155" cy="108" r="10" fill="#5B3A1A"/>'
_CLOSED = _line([(72, 110), (85, 100), (98, 110)], '#5B3A1A', 7) + _line([(142, 110), (155, 100), (168, 110)], '#5B3A1A', 7)
_SMILE = '<path d="M80 148 Q120 188 160 148" fill="none" stroke="#5B3A1A" stroke-width="8" stroke-linecap="round"/>'
_FACES = {
    '微笑': _EYES + _SMILE,
    '大笑': _CLOSED + '<path d="M74 142 H166 Q160 196 120 196 Q80 196 74 142 Z" fill="#7A2E1D"/><path d="M92 178 Q120 162 148 178 Q138 196 120 196 Q102 196 92 178 Z" fill="#E58A7B"/>',
    '眨眼': '<circle cx="85" cy="108" r="10" fill="#5B3A1A"/>' + _line([(142, 108), (170, 108)], '#5B3A1A', 8) + _SMILE,
    '点赞': _CLOSED + _SMILE + '<path d="M166 214 v-34 l16 -30 q12 0 9 16 l-3 12 h22 q9 0 7 10 l-6 24 q-2 6 -9 6 Z" fill="#F2A33A" stroke="#B9721A" stroke-width="4"/>',
    '思考': '<circle cx="90" cy="100" r="10" fill="#5B3A1A"/><circle cx="160" cy="100" r="10" fill="#5B3A1A"/>' + _line([(140, 78), (176, 70)], '#5B3A1A', 7)
            + _line([(96, 160), (142, 152)], '#5B3A1A', 8) + '<circle cx="92" cy="204" r="16" fill="#F2A33A" stroke="#B9721A" stroke-width="4"/>',
    '惊讶': '<circle cx="85" cy="104" r="13" fill="#5B3A1A"/><circle cx="155" cy="104" r="13" fill="#5B3A1A"/><ellipse cx="120" cy="166" rx="18" ry="24" fill="#7A2E1D"/>',
    '委屈': _EYES + '<path d="M84 172 Q120 138 156 172" fill="none" stroke="#5B3A1A" stroke-width="8" stroke-linecap="round"/>'
            '<path d="M160 126 q13 20 0 28 q-13 -8 0 -28 Z" fill="#6FB4DC"/>',
    '困了': _line([(70, 108), (100, 108)], '#5B3A1A', 8) + _line([(140, 108), (170, 108)], '#5B3A1A', 8) + '<ellipse cx="120" cy="164" rx="14" ry="10" fill="#7A2E1D"/>'
            + _text(192, 64, 'Z', 36, '#6B7A8F', weight=700) + _text(216, 40, 'z', 26, '#6B7A8F', weight=700),
}
FACE_SIZE = 240


def face(name):
    """一个表情，240×240。"""
    if name in _FACES:
        return _svg(240, 240, '<circle cx="120" cy="124" r="98" fill="#FFD25E" stroke="#E0A32E" stroke-width="5"/>', _FACES[name])
    shape, color = _LABELS[name]
    size = {2: 58, 3: 50, 4: 42}[len(name)]
    return _svg(240, 240, _box(14, 24, 212, 192, color, 34), f'<g transform="translate(60 46)">{_SHAPES[shape]}</g>',
                _text(120, 182, name, size, '#fff', weight=700))


def channel_avatar(letter, color):
    return _svg(200, 200, _box(0, 0, 200, 200, color), _text(100, 134, letter, 96, '#fff', weight=600))


def cover(color, title):
    """素材封面，900×383：频道的颜色、几何图形和标题。标题长时在离中间最近的标点后换行。"""
    breaks = [i + 1 for i, c in enumerate(title[:-1]) if c in '：，'] if len(title) > 13 else []
    at = min(breaks, key=lambda i: abs(i - len(title) / 2)) if breaks else len(title)
    lines = [title[:at], title[at:]] if title[at:] else [title]
    top = 210 if len(lines) == 1 else 178
    return _svg(900, 383, _box(0, 0, 900, 383, color), '<circle cx="792" cy="62" r="150" fill="#fff" fill-opacity=".10"/>',
                '<circle cx="860" cy="300" r="96" fill="#fff" fill-opacity=".12"/>', _box(64, 74, 72, 8, '#fff', 4),
                *[_text(64, top + i * 68, part, 50, '#fff', 'start', 600) for i, part in enumerate(lines)])


def _seat_map():
    parts = [_box(0, 0, 960, 600, '#F7F8FA'), _box(30, 70, 900, 500, '#fff', 6, '#9AA5B1'), _text(40, 46, '四楼工位图（第一版）', 26, anchor='start', weight=600)]
    parts += [_box(90 + i * 136, 66, 100, 8, '#7FB3D5') for i in range(6)] + [_text(900, 62, '窗', 18, '#6B7A8F')]
    for i in range(6):  # 靠窗：测试组
        parts += [_box(70 + i * 140, 110, 120, 84, '#DCEFE6', 8, '#6FAF93'), _text(130 + i * 140, 146, f'A0{i + 1}', 20, weight=600), _text(130 + i * 140, 174, '测试组', 17, '#4A5568')]
    for row in range(2):  # 中间：前端组
        for i in range(4):
            x, y = 190 + i * 150, 270 + row * 96
            parts += [_box(x, y, 130, 80, '#DDE7F5', 8, '#7C9BC8'), _text(x + 65, y + 36, f'B0{row * 4 + i + 1}', 20, weight=600), _text(x + 65, y + 62, '前端组', 17, '#4A5568')]
    parts += [_box(60, 470, 190, 74, '#F3E8D5', 8, '#C7A566'), _text(155, 514, '货梯', 20), _box(710, 470, 190, 74, '#EFEFF4', 8, '#A9AFC0'), _text(805, 514, '茶水间', 20),
              _text(480, 520, '过道，宽 1.8 米', 18, '#6B7A8F')]
    return _svg(960, 600, *parts)


def _monitor():
    values = [118, 122, 119, 125, 121, 640, 1210, 1820, 1540, 420, 130, 124, 122]
    links = [22, 23, 22, 24, 23, 61, 97, 138, 121, 58, 26, 24, 23]
    spots = [(110 + i * 64, 470 - value * 0.18) for i, value in enumerate(values)]
    parts = [_box(0, 0, 960, 560, '#1E2530'), _text(40, 50, '首页待办接口', 24, '#E5E9F0', 'start', 600), _text(40, 80, '响应时间（毫秒）与数据库连接数', 17, '#8F9BB3', 'start')]
    for step in range(5):
        parts += [_line([(100, 470 - step * 90), (890, 470 - step * 90)], '#333D4B', 1), _text(86, 476 - step * 90, step * 500, 15, '#8F9BB3', 'end')]
    parts += [_line(spots, '#F0A35E', 4), _line([(110 + i * 64, 470 - value * 1.1) for i, value in enumerate(links)], '#6FB4DC', 3)]
    parts += [_text(110 + i * 64, 502, f'11:{2 * i + 2:02}', 14, '#8F9BB3') for i in range(0, 13, 2)]
    parts += [f'<circle cx="{spots[7][0]}" cy="{spots[7][1]:.0f}" r="7" fill="#F0A35E"/>', _text(spots[7][0] + 16, spots[7][1] - 6, '1,820', 18, '#F0A35E', 'start', 600),
              _box(640, 40, 16, 16, '#F0A35E', 3), _text(664, 54, '响应时间', 16, '#C8D0DC', 'start'), _box(770, 40, 16, 16, '#6FB4DC', 3), _text(794, 54, '连接数', 16, '#C8D0DC', 'start')]
    return _svg(960, 560, *parts)


def _todo_design():
    rows = [('采购申请：四楼网口面板', '已超时 2 天', '#C0392B'), ('请假：韩霏，1 天', '已超时 5 小时', '#C0392B'), ('用车：宁波客户拜访', '今天 17:00 到期', '#B7791F'),
            ('合同用印：砺川机械二期', '明天到期', '#4A5568'), ('报销：11 月差旅', '无截止时间', '#8A94A6')]
    parts = [_box(0, 0, 900, 620, '#EEF1F5'), _box(40, 40, 820, 540, '#fff', 14), _text(72, 96, '待我处理', 28, anchor='start', weight=600), _box(200, 70, 48, 34, '#E8F0F6', 17),
             _text(224, 94, '11', 20, '#2C6E9B', weight=600), _box(262, 70, 104, 34, '#FBE9E7', 17), _text(314, 94, '2 项超时', 18, '#C0392B')]
    for i, (title, due, color) in enumerate(rows):
        y = 134 + i * 86
        parts += [_line([(72, y), (828, y)], '#E4E8EE', 1), f'<circle cx="92" cy="{y + 43}" r="12" fill="none" stroke="{color}" stroke-width="3"/>',
                  _line([(92, y + 36), (92, y + 43), (98, y + 47)], color, 3), _text(122, y + 50, title, 21, anchor='start'), _text(828, y + 50, due, 19, color, 'end', 600)]
    return _svg(900, 620, *parts)


def _load_time():
    bars = [('改版前', 3.4, '#A9B4C2'), ('拆分脚本后', 2.6, '#8FB3CC'), ('图表延后加载', 2.1, '#3D7EA6'), ('目标', 1.5, '#6FAF93')]
    parts = [_box(0, 0, 860, 420, '#fff'), _text(40, 52, '首页首屏加载时间（秒）', 24, anchor='start', weight=600)]
    for i, (name, value, color) in enumerate(bars):
        y = 96 + i * 76
        parts += [_text(196, y + 32, name, 20, '#4A5568', 'end'), _box(216, y, value * 160, 48, color, 6), _text(228 + value * 160, y + 32, value, 22, anchor='start', weight=600)]
    return _svg(860, 420, *parts)


def _poster():
    return _svg(720, 1000, _box(0, 0, 720, 1000, '#16324F'), '<circle cx="560" cy="250" r="260" fill="#2A5D84"/>', '<circle cx="560" cy="250" r="170" fill="#3F86B0"/>',
                '<circle cx="560" cy="250" r="86" fill="#F0A35E"/>', _text(60, 560, '排班这件事', 84, '#fff', 'start', 700), _text(60, 668, '十分钟排完', 84, '#fff', 'start', 700),
                _box(60, 716, 96, 8, '#F0A35E', 4), _text(60, 786, '换班、借调、工时，一张表看清楚', 32, '#C9D8E6', 'start'),
                _text(60, 930, '示例科技 · 协同办公平台', 28, '#8FB0CC', 'start'))


# 名称 → (文件名, 宽, 高, 内容)
IMAGES = {
    '四楼工位图': ('四楼工位图.svg', 960, 600, _seat_map), '监控截图': ('首页待办接口监控.svg', 960, 560, _monitor),
    '首页待办设计稿': ('首页待办设计稿.svg', 900, 620, _todo_design), '首屏加载对比': ('首屏加载对比.svg', 860, 420, _load_time),
    '展板主视觉': ('展板主视觉-第二版.svg', 720, 1000, _poster),
}

# ========== 文件 ==========

# 表格是一行行的单元格，文档是一段段的文字；在主脚本里写成真正的 xlsx 和 docx
FILES = {
    '四楼搬迁工位表.xlsx': [
        ('姓名', '小组', '原工位', '新工位', '纸箱数'), ('罗小满', '测试组', 'C01', 'A02', 2), ('苏晴', '测试组', 'C02', 'A03', 2), ('丁宇航', '测试组', 'C03', 'A04', 1),
        ('测试机架', '测试组', 'C05', 'A01', 0), ('沈知行', '前端组', 'B02', 'B05', 2), ('方舟', '前端组', 'B03', 'B07', 2), ('叶钧', '前端组', 'B04', 'B06', 2)],
    '体检时段名单.xlsx': [
        ('时段', '人数', '备注'), ('第一个时段', 9, '含孟秋、何思雨'), ('第二个时段', 12, '含方舟、杜衡，请机构多安排一位护士'), ('第三个时段', 6, '含高扬、陆川、魏然')],
    '绿植养护报价对比.xlsx': [
        ('项目', '绿安园艺', '青木养护'), ('月费（元）', 380, 420), ('上门次数', '每周一次', '每周一次'), ('换盆', '另收 15 元一盆', '包含'),
        ('枯萎更换', '两周内免费', '一个月内免费'), ('合同期', '一年', '半年起')],
    '下季度行政预算初稿.xlsx': [
        ('科目', '本季度实际（元）', '下季度预算（元）', '说明'), ('办公用品', 14600, 14000, '打印纸改为按季订货'), ('车辆', 18900, 17000, '含一次保养'),
        ('保洁', 21000, 21000, '续约价格不变'), ('会议与接待', 9800, 9000, '茶歇按人数订'), ('设备维修', 7700, 7000, '含四楼交换机 2,100 元'), ('合计', 72000, 68000, '')],
    '费用预提明细.xlsx': [
        ('供应商', '内容', '金额（元）', '依据'), ('星桥云计算服务有限公司', '本月云资源', 65508, '按上月金额'), ('见微广告有限公司', '线上推广', 40280, '对账单'),
        ('捷音通信服务有限公司', '宽带和 400 电话', 2386, '合同'), ('青藤物业管理有限公司', '物业和水电', 6800, '按上月金额')],
    '首页改版回归用例.xlsx': [
        ('编号', '模块', '账号', '步骤', '预期'), (1, '待办', '普通员工', '打开首页', '超时的单据排在最前'), (2, '待办', '部门主管', '在两个标签之间切换', '超时数量随标签变化'),
        (3, '待办', '普通员工', '发起人撤销一张单据', '首页数量减少 1'), (4, '常用应用', '普通员工', '拖动排序后重新登录', '顺序不变'), (5, '公告', '管理员', '公告到期', '首页不再显示')],
    '搬迁当天分工.docx': [
        '四楼搬迁当天分工', '集合时间：8:30，四楼电梯口。搬运公司 8:40 到，走货梯。', '第一批，8:40 到 9:40：测试机架和 22 件测试设备。孟秋断电，苏晴清点，赵珩带路。',
        '第二批，9:40 到 10:30：测试组 6 个工位的纸箱和椅子。罗小满核对位置。', '第三批，10:30 到 11:20：前端组的纸箱和显示器支架。沈知行核对位置。',
        '11:20 到 12:00：通电、测网络、清理纸箱。', '有问题先找林晓。'],
    '数据库升级步骤.docx': [
        '生产数据库升级步骤', '1. 21:30 在线集合，确认备份可用。', '2. 22:00 切换到只读，通知客户成功部。', '3. 执行升级脚本，预计 40 分钟。',
        '4. 回退条件：23:40 还没有完成，或者核对项有两项以上不一致，立即回退。', '5. 林一辰逐条核对 18 项数据。', '6. 苏晴验证登录、排班、导出三条主流程。', '7. 恢复读写，由顾明远通知大家。'],
    '客户维护通知模板.docx': [
        '系统维护通知', '尊敬的客户：', '为了提高查询速度，我们将在周六 22:00 至次日 00:30 升级数据库。期间可以登录和查看，不能提交和修改。',
        '需要在这段时间排班的门店，请提前导出并打印班表，维护结束后再补录。', '如果这个时间不方便，请在两天内联系您的客户经理。', '示例科技 客户成功部'],
}
