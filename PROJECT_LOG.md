# Sephiria 石板求解项目日志

## 项目说明

这个项目不是复刻游戏，也不是修改游戏源码。

项目目标是：
- 把《Sephiria》里的石板系统抽离出来
- 用中文名、明确的数据结构和独立资源整理石板资料
- 后续在 `6x6` 背包约束下，计算不同石板组合的最优摆放方案
- 输出最合适的增幅效果和可解释的排版结果

上下文约定：
- 尽量不继续修改游戏原始项目 `sephiria-inventorier-main`
- 后续开发优先使用当前目录下的新文件
- 石板图片优先使用中文资源目录 `tablets_images_cn`
- 这份日志用于快速恢复上下文，所以会记录目标、数据来源、已确认规则和关键改动

## 数据来源

- 中文名单：`/Users/zfy/leetcode/sephiria/新版本石板中文名称.txt`
- 差异修正：`/Users/zfy/leetcode/sephiria/略有差异的石板.txt`
- 原始代码定义：`/Users/zfy/leetcode/sephiria/sephiria-inventorier-main/data.py`
- 原始偏移逻辑：`/Users/zfy/leetcode/sephiria/sephiria-inventorier-main/logic_utils.py`
- 原始石板图片：`/Users/zfy/leetcode/sephiria/sephiria-inventorier-main/tablets_images`

## 已确认规则

- 背包按 6 列建模，后续求解目标是标准 `6x6`
- 石板本体占 1 格
- `directions` 表示石板对周围格子的作用
- 效果值可能是：
  - 正整数：加成
  - 负整数：减成
  - `UNLOCK`：解锁效果
  - `ROW` / `COL` / `SLASH` / `TOP` / `BOTTOM`：特殊范围效果
- 中文名称作为当前项目主名称
- 图片资源需要保留，并且使用中文命名版本更方便后续展示与调试
- 用户新增放置限制：
  - `善意`：只能放在最后一行
  - `正义`：只能放在第一列或者最后一列
  - `遮阳`：只能放在第一行
- 用户要求：以后修改时不要自动运行代码，改完即可

## 历史改动

### 2026-04-02 第一次整理

- 读取原始 `data.py`、`logic_utils.py`、`solver.py`
- 整理出石板韩文列表、图形示意和特殊效果规则
- 新建文档：
  - `/Users/zfy/leetcode/sephiria/石板中韩对照图示.md`
- 文档中加入：
  - 中韩名称对照
  - 图形示意
  - 对应图片
  - “中文名单里没有直接对应项，但代码里存在”的补充部分

### 2026-04-02 中文名称映射整理

- 读取 `/Users/zfy/leetcode/sephiria/新版本石板中文名称.txt`
- 按中文语义对照韩文石板名
- 形成当前使用的中文命名体系

### 2026-04-02 差异修正

用户在 `/Users/zfy/leetcode/sephiria/略有差异的石板.txt` 中指出了 4 个图形差异。

已确认并修正：
- `到来 / 도래`
- `团结 / 화합`
- `滋养 / 양육`

关于 `善意 / 선의`：
- 曾一度按“左 `+1`、右 `-1`”修正
- 后续用户再次确认，正确版本应为“左 `+1`、右 `+1`”
- 最终已按用户最新确认修正

受影响文件：
- `/Users/zfy/leetcode/sephiria/sephiria-inventorier-main/data.py`
- `/Users/zfy/leetcode/sephiria/石板中韩对照图示.md`

备注：
- 这些修正已经同步到当前项目的新数据整理中
- 后续应尽量避免继续依赖原项目内部逻辑作为唯一真值

### 2026-04-02 新建独立石板目录模块

新建文件：
- `/Users/zfy/leetcode/sephiria/tablet_catalog.py`

作用：
- 用中文名定义全部石板
- 保留韩文名、品质、旋转信息、约束和原始方向数据
- 为后续求解器提供统一的数据入口

当前约定：
- `TABLETS` 是完整石板列表
- `TABLET_BY_NAME` 可按中文名查询
- `get_tablet()` / `list_tablets()` 作为基础访问接口

特别处理：
- 原项目里 `확신` 重复定义了两次
- 新模块中只保留一份 `确信 / 확신`

### 2026-04-02 中文图片资源独立化

新增目录：
- `/Users/zfy/leetcode/sephiria/tablets_images_cn`

处理方式：
- 从原始目录复制石板图片
- 不继续重命名或修改游戏原始资源
- 在当前项目目录中生成中文命名图片副本

目的：
- 避免继续污染游戏源码目录
- 方便后续 UI、调试、文档、求解结果展示

当前状态：
- 已生成中文命名图片文件
- `tablet_catalog.py` 已改为优先引用 `tablets_images_cn`

### 2026-04-02 图片路径中文化收口

- 将 `tablet_catalog.py` 的图片路径规则进一步收口为中文资源优先
- 默认图片路径改为直接使用中文文件名推导
- 仅对少数扩展名为 `.png` 的文件保留显式文件名

目的：
- 后续减少韩文图片名映射的维护成本
- 让“石板中文名 -> 图片文件”这条链路更直接

## 下一步建议

- 基于 `tablet_catalog.py` 新建独立求解器，例如 `tablet_solver.py`
- 明确评分模型：
  - 单格加成怎么累计
  - 多块石板冲突怎么处理
  - `UNLOCK` 如何建模
  - `ROW/COL/SLASH/TOP/BOTTOM` 如何精确计分
- 输入形式建议支持：
  - 指定石板和数量
  - 指定背包大小，默认 `6x6`
  - 输出最优排布、总分、每格贡献明细

### 2026-04-02 独立求解器第一版

新建文件：
- `/Users/zfy/leetcode/sephiria/tablet_solver.py`

当前实现：
- 目标固定为 `6x6`
- 输入为“石板中文名 -> 数量”
- 石板数量较少时使用精确搜索
- 石板数量较多时使用“贪心初始化 + 局部搜索”的混合启发式
- 输出总分、正向总分、UNLOCK 数、布局和每格增幅

当前评分假设：
- 石板本身占据的格子不能吃到增幅
- 总分等于所有非石板格子的增幅总和，允许正负抵消
- `positive_score` 额外统计所有正增幅之和
- `UNLOCK` 目前只统计数量，不参与总分
- `ROW/COL/SLASH/TOP/BOTTOM` 当前按范围效果直接作用到对应格子

已做样例验证：
- `遮阳=3`
- 结果会把 3 个遮阳放到最上排，使最下排得到 `+3`
- 该样例输出总分为 `18`

### 2026-04-02 放置限制补充

根据用户补充，独立求解器侧新增以下强制放置约束：
- `善意` 只能放在最后一行
- `正义` 只能放在第一列或最后一列
- `遮阳` 只能放在第一行

实现方式：
- 在 `/Users/zfy/leetcode/sephiria/tablet_catalog.py` 中使用当前项目自己的约束名
- 在 `/Users/zfy/leetcode/sephiria/tablet_solver.py` 中增加 `placement_allowed()` 统一校验
- 贪心、局部搜索、精确搜索都统一遵守这些放置限制

备注：
- 这些限制是当前项目自己的规则补充，不要求继续回写到游戏原始项目
- 本次修改按用户要求，没有自动运行代码验证

### 2026-04-02 求解器语法修复

用户指出 `/Users/zfy/leetcode/sephiria/tablet_solver.py` 存在语法问题。

已修复：
- `improve_solution()` 中循环体的缩进错误
- `standalone_value()` 中一个容易混淆的变量复用问题

说明：
- 本次只修文件，不自动运行代码
- 继续遵守“修改时不自动执行代码”的约定

### 2026-04-02 可视化前端第一版

新增文件：
- `/Users/zfy/leetcode/sephiria/webapp.py`
- `/Users/zfy/leetcode/sephiria/webui/index.html`
- `/Users/zfy/leetcode/sephiria/webui/style.css`
- `/Users/zfy/leetcode/sephiria/webui/app.js`

目标：
- 提供一个独立于游戏源码的可视化石板工作台
- 左侧展示石板库与图片
- 中间展示可拖拽的 `6x6` 棋盘
- 右侧展示当前组合、每格增幅和摆放明细
- 支持“自动求解当前石板组合”

当前交互：
- 石板可从左侧拖到棋盘
- 棋盘上的石板可再次拖动换位置
- 点击棋盘上的石板会旋转
- 右键棋盘上的石板会移除
- 点击“自动求解当前石板组合”会调用求解器返回一组最优摆法

后端接口：
- `GET /api/tablets`
- `POST /api/evaluate`
- `POST /api/solve`

备注：
- 这次只完成文件落地，不自动运行服务
- 前端直接使用当前项目的中文图片资源和中文石板目录

### 2026-04-02 前端图片显示修复

现象：
- 网页界面能出来，但石板图片没有正确显示

原因：
- 图片文件名使用中文
- 浏览器请求静态资源时会进行 URL 编码
- `/Users/zfy/leetcode/sephiria/webapp.py` 在映射 `/images/...` 路径时没有先做 URL 解码，导致服务端找不到真实文件

修复：
- 在 `translate_path()` 中对请求路径增加 `unquote()` 解码

备注：
- 本次只修文件，不自动运行代码

### 2026-04-02 前端缩放功能

用户希望页面可以放大和缩小。

本次调整：
- 在棋盘头部加入“缩小 / 放大”按钮
- 显示当前缩放百分比
- 棋盘和右侧增幅网格共用同一个缩放倍率
- 缩放范围目前限制在 `70%` 到 `180%`
- 容器允许滚动，避免放大后内容被裁切

涉及文件：
- `/Users/zfy/leetcode/sephiria/webui/index.html`
- `/Users/zfy/leetcode/sephiria/webui/style.css`
- `/Users/zfy/leetcode/sephiria/webui/app.js`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-08 指定行增幅目标

项目用途回顾：
- 本项目用于独立计算 Sephiria 石板排版，并允许用户通过附加目标引导自动求解
- 目前已经支持：
  - 整体分布目标
  - 指定格子目标
- 但有些需求不是某一个格子，而是希望“某一整行里有几个几级增幅”

本次需求：
- 新增一个可以选择“某一行有几个几级增幅”的目标选项

本次调整：
- `/Users/zfy/leetcode/sephiria/webui/index.html`
  - 新增“指定行增幅”面板
  - 新增启用开关
  - 新增“添加行条件”按钮
- `/Users/zfy/leetcode/sephiria/webui/style.css`
  - 新增行目标表单布局样式
- `/Users/zfy/leetcode/sephiria/webui/app.js`
  - 新增行目标状态
  - 每条规则包含：
    - 行
    - 级数
    - 数量
  - 支持多条增删改
  - 自动求解时将 `row_target_enabled` 与 `row_targets` 提交给后端
- `/Users/zfy/leetcode/sephiria/webapp.py`
  - `/api/solve` 新增接收并解析行目标规则
- `/Users/zfy/leetcode/sephiria/tablet_solver.py`
  - 新增行目标比较签名
  - 统计指定行中“恰好等于某级数”的非石板格数量
  - 在同分方案中优先满足这些行目标

当前优先级口径：
- 若启用指定格子目标：
  - 先比较指定格子目标
  - 再比较指定行目标
  - 再比较整体分布目标
- 若未启用格子目标但启用了行目标：
  - 先比较行目标
  - 再比较整体分布目标
- 若这些都关闭：
  - 回退到原有偏好策略

备注：
- 本次只改文件，不自动运行代码

### 2026-04-08 指定格子增幅目标

项目用途回顾：
- 本项目用于独立计算 Sephiria 石板排版，并支持通过附加偏好引导自动求解
- 除了“想要多少个 5 分、4 分、3 分格子”这种总体目标外，用户还会关心某些具体坐标是否达到足够增幅
- 这种需求通常来自某些神器必须放在特定位置，只有该格子增幅到位才有意义

本次需求：
- 新增一个功能，可以指定某个格子的目标增幅级数
- 需要支持同时指定多个格子

本次调整：
- `/Users/zfy/leetcode/sephiria/webui/index.html`
  - 在右侧面板新增“指定格子增幅”区域
  - 新增启用开关
  - 新增“添加格子”按钮
- `/Users/zfy/leetcode/sephiria/webui/style.css`
  - 新增专门用于格子目标行的四列表单布局
- `/Users/zfy/leetcode/sephiria/webui/app.js`
  - 新增格子目标状态
  - 每条规则包含：
    - 行
    - 列
    - 目标级数
  - 支持多条增删改
  - 发送到后端时转成 0-based 坐标
  - 求解过程中也会一并禁用这些输入项
- `/Users/zfy/leetcode/sephiria/webapp.py`
  - `/api/solve` 新增接收：
    - `cell_target_enabled`
    - `cell_targets`
- `/Users/zfy/leetcode/sephiria/tablet_solver.py`
  - 新增针对指定格子的比较签名
  - 当格子目标开启时：
    - 自动求解会在同分方案中优先满足这些指定坐标的目标级数
    - 若目标格子被石板占用，则按该格实际不可用处理
    - 若同时启用了总体“目标增幅筛选”，则格子目标优先级更高

当前口径：
- “指定格子增幅”用于处理具体坐标的目标级数
- “目标增幅筛选”用于处理整体分布目标
- 两者都关闭时，求解器退回原有偏好规则

备注：
- 本次只改文件，不自动运行代码

### 2026-04-07 自动求解 3 分钟硬超时

项目用途回顾：
- 本项目提供 Sephiria 石板排版的自动求解能力
- 在石板数量较多、搜索空间较大时，自动求解可能持续较久
- 服务器资源较紧张时，需要避免单次求解长时间占用 CPU 与内存

本次需求：
- 为自动求解增加时间限制
- 超过 `3` 分钟后直接放弃本次求解

本次调整：
- `/Users/zfy/leetcode/sephiria/tablet_solver.py`
  - 新增 `DEFAULT_MAX_SOLVE_SECONDS = 180.0`
  - 新增 `SolveTimeout` 异常
  - 在精确搜索、贪心初始化、局部搜索、重启循环中统一检查总 deadline
  - 超过总时限时直接中断求解
- `/Users/zfy/leetcode/sephiria/webapp.py`
  - `/api/solve` 固定以 `180` 秒作为单次求解总上限
  - 超时后返回：
    - `timeout: true`
    - 对应说明文字
- `/Users/zfy/leetcode/sephiria/webui/app.js`
  - 前端识别超时响应
  - 显示“求解超时”状态文案
  - 避免被 `finally` 中的默认“求解中”文案覆盖

当前口径：
- 单次自动求解最长运行 `3` 分钟
- 超时后直接放弃本次结果
- 用户仍可手动重新求解，或先减少石板/缩小目标条件后再尝试

备注：
- 本次只改文件，不自动运行代码

### 2026-04-07 筛选面板默认值与文案收口

项目用途回顾：
- 本项目用于独立计算 Sephiria 石板排版，并支持通过目标分布筛选器调节自动求解偏好
- 页面默认值和文案需要尽量贴合当前常用玩法，避免一打开就显得过满或过重

本次调整：
- `/Users/zfy/leetcode/sephiria/webui/index.html`
  - 单格上限输入默认值从 `7` 改为 `5`
  - 删除“设置你想要的各分数格子数量，自动求解会在同分方案里优先靠拢”这句说明
- `/Users/zfy/leetcode/sephiria/webui/style.css`
  - 调整目标增幅筛选面板头部布局
  - 让“启用筛选”开关保留更舒服的留白位置
- `/Users/zfy/leetcode/sephiria/webui/app.js`
  - 单格上限兜底默认值从 `7` 改为 `5`
  - 目标增幅筛选默认示例收缩为 `3` 条：
    - `5 -> 2`
    - `4 -> 3`
    - `3 -> 5`

当前默认口径：
- 单格上限默认：`5`
- 目标增幅筛选默认示例：`3` 条

备注：
- 本次只改文件，不自动运行代码

### 2026-04-07 目标增幅筛选器

项目用途回顾：
- 本项目用于独立计算 Sephiria 石板在不同背包格数下的更优排版
- 用户既可以手动拖拽石板，也可以调用自动求解
- 除了总分外，求解器还支持通过附加偏好在同分方案里挑选更符合目标的排版

本次需求：
- 将右侧原本的“当前石板组合”和“摆放明细”替换为筛选功能
- 用户希望直接指定想要的增幅格子数量，例如：
  - `1` 个 `7`
  - `1` 个 `6`
  - `2` 个 `5`
  - `3` 个 `4`
  - `5` 个 `3`
  - `3` 个 `2`
  - `3` 个 `1`
- 需要支持：
  - 开启/关闭筛选
  - 添加更多条件
  - 删除条件

本次调整：
- `/Users/zfy/leetcode/sephiria/webui/index.html`
  - 将右侧两个信息面板替换为“目标增幅筛选”面板
  - 新增启用开关
  - 新增“添加条件”按钮
- `/Users/zfy/leetcode/sephiria/webui/style.css`
  - 新增筛选器行布局和面板样式
  - 关闭筛选时面板以弱化样式显示
- `/Users/zfy/leetcode/sephiria/webui/app.js`
  - 新增前端筛选规则状态
  - 默认预填一组 `7/6/5/4/3/2/1` 示例条件
  - 支持添加、删除、修改规则
  - 自动求解时把筛选条件提交给后端
- `/Users/zfy/leetcode/sephiria/webapp.py`
  - `/api/solve` 新增接收：
    - `target_filter_enabled`
    - `target_rules`
- `/Users/zfy/leetcode/sephiria/tablet_solver.py`
  - 新增目标分布比较签名
  - 当筛选开启且存在规则时：
    - 优先比较当前方案与目标分布的匹配程度
    - 仍然以总分作为第一优先级
    - 也就是说它是在“同分方案中”更偏向满足目标分布

当前口径：
- 筛选关闭时：
  - 完全不参与求解
  - 求解器继续按现有偏好规则运行
- 筛选开启时：
  - 自动求解会优先贴近用户指定的各分数字段数量
  - 主要用于“我想要几个 7、几个 6、几个 5 ...”这种目标导向排版

备注：
- 本次只改文件，不自动运行代码

### 2026-04-04 背包格数改为直接输入

项目用途回顾：
- 本项目用于独立计算 Sephiria 石板在不同背包格数下的更优排版
- 初始背包按用户最新确认，采用 `5x6 = 30` 格
- 前端需要允许用户快速切换背包容量，以适配不同阶段或不同道具组合

本次需求：
- 不再使用固定的 `+2` 扩增按钮
- 改为由用户直接输入背包格数
- 下限 `18`，上限 `48`

本次调整：
- `/Users/zfy/leetcode/sephiria/webui/index.html`
  - 将“扩增背包 +2”按钮改为“背包格数”数字输入框
  - 默认值设为 `30`
  - 输入范围设为 `18-48`
- `/Users/zfy/leetcode/sephiria/webui/app.js`
  - 删除原先基于固定序列的扩增切换逻辑
  - 新增 `clampSlotCount()`，对输入值统一做边界钳制
  - 背包格数修改后会同步：
    - 更新 `slotCount`
    - 重新整理棋盘有效格
    - 重绘棋盘
    - 重新计算当前分数
  - 求解过程中会暂时禁用这个输入框

当前口径：
- 默认背包：`30`
- 可填写范围：`18` 到 `48`
- 仍然按每行 `6` 列建模，最后一行允许是不满的真实有效格

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 初始背包改为 5x6

项目用途回顾：
- 本项目用于独立计算 Sephiria 石板在不同背包格数下的更优排版
- 前端负责拖拽摆放与自动求解，后端负责评分与搜索
- 背包形状会影响合法格子、扩增逻辑、求解上限和页面文案

本次修正：
- 用户确认之前把初始背包数量记错了
- 正确的初始背包不是 `6x6 = 36`
- 而是 `5x6 = 30`

本次调整：
- `/Users/zfy/leetcode/sephiria/tablet_solver.py`
  - `BASE_SLOT_COUNT` 从 `36` 改为 `30`
  - `EXPANDED_SLOT_COUNT` 从 `38` 改为 `32`
  - CLI 描述改为“5x6 起始背包独立求解器”
  - 超量报错文案改为更通用，不再写死 `6x6`
- `/Users/zfy/leetcode/sephiria/webapp.py`
  - `/api/solve` 和 `/api/evaluate` 默认 `slot_count` 从 `36` 改为 `30`
- `/Users/zfy/leetcode/sephiria/webui/app.js`
  - 前端初始 `slotCount` 改为 `30`
  - 初始棋盘行数改为 `5`
  - 扩增序列改为：`30 -> 32 -> 34 -> 36 -> 30`
  - 扩增按钮激活条件改为“大于 30”
  - 棋盘标题会随当前格数同步更新
- `/Users/zfy/leetcode/sephiria/webui/index.html`
  - 页面文案从“6x6 背包”改为“5x6 起始背包”

当前口径：
- 以这次修正为准
- 初始背包：`5x6 = 30`
- 扩增后：`32 / 34 / 36`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 高分优先定义调整

项目用途回顾：
- 本项目用于计算 Sephiria 石板在不同背包格数下的更优排版
- 自动求解除了总分，还支持同分时的偏好策略
- 这些偏好策略的语义需要尽量贴近用户自己的配装目标

本次需求：
- 用户明确了“高分优先”的真实含义
- 不是“更多满上限格”
- 而是“高分段整体更多”，例如上限为 7 时，更关注 3-6 分格子占比和总量

本次调整：
- 在 `/Users/zfy/leetcode/sephiria/tablet_solver.py` 中：
  - 将原先偏向“满上限格数量”的签名逻辑，改为“高分段签名”
  - 当前高分段定义为：`3` 分到单格上限之间的所有正分格
  - 比较顺序为：
    - 高分段格子数量
    - 高分段总分
    - 正分格子数量
    - 正分总分

当前口径：
- `高分优先`
  - 偏向中高分格整体更多、更厚
- `梯度优先`
  - 仍按 `上限 / 上限-1 / ... / 1` 的完整梯度逐级比较

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 梯度优先修正

项目用途回顾：
- 本项目用于独立计算 Sephiria 石板在 36 / 38 / 40 / 42 格背包中的更优摆法
- 用户既可以手动拖拽查看增幅，也可以启用自动求解
- 同分时允许通过不同偏好策略选择更符合目标的排版

本次问题：
- 用户反馈“梯度优先”打开后，多次测试看起来几乎没有变化

问题定位：
- `/Users/zfy/leetcode/sephiria/tablet_solver.py` 中的 `gradient_histogram_signature()` 曾被错误地写到 `Solution` 类外面
- 同时 `high_distribution` 的比较顺序里，`max_cell_score` 排在过于靠前的位置
- 这会导致很多同分方案先被“峰值更高”分出胜负，后面的梯度分布比较很难真正生效

本次调整：
- 将 `gradient_histogram_signature()` 放回 `Solution` 类内部
- 调整 `high_distribution` 的 tie-break 顺序为：
  - 总分
  - 梯度分布直方图
  - 稠密高分签名
  - 峰值
  - 覆盖损失
  - 原始分
  - 正向分
  - UNLOCK

结果说明：
- 现在“梯度优先”会先比较 `上限分 / 次高分 / 更低高分` 的整体分布
- 不会再轻易被单个峰值格抢走优先级
- 更符合“7、6、5、4、3 这些高分层级都尽量更厚”的目标

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 求解中断按钮

项目用途回顾：
- 本项目是独立于游戏源码的 Sephiria 石板排版与求解工具
- 目标是让用户用中文石板数据、中文图片和可视化前端，手动摆放或自动求出更优的背包增幅方案
- 当前前端支持 36 / 38 / 40 / 42 格背包，后端负责评分与自动求解

本次需求：
- 用户希望在自动求解耗时较长时，可以主动停止求解
- 目的不是只让前端按钮恢复，而是尽量中断后端的实际搜索，避免服务器长时间占用 CPU

本次调整：
- 在 `/Users/zfy/leetcode/sephiria/webui/index.html` 中新增：
  - `停止求解` 按钮
  - 可切换的求解状态标题和说明文案
- 在 `/Users/zfy/leetcode/sephiria/webui/app.js` 中新增：
  - 当前求解请求的 `AbortController`
  - 当前求解的 `solve_id`
  - 点击停止后，先请求 `/api/cancel`，再中断当前前端请求
  - 求解状态文案支持从“求解中”切换为“正在停止”
- 在 `/Users/zfy/leetcode/sephiria/webapp.py` 中新增：
  - 全局求解取消事件表
  - `/api/cancel` 接口
  - `/api/solve` 可按 `solve_id` 注册并清理取消事件
- 在 `/Users/zfy/leetcode/sephiria/tablet_solver.py` 中新增：
  - `SolveCancelled` 异常
  - `ensure_not_cancelled()` 协作式取消检查
  - 在精确搜索、贪心初始化、局部搜索和重启循环中定期检查取消标记

实现说明：
- 这是“协作式中断”，不是强杀线程
- 当前解算流程在关键循环里会尽快察觉取消请求并退出
- 因为 Python 标准库 HTTP 服务和当前求解器都不是抢占式中断，所以停止按钮点击后仍可能有极短的收尾时间
- 但相比单纯取消浏览器请求，这个版本已经会尽量减少服务器继续空转

备注：
- 本次只改文件，不自动运行代码

### 2026-04-02 同分时优先单格高分

用户补充偏好：
- 在总分一样的前提下，优先选择“单格子增幅更高”的方案

本次调整：
- 在 `/Users/zfy/leetcode/sephiria/tablet_solver.py` 中新增 `max_cell_score`
- 方案比较顺序更新为：
  - 更高的 `score`
  - 更高的 `max_cell_score`
  - 更少的 `covered_bonus`
  - 更高的 `raw_score`
  - 更高的 `positive_score`
- 前端状态栏同步增加“峰值”指标

备注：
- 本次只改文件，不自动运行代码

### 2026-04-02 单格增幅上限

用户补充规则：
- 单个格子的最高增幅限制为 `7`

本次调整：
- 在 `/Users/zfy/leetcode/sephiria/tablet_solver.py` 中新增 `MAX_CELL_SCORE = 7`
- 评分时每个格子的最终可用分数按 `min(cell_score, 7)` 处理
- `score`、`positive_score`、`raw_score`、`covered_bonus`、`max_cell_score` 都统一基于封顶后的格子分数计算

备注：
- 当前只是求解器规则更新
- 本次只改文件，不自动运行代码

### 2026-04-02 前端可填写单格上限

用户要求：
- 前端界面需要一个可填写的限制输入框
- 因为不同情况下，单格上限不一定固定为 `7`

本次调整：
- 在前端顶部动作区新增“单格上限”数字输入框
- 手动摆放评分时会把该值传给 `/api/evaluate`
- 自动求解时会把该值传给 `/api/solve`
- CLI 也新增 `--max-cell` 参数

涉及文件：
- `/Users/zfy/leetcode/sephiria/tablet_solver.py`
- `/Users/zfy/leetcode/sephiria/webapp.py`
- `/Users/zfy/leetcode/sephiria/webui/index.html`
- `/Users/zfy/leetcode/sephiria/webui/style.css`
- `/Users/zfy/leetcode/sephiria/webui/app.js`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 求解中提示

用户希望前端在自动求解时有明确提示。

本次调整：
- 在页面主区域新增“求解中”状态条
- 自动求解期间显示提示文案和旋转指示器
- 求解按钮、清空按钮、单格上限输入框在求解期间会临时禁用
- 求解完成后自动恢复

涉及文件：
- `/Users/zfy/leetcode/sephiria/webui/index.html`
- `/Users/zfy/leetcode/sephiria/webui/style.css`
- `/Users/zfy/leetcode/sephiria/webui/app.js`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 求解提示默认隐藏修复

问题现象：
- 页面刚打开，还没有开始求解时，“求解中”提示已经一直显示

原因：
- `index.html` 中状态条带有 `hidden`
- 但 `style.css` 里的 `.solver-status { display: flex; }` 覆盖了浏览器默认的隐藏表现

修复：
- 新增 `.solver-status[hidden] { display: none !important; }`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 棋盘内显示格子增幅

用户希望：
- 6x6 背包中每个格子的增幅直接显示在左上角
- 正增幅用绿色数字
- 负增幅用红色数字
- 石板占用格如果上面本来有增幅，虽然不生效，也要照样标出来

本次调整：
- 在棋盘格左上角新增增幅数字层
- 数值来源于 `/api/evaluate` 返回的 `cell_scores`
- 即使格子被石板占用，仍然显示该格原始增幅
- 颜色规则：
  - 正数绿色
  - 负数红色
  - 0 为淡色

涉及文件：
- `/Users/zfy/leetcode/sephiria/webui/style.css`
- `/Users/zfy/leetcode/sephiria/webui/app.js`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 同分偏好开关拆分

用户进一步细化了同分偏好：
- 一个开关用于“高分优先”
  - 在单格上限为 `7` 时，更偏向出现更多 `7`
- 再加一个开关用于“梯度优先”
  - 除了多个 `7`，也更偏向出现更多 `6/5/4/3`
- 两个开关不能同时打开

本次调整：
- 前端新增两个互斥开关：
  - `高分优先`
  - `梯度优先`
- 后端将同分偏好统一为 `tie_break_mode`
- `高分优先` 对应 `capped_cells`
  - 优先更多满上限格
- `梯度优先` 对应 `high_distribution`
  - 优先整体更厚的高分分布

涉及文件：
- `/Users/zfy/leetcode/sephiria/tablet_solver.py`
- `/Users/zfy/leetcode/sephiria/webapp.py`
- `/Users/zfy/leetcode/sephiria/webui/index.html`
- `/Users/zfy/leetcode/sephiria/webui/style.css`
- `/Users/zfy/leetcode/sephiria/webui/app.js`

备注：
- 默认关闭，不影响原有求解偏好
- 本次只改文件，不自动运行代码

### 2026-04-03 同分偏好语义修正

用户反馈：
- `高分优先` 和 `梯度优先` 的表现像是反了
- 实测中打开 `高分优先` 反而较少出现多个上限格
- 打开 `梯度优先` 反而更容易出现多个上限格

原因：
- 旧版 `高分优先` 的比较逻辑参考了“当前方案自己的最高值”
- 这会导致它并不真正盯住“单格上限值本身”，从而语义偏移

本次修正：
- `高分优先`
  - 明确改为优先比较“等于单格上限的格子数量”
  - 然后再看正向格数量和正向总量
- `梯度优先`
  - 改为比较从上限值向下的完整高分直方图
  - 例如上限为 `7` 时，会按 `7/6/5/4/3/2/1` 的数量序列比较
  - 这样它才符合“也会出现多个 6、5、4、3”的语义

涉及文件：
- `/Users/zfy/leetcode/sephiria/tablet_solver.py`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 头部控件区重排

用户希望：
- 删除头部的介绍文案
- 将 `单格上限`、`高分优先`、`梯度优先`、`自动求解`、`清空棋盘` 的排版整理得更整齐

本次调整：
- 移除主区域顶部的介绍性标题与英文文案
- 改为更紧凑的控制条布局
- 将输入、偏好开关、动作按钮分成三个分组
- 保持移动端下的自适应换行

涉及文件：
- `/Users/zfy/leetcode/sephiria/webui/index.html`
- `/Users/zfy/leetcode/sephiria/webui/style.css`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 扩增背包支持

用户补充游戏规则：
- 默认背包为 `6x6 = 36` 格
- 可以通过扩增背包道具再增加 `2` 格
- 最多只扩增一行，所以扩增后为 `38` 格
- 这 `2` 格位于第七行前两个位置

由此带来的形状规则：
- 扩增后底边不是整整一行
- 而是：
  - 第七行前两格
  - 第六行后四格

本次调整：
- 求解器新增 `slot_count`
  - 支持 `36` 和 `38`
- `ROW/COL/TOP/BOTTOM/SLASH/BACK_SLASH` 等范围效果改为只作用于有效背包格
- 前端新增 `扩增背包 +2` 按钮
- 打开后切换到 `38` 格形状，并保留合法位置上的石板
- 无效格会以占位样式显示，不可放置
- `/api/evaluate` 和 `/api/solve` 均接收 `slot_count`

用户举例对应的实现含义：
- 扩增后 `遮阳(BOTTOM +1)` 会命中真实底边：
  - 第七行前两格
  - 第六行后四格
- 如果 `基础` 放在扩增出来的两个格之一：
  - 整行效果只会命中该行其他有效格
  - 自身所在格仍然不会吃到自己的效果

涉及文件：
- `/Users/zfy/leetcode/sephiria/tablet_solver.py`
- `/Users/zfy/leetcode/sephiria/webapp.py`
- `/Users/zfy/leetcode/sephiria/webui/index.html`
- `/Users/zfy/leetcode/sephiria/webui/style.css`
- `/Users/zfy/leetcode/sephiria/webui/app.js`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 扩增背包层数修正

用户进一步确认：
- 第七行不只是前两个格
- 扩增背包可以继续补满
- 因此实际可用格数应支持：
  - `36`
  - `38`
  - `40`
  - `42`

本次调整：
- 前端不再把扩增背包当成“开/关”
- 改为循环切换：
  - `36 -> 38 -> 40 -> 42 -> 36`
- 按钮文案会显示当前已扩到的格数

说明：
- 求解器底层对 `slot_count` 本来就是通用的
- 这次主要修正的是前端交互和显示逻辑

涉及文件：
- `/Users/zfy/leetcode/sephiria/webui/app.js`
- `/Users/zfy/leetcode/sephiria/PROJECT_LOG.md`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 善意底边限制修正

用户确认：
- `正义` 维持现状，不修改
- `善意` 需要按“真实最后一行”理解

规则含义：
- `36` 格时：最底一整行都算最后一行
- `38/40/42` 格时：
  - 第七行已有的格子算最后一行
  - 第六行中那些下方没有格子的右侧部分，也同样算最后一行

本次修复：
- 在 `/Users/zfy/leetcode/sephiria/tablet_solver.py` 的 `placement_allowed()` 中
  将 `last_row` 从“最后一层整行”改为“该列下方已经没有有效格”

结果：
- `善意` 现在会按非矩形背包的真实底边限制摆放
- `正义` 仍保持“左右整列”的现有规则

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 占用格负数显示修复

用户发现：
- 石板占用格如果本来是负数，前端左上角有时显示成 `0`

原因：
- `/Users/zfy/leetcode/sephiria/tablet_solver.py` 中 `evaluate()` 在累积 `cell_scores` 时，
  会直接跳过被石板占用的格子
- 这导致前端拿到的并不是“原始格子效果”，而是“已经排除了占用格后的效果”

修复：
- `cell_scores` 现在改为累计所有格子的原始效果，不再因为石板占用而跳过
- 总分计算阶段仍然保持：
  - 石板占用格不计入实际得分
  - 占用格上的正增幅记入 `covered_bonus`
- 这样前端既能看到被覆盖掉的正数，也能看到被覆盖掉的负数

结论：
- 之前如果石板压在负数格上，这个负数确实不会参与最终得分计算
- 现在这一点保持不变，只是显示修正为“如实展示该格原始效果”

备注：
- 本次只改文件，不自动运行代码

### 2026-04-03 范围石板不作用于自身格

用户指出：
- `基础` 虽然是整行 `+1`，但石板自身所在格不应被自己的效果加成
- 石板格只能被其他石板增幅，不能被自己增幅

review 结果：
- 不只是 `基础`
- 所有使用范围型关键字的石板都有同样的问题，包括：
  - `聚集`
  - `转移`
  - `正义`
  - `基础`
  - `同时性`
  - `反抗`
  - `遮阳`
  - `边界`
  - `光辉`
  - `奇迹`
  - `勇气`

本次修复：
- 在 `/Users/zfy/leetcode/sephiria/tablet_solver.py` 中统一处理：
  - 范围效果命中自身格时直接跳过
  - 因此石板自身所在格不会吃到自己的整行/整列/斜线/边界效果
  - 但仍然可以被其他石板增幅

同时调整前端：
- 删除右侧重复的“每格增幅”面板
- 因为棋盘内部已经直接显示每格增幅

涉及文件：
- `/Users/zfy/leetcode/sephiria/tablet_solver.py`
- `/Users/zfy/leetcode/sephiria/webui/index.html`
- `/Users/zfy/leetcode/sephiria/webui/app.js`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-02 服务端部署参数化

用户计划将项目迁移到服务器 `/home/admin`。

本次调整：
- 将 `/Users/zfy/leetcode/sephiria/webapp.py` 默认监听地址从 `127.0.0.1` 改为 `0.0.0.0`
- 新增命令行参数：
  - `--host`
  - `--port`

目的：
- 便于在服务器上直接启动并从外部访问
- 启动时不需要再去改源码里的监听地址

示例：
- `python3 webapp.py`
- `python3 webapp.py --host 0.0.0.0 --port 8000`

备注：
- 本次只改文件，不自动运行代码

### 2026-04-02 requirements 文件补充

用户在服务器环境部署时，希望补一份 `requirements.txt`。

本次调整：
- 新增 `/Users/zfy/leetcode/sephiria/requirements.txt`

当前结论：
- 项目目前没有第三方 pip 依赖
- 但运行时需要 `Python >= 3.10`

原因：
- 当前代码使用了较新的 Python 类型标注与语法特性
- 服务器上的 `Python 3.6.8` 不能直接运行当前项目

备注：
- 本次只改文件，不自动运行代码

### 2026-04-02 覆盖增幅纳入评价

用户补充：
- 石板较多时，石板占用已经有增幅的格子是不可避免的
- 这种被覆盖掉的增幅也需要被明确考虑

本次调整：
- 在 `/Users/zfy/leetcode/sephiria/tablet_solver.py` 中新增：
  - `raw_score`：所有格子的原始总增幅
  - `covered_bonus`：被石板占用而无法利用的正向增幅
- 求解器比较方案时改为优先：
  - 更高的 `score`
  - 更少的 `covered_bonus`
  - 更高的 `raw_score`
- 前端状态栏同步展示：
  - 原始增幅
  - 覆盖增幅

备注：
- 本次只改文件，不自动运行代码
