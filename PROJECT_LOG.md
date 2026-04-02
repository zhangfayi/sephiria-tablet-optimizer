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
