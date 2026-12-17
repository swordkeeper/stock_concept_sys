# TASK-020：三列概念对照页面（同花顺 / 通达信 / 开盘啦筛选后概念）

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-020 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（未提交） |

## 需求描述

> 用户原文（整理）：“你现在是正式的写任务啊。写任务就是跟写这个项目。一切都恢复。……刚才不是测试了一下这种三节点排列吗？你现在给我设计一个好看的页面。最左侧一列就是所有的同花顺的概念，中间一列是所有的通达信的概念，右边是开盘啦的概念。当然了，这些所有的概念都是经过 filter 之后的，可不是经过 filter 之前的。然后每一个圈里边写上提取到的概念名字。你这个气泡不要用圆的，最好用扁平扁平的。然后在这个扁平气泡的最前端写一个数字，这个数字可能是个三位数，你保留好空间，目前全给我写成一，这三列全是这样。至于连线，你先不要做。你先做一个页面，完整的页面，浏览器的页面，展现给我，连线什么的都不要。”

需求要点：

1. 在项目正式前端中实现完整浏览器页面，展示三列筛选后概念：
   - 左列：同花顺（348 个）
   - 中列：通达信（265 个）
   - 右列：开盘啦（685 个）
2. 每个概念使用扁平气泡（非圆形），气泡内展示概念名称。
3. 气泡最前端展示数字，预留三位数空间，目前统一为 `1`。
4. 本阶段不做任何连线。
5. 按 `AGENTS.md` 完成正式任务记录、索引与命令台账。

## 背景与约束

- 此前 G6 三列测试仅为临时实验，位于系统临时目录，不属于项目；本次恢复为项目正式开发，不使用 G6 测试页面。
- 三数据源概念文件均已执行筛选规则：
  - `backend/data/ths/ths_sectors.csv`：348 个概念
  - `backend/data/tdx/tdx_sectors.csv`：265 个概念
  - `backend/data/kaipanla/kaipanla_sectors.csv`：685 个概念
- 项目约定：后端分层为 `api -> services`，请求/响应模型放在 `schemas/`；前端网络请求走 `src/api/`，状态逻辑走 `src/hooks/`，通用 UI 在 `src/components/`，页面在 `src/pages/`。
- 视觉偏好：低亮度、不刺眼的深蓝配色；仅研究参考，不构成投资建议。
- 系统 `PATH` 中无 `node`/`npm`，但本机存在便携版 Node（`C:\Users\Administrator\node-portable\node-v20.18.1-win-x64`）；`frontend/node_modules` 初始不存在，需要安装依赖后构建验证。
- 本机 8000 端口已被其他项目 `tesla_sys` 的 uvicorn 占用，未终止该进程；本次预览后端临时使用 8010 端口，项目 `frontend/vite.config.ts` 未修改（仍指向 8000）。

## 解决方案

- 选型：
  - 后端新增只读接口 `GET /api/v1/concepts/sources`，直接读取 `FileStore.load_sectors(source_id)` 的筛选后 CSV，按固定顺序返回三组概念（code + name + count）。
  - 前端新增 `ConceptBoard` 页面、`ConceptColumn`、`ConceptPill` 组件及对应类型、API、Hook、样式；`App.tsx` 改为渲染 `ConceptBoard`。
  - 三列使用固定视口高度，每列内部独立纵向滚动，列头固定；气泡采用 `border-radius: 999px` 的扁平胶囊形，数字位固定宽度以容纳三位数。
- 思路：
  - 后端只暴露筛选后结果文件，天然保证页面不包含已过滤概念。
  - 页面采用深蓝低亮度背景与三源各自柔和强调色（同花顺蓝、通达信绿、开盘啦琥珀色），头部展示总数，列头展示各源筛选后数量。
  - 气泡宽度使用 `fit-content` + 最小宽度 142px，保持扁平气泡观感，超长名称省略。
- 取舍与备选方案：
  - 不采用在前端硬编码数据的方式，保持与 `/api/v1` 架构一致。
  - 不引入 G6 或任何图库，当前阶段无连线需求。
  - 不修改项目 Vite 代理配置；预览时在系统临时目录生成临时配置将代理指向 8010，避免影响项目配置。

## 详细步骤

1. 探索过程：
   - 确认项目现有前后端结构：`backend/app/api/v1/router.py` 仅挂载 `stocks` 路由；`FileStore` 已支持按数据源读取 `data/{source_id}/{source_id}_sectors.csv`；前端现有 `Dashboard` 页面、`useQuotes`、浅色样式。
   - 使用 Python 读取 `FileStore.load_sectors()` 确认三源筛选后数量：`ths 348`、`tdx 265`、`kaipanla 685`，合计 1298；确认字段包含 `source_name`、`code`、`name`。
   - 查找可用 Node：系统 `PATH` 中无 `node`/`npm`，通过 PowerShell 递归搜索找到便携版 Node，选用 `node-v20.18.1-win-x64`（自带 npm 10.8.2）。
2. 试错与修正：
   - 首次尝试用 `fastapi.testclient.TestClient` 校验接口，因虚拟环境缺少 `httpx2` 报错；改用直接调用 `get_concept_service().list_sources()` 校验通过。
   - 接口最初返回 CSV 中的 `source_name`（开盘啦为“开盘啦/开盘红”），为符合页面展示需求，改为固定显示名“同花顺 / 通达信 / 开盘啦”。
   - 启动 8000 端口后端失败（`WinError 10048`），排查发现被 `tesla_sys` 项目占用，改为 8010 端口并用临时 Vite 配置代理验证。
   - 首版气泡为整列等宽，复查后调整为 `fit-content` 扁平气泡（最小宽度 142px），更贴近需求。
3. 生成/修改的文件：
   - 新增 `backend/app/schemas/concept.py`：`ConceptItem`、`ConceptSourceGroup`、`ConceptSourcesResponse`。
   - 新增 `backend/app/services/concept_service.py`：按固定顺序读取三源筛选后概念。
   - 新增 `backend/app/api/v1/routes/concepts.py`：`GET /sources`。
   - 修改 `backend/app/api/v1/router.py`：挂载 `/concepts` 路由。
   - 新增 `frontend/src/types/concept.ts`、`frontend/src/api/concepts.ts`、`frontend/src/hooks/useConceptSources.ts`。
   - 新增 `frontend/src/components/ConceptPill.tsx`、`frontend/src/components/ConceptColumn.tsx`。
   - 新增 `frontend/src/pages/ConceptBoard.tsx`、`frontend/src/styles/concept-board.css`。
   - 修改 `frontend/src/App.tsx`：渲染 `ConceptBoard`。
   - 修改 `frontend/index.html`：页面标题改为“概念板块对照视图 · 股票概念辅助系统”。
4. 关键实现说明：
   - `ConceptService.list_sources()` 读取 `ths`、`tdx`、`kaipanla` 三个数据源的 `{source}_sectors.csv`，返回 `source`、`source_name`、`count`、`concepts`。
   - `ConceptBoard` 中 `PLACEHOLDER_VALUE = 1`，统一传入每一列气泡；数字位 `.concept-pill__value` 固定 `width: 38px`，可容纳三位数字。
   - 列布局使用 `grid-template-columns: repeat(3, minmax(0, 1fr))`，列内列表 `overflow-y: auto` 独立滚动。
   - 预览辅助文件位于系统临时目录 `C:/Users/Administrator/AppData/Local/Temp/scs-preview/vite.config.mjs`，不属于项目。

## 结果描述

- 实际产出：
  - 后端接口 `GET /api/v1/concepts/sources` 返回三组筛选后概念：同花顺 348、通达信 265、开盘啦 685。
  - 前端页面“概念板块对照视图”完整展示三列扁平气泡，每个气泡前导数字均为 `1`，无连线。
  - `npm run build` 通过（TypeScript 检查 + Vite 构建成功）。
- 验证方式与结论：
  - Python 直接调用 `ConceptService` 校验三组数量与首尾记录正确。
  - `curl` 验证 8010 接口与 5173 页面/代理均返回 200。
  - 使用浏览器自动化打开 `http://127.0.0.1:5173/` 并截图验证：三列分别显示 348 / 265 / 685，气泡为扁平胶囊形且前导数字为 1，控制台无错误；调整气泡宽度后再次复验通过。
  - 本次改动未提交 Git。

## 遗留问题 / 后续建议

- 后续如需连线，可在此页面基础上增加概念匹配关系层与连线渲染。
- 气泡前导数字目前固定占位 `1`，后续接入匹配/统计结果后替换。
- 8000 端口当前被 `tesla_sys` 占用，开发时需注意端口冲突，或按需调整本地启动端口。
