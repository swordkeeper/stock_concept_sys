# 概念关联网页说明（三列概念对照与手动连线）

> 对应前端页面：`frontend/src/pages/ConceptBoard.tsx`（浏览器标题“概念板块对照视图 · 股票概念辅助系统”）
> 对应任务记录：TASK-020（页面与接口）、TASK-021（拖动排序）、TASK-022（手动连线）、TASK-023（线段删除）
> 本项目仅为研究辅助工具，页面与文档内容不构成投资建议。

## 1. 页面目的

“概念关联网页”用于把三个数据源经过筛选（filter）后的概念板块并列展示在同一屏中，方便人工对照概念差异并手动建立概念之间的关联关系：

- 左列：**同花顺** 筛选后概念（348 个）
- 中列：**通达信** 筛选后概念（265 个）
- 右列：**开盘啦** 筛选后概念（685 个）
- 三列合计 **1298 个**概念

页面提供三类人工操作：

1. 在列内**手动拖动气泡**调整概念顺序（不提供上下箭头按钮）；
2. 点击两个不同列的气泡，**手动建立曲线连线**；
3. 鼠标悬停在线段上显示 `×` 标记，**双击线段删除连线**。

当前阶段不自动计算概念匹配关系，连线完全由用户手动建立；气泡最前端的数字位已预留三位数宽度，目前统一占位为 `1`，后续可接入匹配结果。

## 2. 需求清单

| 序号 | 需求 | 实现结果 |
| --- | --- | --- |
| 1 | 三列分别展示同花顺、通达信、开盘啦的概念，且必须是 filter 之后的结果 | 通过接口读取三个数据源筛选后的 `*_sectors.csv` |
| 2 | 概念以扁平气泡展示，不使用圆形球体 | 使用 `border-radius: 999px` 的扁平胶囊气泡 |
| 3 | 气泡内展示概念名称，最前端展示数字 | 前导数字位固定宽度 `38px`，可容纳三位数，当前统一为 `1` |
| 4 | 初始阶段不做连线 | 初始页面不显示任何连线 |
| 5 | 可手动拖动气泡改变位置，不要保留上下箭头 | 列内使用原生 HTML5 拖放排序，无箭头按钮 |
| 6 | 点击一列气泡后再点击另一列气泡，显示一条曲线连线 | 点击选中后跨列点击生成三次贝塞尔曲线，可多条 |
| 7 | 鼠标移到线段上出现标记，双击线段删除 | 悬停显示曲线中点圆形 `×` 标记，双击删除该连线 |

## 3. 数据来源与接口

### 3.1 后端接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/v1/concepts/sources` | 按“同花顺 → 通达信 → 开盘啦”固定顺序返回三组筛选后概念 |

实现分层：

- 路由：`backend/app/api/v1/routes/concepts.py`，挂载于 `backend/app/api/v1/router.py` 的 `/concepts` 前缀；
- 服务：`backend/app/services/concept_service.py` 的 `ConceptService.list_sources()`；
- 模型：`backend/app/schemas/concept.py` 的 `ConceptItem`、`ConceptSourceGroup`、`ConceptSourcesResponse`；
- 存储：复用 `backend/app/storage/file_store.py` 的 `FileStore.load_sectors(source_id)`，读取：
  - `backend/data/ths/ths_sectors.csv`（348 条）
  - `backend/data/tdx/tdx_sectors.csv`（265 条）
  - `backend/data/kaipanla/kaipanla_sectors.csv`（685 条）

响应结构示例（截断）：

```json
{
  "sources": [
    {
      "source": "ths",
      "source_name": "同花顺",
      "count": 348,
      "concepts": [{ "code": "308614", "name": "阿尔茨海默概念" }]
    },
    {
      "source": "tdx",
      "source_name": "通达信",
      "count": 265,
      "concepts": [{ "code": "海峡西岸", "name": "海峡西岸" }]
    },
    {
      "source": "kaipanla",
      "source_name": "开盘啦",
      "count": 685,
      "concepts": [{ "code": "801001", "name": "芯片" }]
    }
  ]
}
```

说明：数据文件中的开盘啦 `source_name` 为“开盘啦/开盘红”，页面按固定显示名返回“开盘啦”；接口直接读取筛选后的主文件，因此不会包含被 filter 移除的概念。

### 3.2 前端数据流

```text
ConceptBoard.tsx
  → hooks/useConceptSources.ts
  → api/concepts.ts（fetchConceptSources）
  → api/client.ts（统一 /api/v1 前缀与错误处理）
  → 开发环境 Vite 代理 /api → http://localhost:8000
```

## 4. 设计与思考过程

### 4.1 为什么不用 G6 等图形库

前期曾用临时 G6 页面验证“三列节点排列”的视觉效果，但正式页面没有采用 G6，原因如下：

- 正式页面需要大量精细的 DOM 交互：气泡内文字省略、列内独立滚动、HTML5 拖动排序、点击选中、悬停显示标记、双击删除；
- 连线层只需要 SVG 曲线与简单鼠标事件，用原生 React + SVG 即可完成，无需引入额外图库依赖；
- 原生 DOM 方案与项目现有 Vite + React + TypeScript 结构一致，样式、布局与交互全部可控，便于后续扩展。

因此最终方案是：**三列使用普通 DOM 列表，连线使用覆盖在列容器上方的绝对定位 SVG 层**。

### 4.2 页面布局与视觉

- 页面占满视口高度：顶部为标题区与筛选后概念总数，中间为三列等高面板，底部为操作提示与免责声明；
- 三列面板各自内部纵向滚动，列头固定，避免 1298 个概念把整个页面拉得过长；
- 采用低亮度深蓝背景与柔和文字颜色，避免刺眼；三列分别使用柔和强调色：
  - 同花顺：`#7fb4dd`（蓝）
  - 通达信：`#7cc4a5`（绿）
  - 开盘啦：`#d2ac6b`（琥珀）
- 列头展示序号（01/02/03）、数据源名称、筛选后概念数量。

### 4.3 扁平气泡与数字位

- 气泡使用 `border-radius: 999px` 形成扁平胶囊形，而非圆形球体；
- 气泡宽度使用 `width: fit-content; min-width: 142px; max-width: 100%`，保持气泡观感，超长概念名使用省略号；
- 前导数字位 `.concept-pill__value` 固定 `width: 38px`、`font-variant-numeric: tabular-nums`，可稳定容纳三位数；
- 当前统一传入 `PLACEHOLDER_VALUE = 1`，后续接入匹配结果时替换该值即可。

### 4.4 列内拖动排序

- 采用原生 HTML5 Drag and Drop，不引入第三方拖拽库；
- `ConceptColumn` 内部维护当前列的 `concepts` 顺序状态，并在数据更新时与 `group.concepts` 同步；
- 拖动时记录 `dragIndex` 与插入位置 `dropIndex`，根据鼠标在目标气泡上半区还是下半区决定插入到其前或后；
- 放置时在 `drop` 事件中根据鼠标位置重新计算插入位置，避免依赖 `dragover` 状态更新的时序；
- 拖动中源气泡降低透明度，目标插入位置显示一条强调色细线；
- 不渲染任何上下箭头或按钮，仅保留手动拖动交互；
- 拖动排序仅限同一列内，不跨列移动，避免破坏数据源归属。

### 4.5 手动点击连线

交互状态机（`ConceptBoard.tsx` 的 `handleSelect`）：

| 当前状态 | 点击位置 | 结果 |
| --- | --- | --- |
| 未选中 | 任意气泡 | 选中该气泡并高亮 |
| 已选中 | 同一气泡 | 取消选中 |
| 已选中 | 同列其他气泡 | 选中切换到新气泡 |
| 已选中 | 另一列气泡 | 生成一条连线并清空选中 |
| 已选中 | 另一列已连过的同一对气泡 | 不重复添加，清空选中 |

曲线绘制思路：

- 连线列表 `links` 保存两端端点 `{ source, code }`；
- 通过 `data-pill-key="source::code"` 定位两端气泡 DOM；
- 根据数据源列顺序确定左右端点：左列气泡取右边缘中点，右列气泡取左边缘中点；
- 使用三次贝塞尔曲线，控制点采用水平切线：
  - `dx = max(60, |x2 - x1| * 0.42)`
  - 路径：`M x1 y1 C (x1+dx) y1, (x2-dx) y2, x2 y2`
  - 形成平滑的 S 形曲线，而不是生硬直线；
- 连线颜色使用两端数据源强调色的线性渐变（`linearGradient`）；
- SVG 层设置 `pointer-events: none`，不阻挡气泡点击与拖动；
- 列滚动、窗口缩放、气泡拖动排序后通过 `layoutTick` 触发 `useLayoutEffect` 重新测量坐标；
- 当端点气泡滚出所在列可视区域时暂时不绘制该线，避免线穿过列头。

### 4.6 线段悬停与双击删除

- 每条曲线渲染两条 `<path>`：
  - 可见曲线 `.concept-link__line`：`stroke-width: 1.8`，`pointer-events: none`；
  - 命中路径 `.concept-link__hit`：透明描边、`stroke-width: 20`、`pointer-events: stroke`，解决细线难以悬停和双击的问题；
- 维护 `hoveredLinkId` 状态：命中路径 `onMouseEnter` 记录悬停连线，`onMouseLeave` 清除；
- 悬停时曲线加粗，并在曲线中点显示圆形 `×` 标记：
  - 三次贝塞尔曲线 `t=0.5` 中点：`midX = (x1 + 3*c1x + 3*c2x + x2) / 8`，`midY = (y1 + y2) / 2`；
  - `×` 标记设置 `pointer-events: none`，避免鼠标移到标记上触发 `mouseleave` 导致闪烁；
- 命中路径 `onDoubleClick` 调用 `handleDeleteLink`，从 `links` 中过滤掉对应连线并清理悬停状态；
- 未给 `×` 标记绑定单击删除，保持“悬停提示 + 双击线段删除”的交互。

### 4.7 取舍与已知限制

- 气泡拖动顺序与手动连线目前仅保存在页面内存状态中，刷新页面后恢复默认顺序并清空连线；后续可增加持久化存储。
- 未实现跨列拖动气泡。
- 未实现自动概念匹配与数字位计算，当前数字统一为 `1`。
- 未引入图形库或额外依赖，保持前端依赖精简。

## 5. 涉及文件

| 文件 | 职责 |
| --- | --- |
| `backend/app/schemas/concept.py` | 概念列表响应模型 |
| `backend/app/services/concept_service.py` | 按固定顺序读取三源筛选后概念 |
| `backend/app/api/v1/routes/concepts.py` | `GET /api/v1/concepts/sources` 路由 |
| `backend/app/api/v1/router.py` | 挂载 `/concepts` 路由 |
| `frontend/src/types/concept.ts` | 概念、数据源分组、端点、连线类型 |
| `frontend/src/api/concepts.ts` | 概念接口请求函数 |
| `frontend/src/hooks/useConceptSources.ts` | 概念数据加载与 loading / error 状态 |
| `frontend/src/components/ConceptPill.tsx` | 扁平气泡组件（数字位、选中、拖动、点击、拖放事件） |
| `frontend/src/components/ConceptColumn.tsx` | 单列面板（列头、滚动列表、列内拖动排序） |
| `frontend/src/pages/ConceptBoard.tsx` | 页面组合、选中状态机、SVG 连线与删除逻辑 |
| `frontend/src/styles/concept-board.css` | 页面布局、气泡、连线、悬停标记与选中样式 |
| `frontend/src/App.tsx` | 渲染 `ConceptBoard` 页面 |
| `frontend/index.html` | 页面标题 |

## 6. 使用方式

1. 启动后端（默认 8000 端口）：

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

2. 启动前端：

```powershell
cd frontend
npm install
npm run dev
```

3. 打开 `http://localhost:5173/`：
   - 拖动气泡：按住气泡上下拖动，目标位置显示细线提示；
   - 连线：点击一个气泡，再点击另一列的气泡；
   - 删除连线：鼠标移到线段上，出现 `×` 标记后双击线段。

> 开发时如本机 8000 端口被其他项目占用，可临时改用其他端口启动后端，并通过 Vite 代理配置或临时配置指向该端口；项目默认代理仍为 `http://localhost:8000`。

## 7. 验证记录

- `npm run build`（`tsc -b && vite build`）通过；
- 浏览器验证三列数量分别为 348 / 265 / 685，合计 1298；
- 浏览器验证拖动排序：将同花顺第 1 个气泡拖到第 3 个之后，顺序立即改变，页面无箭头按钮；
- 浏览器验证连线：点击同花顺“阿尔茨海默概念”再点击通达信“海峡西岸”生成 1 条含 `C` 命令的曲线；再选“AI PC”点击开盘啦“芯片”生成第 2 条曲线；
- 浏览器验证拖动与连线共存：拖动后两条曲线仍存在且坐标自动更新；
- 真实鼠标验证线段交互：`document.elementFromPoint` 命中 `.concept-link__hit`，悬停出现 `.concept-link__badge`，双击后连线数量归零；控制台无 error/warning。

## 8. 后续建议

- 将用户调整后的气泡顺序与连线持久化（例如后端存储或浏览器本地存储）；
- 接入概念匹配算法，替换前导数字占位值，并自动生成建议连线；
- 增加连线的批量删除、撤销或颜色/样式区分等能力。
