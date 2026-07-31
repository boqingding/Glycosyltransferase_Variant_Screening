# 结构引导的糖基转移酶变体筛选 Pipeline

[English](README.md)

> **当前状态：** 项目骨架与代码接口阶段。仓库仅包含人工构造的 demo fixture；不包含 RHT 结构、序列、docking pose、候选库、实验数据或第三方可执行程序。

## 项目简介

本项目将真实糖基转移酶变体计算筛选工作中可泛化的部分工程化为一个可追溯的 computational prioritization pipeline。

```text
Mutation candidates
        ↓
Protein structure preparation
        ↓
Rigid / flexible receptor preparation
        ↓
Molecular docking
        ↓
Vina score extraction
        ↓
Catalytic geometry proxy analysis
        ↓
Candidate prioritization
```

输出是供后续人工审阅、实验或更高精度计算使用的**计算优先级列表**，不是 AI 自动设计酶、实验验证成功、催化活性预测或完整 MD 验证闭环。

## 科学边界

- Vina score 是经验性 docking score，只作为候选优先级信号；不等同于真实 binding free energy 或催化活性。
- geometry filtering 是 case-specific catalytic geometry proxy；不等同于 transition-state 建模或动力学预测。
- AlphaFold 等预测结构可作为计算输入，但其置信度不证明真实功能。
- 所有计算候选仍需要实验验证。

## 我的贡献

- workflow engineering 与阶段间 manifest 设计；
- structure preparation automation 的外部工具 wrapper；
- batch docking execution 接口与 Vina result parsing；
- 可配置的 geometry analysis 与 candidate ranking；
- 数据处理、错误追踪、人工 demo 和测试框架。

## 第三方工具

项目只提供 workflow orchestration 与 analysis logic，不包含、不复制也不重新分发第三方软件：AutoDock Vina、AutoDockTools/MGLTools、PyMOL、MDAnalysis。

用户应自行安装工具，并在 CLI 或后续 config 中指定其路径。

## Candidate prioritization

`src/ranking/` 按 `candidate_id` 合并 docking 与 geometry 结果，保留失败记录，并生成 `normalized_affinity`、`normalized_geometry`、`combined_score`、`rank` 与 `selection_status`。Vina-style affinity 明确采用 lower is better；geometry 可使用 target window、显式 threshold operator 或已有 geometry score，不假设距离越小越好。

`config.yaml` 控制权重和策略。权重只是透明的计算优先级设置，不代表经过实验验证的最优参数。最终 ranking 仅用于 candidate prioritization，不等同于催化活性、binding free energy 或实验结果。

## RHT case 的公开策略

本项目源自真实 RHT glycosyltransferase screening workflow，但公开版默认不包含真实 RHT 序列、结构、突变标签、候选 ID、docking 输出或实验结果。只有在数据所有权和再分发许可逐项确认后，才可能加入最小化、脱敏的案例汇总。详见 [data/RHT/README.md](data/RHT/README.md)。

## 快速开始

```bash
conda env create -f environment.yml
conda activate glycosyltransferase-screening
python scripts/01_generate_variants.py --help
python scripts/04_rank_candidates.py --help
pytest -q
```

当前 `scripts/run_demo.sh` 只验证项目布局并说明未来 demo 路径；不会调用 Vina、AlphaFold、MGLTools、PyMOL 或真实 RHT 数据。
