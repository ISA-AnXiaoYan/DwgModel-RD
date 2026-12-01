# GitHub 研发管理索引

[私有仓库](https://github.com/ISA-AnXiaoYan/DwgModel-RD) · [私有看板](https://github.com/users/ISA-AnXiaoYan/projects/3) · [里程碑](https://github.com/ISA-AnXiaoYan/DwgModel-RD/milestones)

## 当前执行范围

整栋实验由 [#19](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/19) 统筹。五层任务保留原阶段版次与状态，冻结规则、八个单元和七线交接以[整栋执行决定](WHOLE-BUILDING-EXPERIMENT.md)为准。

本次正式选版、分专业覆盖、独立复核指标与下一轮修复顺序见[整栋复盘](WHOLE-BUILDING-REVIEW.md)。[修复顺序审批 #22](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/22) 单列待办。审核该建议前，五层冻结规则保持本次实验的基准。

五层首版与修订的读回、字段核查结果和待核事项已形成分专业报告。结构 F0 和建筑 A1 是首个有实物可重开的版本，后续修订保留各自指纹。[本轮独立读回汇总](L05-INDEPENDENT-REVIEW.md) · [五层网页入口](../prototypes/web-showcase/l05/index.html)

2026 年 12 月 2 日项目负责人已批准一层回归和 1# 楼五层整层验证，七条专业对话已接到各自的执行任务。生成、独立核对和网页展示各自按版本交接。批准口径、职责和验收见[五层整层执行决定](DECISION-2026-12-02-L05.md)。

| 工作线 | 看板条目 |
| --- | --- |
| 图纸、通用配置、字段及参照规则 | [#3](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/3)、[#4](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/4)、[#6](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/6) |
| 一层回归、五层结构与建筑生成 | [#10](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/10)、[#7](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/7)、[#15](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/15) |
| 独立复核、网页图模与字段核对 | [#9](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/9)、[#8](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/8) |

## 立项时的记录

2026-12-01 建立 4 个里程碑、13 项 Issue。当日建档时看板为 Done 1 项、Todo 12 项。下表保留创建时的任务范围和初始状态。

| Issue | 内容 | 里程碑 | 初始状态 |
| --- | --- | --- | --- |
| [#1](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/1) | 选择阶段范围与投入 | M0 | 待决策 |
| [#2](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/2) | 代码、证据、哈希与离线基线校验 | M0 | 完成 |
| [#3](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/3) | 统一证据、候选、建形与审查契约 | M1 | 待排期 |
| [#4](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/4) | 项目配置与算法分离 | M1 | 待排期 |
| [#5](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/5) | CAD 隔离与实际版本兼容 | M1 | 风险待排期 |
| [#6](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/6) | 跨图楼层、轴网与标高规则 | M1 | 待排期 |
| [#7](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/7) | 结构候选、洞口宿主、Rhino 后端 | M1 | 待排期 |
| [#8](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/8) | 原图对照与人工反馈闭环 | M2 | 待排期 |
| [#9](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/9) | 留出样本、独立指标与人工计时 | M2 | 待排期 |
| [#10](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/10) | 一层待核项、问题与交叠分类 | M2 | 风险待排期 |
| [#11](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/11) | 静默丢失与读取异常 | M1 | 风险待排期 |
| [#12](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/12) | 建筑表格、去重与结构关联扩展 | M3 | 后备 |
| [#13](https://github.com/ISA-AnXiaoYan/DwgModel-RD/issues/13) | 二维恢复、ODA、AI 分别评估 | M3 | 后备 |

## 相关成果

Refs #8、#10。已选的[深色模型台](../prototypes/web-showcase/index.html)提供本地模型浏览、源图对照、事项分类和构件反查。#8 可参考图模联动、核定单裁片与建筑二维证据的呈现方式。#10 可参考 170 条结构事项如何把核定单、实体、仅定位候选及几何检查分别对账。另有 8 条建筑代表区记录。[样本范围与追查示例](../prototypes/web-showcase/README.md)。

一层已完成过试点答复、修订与独立复核。五层的模型首跑、复核和工程师签认分别登记。Issue 的实时状态由 GitHub 记录。

运行记录：[首次离线 CI](https://github.com/ISA-AnXiaoYan/DwgModel-RD/actions/runs/46665516598)。它证明仓库快照和记录对账通过，不代表重新执行 CAD / Rhino 或完成图纸语义验收。

管理对象的编号和初始状态保存在 [github-management.json](github-management.json)。本文件是创建时索引；后续实时状态以 GitHub 为准。
