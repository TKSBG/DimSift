# DimSift · 机械图纸压线检查

**把 CAD 输出的矢量 PDF 交给 DimSift，点一下问题清单，就能在原图上看清哪条线压住了哪个字。** 检查在本机完成，支持中英文离线报告和 JSON。

[**在线审图**](https://tksbg.github.io/DimSift/?lang=zh#flange/before) · [**试算尺寸链**](https://tksbg.github.io/DimSift/tolerance.html?lang=zh#spindle) · [**下载 Windows 离线包与技能**](https://github.com/TKSBG/DimSift/releases/latest) · [English](README.md)

[![四套中望机械版 A3 工程图的检查与修订复查](docs/assets/dimsift.gif)](https://tksbg.github.io/DimSift/?lang=zh#flange/before)

## 四个可以切换的案例

解压后打开 [demo.html](demo.html)，在第二排选择零件。切换时会保留当前的模型、审图、复查或卡片页面。四个零件都有成对的中望机械版 A3 图、可旋转模型和可填写的工艺与首检卡。

| 零件 | 试着回答 | A 版候选 → B 版 |
|---|---|---|
| [DS-001 阶梯法兰套](examples/flange/after.pdf) | 分布圆直径公差能代替位置度吗？ | 4 → 0 |
| [DS-002 空心阶梯轴](examples/spindle/after.pdf) | 35 是量到环槽的哪一侧？ | 4 → 0 |
| [DS-003 槽孔定位板](examples/plate/after.pdf) | 长圆槽标注 30，为什么总长是 46？ | 3 → 0 |
| [DS-004 双孔连杆](examples/link/after.pdf) | 两个锪孔分别与哪个直孔配对？ | 4 → 0 |

[独立读图答案、模型和图卡](docs/case-review.md) · [三例几何核对](docs/case-geometry.md)。计数单位为相交的 PDF 对象对，一条线可能同时压住直径数值和偏差。

## 先试一张图

下载并解压源码包，双击根目录的 [demo.html](demo.html)。演示无需安装 Python。可以拖动 STEP 三维预览，点击图上标记查看放大图，切换 B 版复查，再打开 [工艺卡和首件检验卡](examples/flange/workshop.pdf) 填写练习。仅三维预览需要 WebGL 2。

示例是独立设计的阶梯法兰套。两张 A3 工程图均由中望 CAD 机械版输出，采用第一角画法、B-B 轴向剖视和端视图。可以先关掉标记，试着找出被遮住的四处信息。

<details>
<summary>展开查看答案</summary>

| 图号 | 线压字 | 文字重叠 | 记录 |
|---|---|---|---|
| DS-001-A | 22±0.05、Φ146±0.05、Φ52H7 | 8 个通孔与锪孔说明叠在一起 | [4 处](examples/flange/before.json) |
| DS-001-B | 未检出 | 未检出 | [0 处](examples/flange/after.json) |

A 版人为加入三条细线并挪近两行说明。B 版清除这四处干扰。两版都用同一个 STEP 核对了端面 21 个圆和 B-B 剖面 27 段轮廓，详见[几何核对方法](docs/geometry.md)。这项脚本只支持本示例的固定视图布局。

[独立读图记录](docs/blind-review.md)还展示了一个容易误解的地方。分布圆直径公差不能代替八个孔相对基准 A 的位置度。
</details>

## 查自己的图

Windows 离线包需要 64 位 Python 3.12。解压后先运行 `install.cmd`，再把 PDF 拖到 `review.cmd`。直接运行 `review.cmd` 可查内置样例。

源码安装需 Python 3.10 及以上。建议使用独立虚拟环境，在源码根目录运行以下命令。

```sh
python -m pip install .
dimsift inspect examples/flange/before.pdf --lang zh --html review.html --json review.json
dimsift inspect examples/flange/after.pdf --lang zh --html revised.html --json revised.json
```

双击输出的 HTML。把示例路径换成自己的 PDF 即可，路径含有空格时加引号。也可以用 `python -m dimsift` 代替 `dimsift`。HTML、JSON 均可选，默认保护已有文件。确认可以替换旧报告时加 `--force`。

| 退出码 | 含义 |
|---|---|
| 0 | 已检查内容里未检出压线或叠字 |
| 1 | 发现碰撞，A 版示例预期返回此值 |
| 2 | 输入、参数或输出异常 |
| 3 | 检查范围不完整，即使有检出项也须查看警告 |

## 检查能力与边界

先读取 PDF 的文字和矢量描边，再筛出几何上可能相交的位置，在小范围内按实际渲染的笔画核对。默认以 480 dpi 比较，`--dpi` 可设为 180 到 1600。报告采用**纸张左下角为原点的毫米坐标**，仅用于定位图面问题。零件尺寸应按标注读取。

- 出图时尽量保留可检索文字与矢量描边。扫描图、转曲文字、纯填充线条、批注及表单字段可能无法覆盖。旋转页会跳过笔画核实。白色遮挡、裁剪、透明度、浅色和特殊字形可能引起误报或漏报。
- 报告不能证明尺寸完整、几何公差正确或满足某项国标。所有配套图卡仅供教学，禁止据此生产。
- 命令行检查无需 CAD 授权、网络或大模型。HTML 内有原图预览，JSON 中有图面文字和坐标，请按原图的保密等级管理。交给智能体前须另行确认数据去向。

## 这段轴到底有多长

打开[空心阶梯轴修订图](https://tksbg.github.io/DimSift/?lang=zh#spindle/after)。右端面到槽右壁是 35，槽宽 7，所以槽左侧轴段长为 206 − 86 − 24 − 7 − 35 = **54 mm**。各环独立取极限时为 **53.70～54.30 mm**。在[试算页](https://tksbg.github.io/DimSift/tolerance.html?lang=zh#spindle)把总长公差改成 ±0.05，区间就会缩到 **53.75～54.25 mm**。这张图没有给出该段的装配验收限值。

[装配练习](https://tksbg.github.io/DimSift/tolerance.html?lang=zh#fit)给了明确目标。最小间隙初始为 −0.02 mm，试着把壳体和垫片公差分别改成 ±0.04 和 ±0.02，观察结果能否落入 0.02～0.18 mm。数据在浏览器本地计算。下载的 `stack.json` 可用 `python -m dimsift.tolerance stack.json --pretty` 复算。

```sh
python -m dimsift.tolerance examples/tolerance/stack.json --pretty
python -m dimsift.tolerance examples/tolerance/allocate.json --pretty
python skills/view-planning/scripts/plan_views.py skills/view-planning/assets/proposals.json
```

[八个公差工具](docs/tolerance.md)覆盖配合、极限叠加、公差分配、约束条件下的极值、测量判定、过程能力、基准约束和几何公差采样。用 `python -m pip install ".[mcp]"` 选装 MCP 支持，启动命令为 `python -m dimsift.tolerance.mcp`。另可用 `python -m pip install ".[geometry]"` 安装 [STEP 剖切与投影工具](skills/view-planning/SKILL.md)所需的依赖。

## 五个可独立安装的 Skill

从 [skills](skills) 选择需要的完整子目录，复制到智能体的技能目录，例如 `~/.codex/skills/`。先确认没有同名技能，保留各自的模板和脚本。新开会话使用，运行图面检查的环境需能找到 `dimsift`。

| Skill | 可以这样提问 |
|---|---|
| [drawing-review](skills/drawing-review/SKILL.md) | 帮我查这两版 PDF 的压线与叠字，逐项核实解决情况，确认原标注仍在。 |
| [blind-drawing-review](skills/blind-drawing-review/SKILL.md) | 让独立审图员只看图还原特征，再和设计意图对照，标出未能确定的地方。 |
| [machining-review](skills/machining-review/SKILL.md) | 逐项核对工序、基准和检验覆盖，用附带的脚本计算最坏情况余量。 |
| [view-planning](skills/view-planning/SKILL.md) | 比较两套布图的视图方向、比例、尺寸归属和预留空间。另可提取单实体 STEP 的剖切交线及保留侧投影。 |
| [tolerance-review](skills/tolerance-review/SKILL.md) | 算极限，找出最坏组合，核对基准与几何公差采样假设。 |

## 需要读取 CAD 原生标注时

[中望机械版 MCP](https://github.com/TKSBG/zwcad-mechanical-mcp) 可以只读解析受支持的 DXF 实体。若 Windows 上有多个按需使用的 stdio MCP 服务，可用 [EngGate](https://github.com/TKSBG/EngGate) 管理它们的启动与空闲退出。两个项目均可单独使用。

[测试与贡献](CONTRIBUTING.md) · [Apache-2.0](LICENSE) · 独立项目，与中望软件无隶属关系。
