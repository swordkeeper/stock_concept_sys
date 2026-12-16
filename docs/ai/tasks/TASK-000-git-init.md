# TASK-000：初始化 Git 仓库并绑定远程

## 基本信息

| 字段 | 内容 |
| --- | --- |
| 编号 | TASK-000 |
| 日期 | 2026-12-16 |
| 发起人 | 用户 |
| 状态 | 已完成 |
| 关联提交 | 无（此时仓库尚无提交） |

## 需求描述

> git init
> git remote add origin https://github.com/swordkeeper/stock_concept_sys.git
> git branch -M main

## 背景与约束

- 背景：空目录 `c:\projects\stock_concept_sys` 需要关联到 GitHub 远程仓库。
- 约束：不修改远程已有内容；先检查状态再执行。

## 解决方案

- 先运行 `git status` 与 `git remote -v` 检查现有状态，发现仓库已初始化、当前分支为 `main`、但尚无 remote。
- 因此跳过 `git init`，执行 `git remote add origin` 与 `git branch -M main`。

## 详细步骤

1. 探索：`git status --short --branch` 返回 `## No commits yet on main`，`git remote -v` 无输出。
2. 添加远程：`git remote add origin https://github.com/swordkeeper/stock_concept_sys.git`。
3. 确认分支：`git branch -M main`，`git branch --show-current` 返回 `main`。
4. 验证：`git remote -v` 显示 origin 的 fetch/push 地址正确。

## 结果描述

- 仓库已初始化在 `main` 分支，无提交，origin 指向 `https://github.com/swordkeeper/stock_concept_sys.git`。

## 遗留问题 / 后续建议

- 尚未提交和推送，需在 TASK-001 完成后统一提交。
