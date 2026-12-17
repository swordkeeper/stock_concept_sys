# TASK-023：线段悬停显示标记并双击删除

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-023 |
| 日期 | 2026-12-17 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（未提交） |

## 需求描述

> 用户原文：“好啦，再写一个小功能：我添加的这个线段，我可以删掉。也就是鼠标点到这个线段上时，它就会出来一个。然后我在这个线段上双击一下，它就会给我删掉。”

需求要点：

1. 鼠标移动到已添加的连线上时，线段上出现一个可删除的视觉标记。
2. 在线段上双击，即可删除该线段。

## 背景与约束

- 页面为 TASK-020 ~ TASK-022 实现的三列概念板，支持气泡拖动排序与手动点击跨列曲线连线。
- 不引入额外依赖，沿用 SVG 连线层实现。
- 按 `AGENTS.md` 留存任务记录与命令台账，不提交 Git。

## 解决方案

- 选型：在每条 SVG 曲线上叠加一条透明宽描边的“命中路径”用于接收鼠标事件，悬停时在曲线中点渲染圆形 `×` 标记，双击命中路径删除对应连线。
- 思路：
  - 为每条曲线渲染两个 `<path>`：可见曲线 `.concept-link__line`（`pointer-events: none`）与命中路径 `.concept-link__hit`（透明、`stroke-width: 20`、`pointer-events: stroke`、`cursor: pointer`），解决 1.8px 细线难以悬停/双击的问题。
  - 维护 `hoveredLinkId` 状态；命中路径 `onMouseEnter` 时记录悬停连线，`onMouseLeave` 时清除，悬停曲线加粗并显示 `.concept-link__badge`。
  - 在曲线几何中计算三次贝塞尔曲线 `t=0.5` 处的中点坐标，用于放置 `×` 标记；标记设置 `pointer-events: none`，避免鼠标移到标记上时触发 `mouseleave` 导致闪烁。
  - 命中路径 `onDoubleClick` 调用 `handleDeleteLink`，从 `links` 中过滤掉该连线并清理悬停状态。
  - 底部提示补充“悬停线段后双击可删除”。
- 取舍与备选方案：
  - 未给 `×` 标记绑定单击删除，保持用户要求的“双击线段删除”交互；标记仅作可删除提示。
  - 未增加右键菜单或确认弹窗，删除即时生效。

## 详细步骤

1. 探索过程：
   - 查看 `ConceptBoard.tsx` 中连线 SVG 渲染结构与 `concept-board.css` 中 `.concept-links` 样式，确认当前 SVG 层为 `pointer-events: none`。
2. 试错与修正：
   - 为保证命中区域足够大，增加透明宽描边命中路径，并验证其 `pointer-events: stroke` 在父级 `pointer-events: none` 下仍可被真实鼠标命中。
   - 首次自动化验证使用触发事件确认了徽章与删除逻辑；随后使用真实鼠标移动与双击复验，`document.elementFromPoint` 返回 `.concept-link__hit`，确认实际交互可用。
3. 生成/修改的文件：
   - 修改 `frontend/src/pages/ConceptBoard.tsx`：新增 `hoveredLinkId` 状态、曲线中点坐标 `midX/midY`、命中路径事件处理、`×` 标记渲染与 `handleDeleteLink`。
   - 修改 `frontend/src/styles/concept-board.css`：新增曲线悬停加粗、命中路径、圆形 `×` 标记样式，并调整曲线阴影作用范围。
4. 关键实现说明：
   - 曲线中点：`midX = (x1 + 3*c1x + 3*c2x + x2) / 8`，`midY = (y1 + y2) / 2`。
   - 命中路径：`stroke: transparent; stroke-width: 20; pointer-events: stroke; cursor: pointer;`。
   - 删除后 `useLayoutEffect` 依据新的 `links` 重新计算几何，SVG 中对应路径与标记全部移除。

## 结果描述

- 实际产出：
  - 鼠标悬停线段时曲线加粗并在中点显示圆形 `×` 标记。
  - 双击线段后该连线被删除；`npm run build` 通过。
- 验证方式与结论：
  - 浏览器自动化真实鼠标验证：创建 1 条连线后，计算 `.concept-link__hit` 中点屏幕坐标，`document.elementFromPoint` 返回 `<path class="concept-link__hit">`；真实鼠标悬停后出现 `.concept-link__badge` 且 `.concept-link--hovered` 生效；真实鼠标双击后 `linkCount=0`，路径与标记全部移除，控制台无 error/warning。
  - 本次改动未提交 Git。

## 遗留问题 / 后续建议

- 连线仍为页面内存状态，刷新后清空。
- 如后续需要批量删除或撤销，可再扩展操作方式。
