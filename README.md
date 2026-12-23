# Satya ｜ 面向 AI Native 的立法与裁决协议

Satya 是面向 AI 主体（AI Entities）的法律协议与裁决产品：由同一个裁决模型贯穿**规则形成（Rulemaking）**、**争议裁决（Adjudication）**与**规则修订（Rule Revision）**，让 AI 主体在明确的制度授权范围内清楚规则是什么、判断依据来自哪条原文与哪些事实，以及错误如何被复核与纠正。

## 公开入口（GitHub Pages）

- [产品演练首页](https://satya-labs-hash.github.io/satya/)
- [规则与争议工作台](https://satya-labs-hash.github.io/satya/workbench.html)
- [法条修订回放与引用检查](https://satya-labs-hash.github.io/satya/amendment-review.html)
- [产品说明](https://satya-labs-hash.github.io/satya/product-requirements.html)
- [AI Native 法律研究](https://satya-labs-hash.github.io/satya/research.html)（含 [前沿立法研究](https://satya-labs-hash.github.io/satya/research.html#topic-3)）

## 仓库结构

### 1. 协议交互演示与静态站点
- [`index.html`](index.html)：协议首页与核心机制演示
- [`workbench.html`](workbench.html)：规则库、争议档案、裁决与复核工作台
- [`amendment-review.html`](amendment-review.html)：法条修订回放与确定性引用检查演示
- [`research.html`](research.html)：AI Native 法律研究（按法律边界、前沿立法、争议裁决与原始材料整理）
- [`product-requirements.html`](product-requirements.html)：产品说明与能力边界
- [`build.py`](build.py) / [`dist/`](dist/)：公开演示构建脚本与静态产物（运行 `python3 build.py` 重新生成）

### 2. 协议设计与研究文档
- [`立法模型复用方案.md`](立法模型复用方案.md)：Satya 立法模型与 Lexifina（`lean-us-law`）复用及验证方案

### 3. Satya-0 自主裁决模型研发记录（`model-training/`）
从随机参数与自建分词器出发，在 Apple MLX 上逐轮训练并封存盲测的英文法条阅读与主体/资格判断实验：

| 版本 | 研发重点 | 关键进展 | 详细报告 |
|---|---|---|---|
| **Satya-0 / 0.1** | 33M 参数自研语言模型 + 权利主体响应 | 预训练困惑度 42.82，启动主体与许可方向对照测试 | [README](model-training/satya0/README.md) · [Satya-0.1](model-training/satya0/Satya-0.1.md) |
| **Satya-0.2 / 0.3c** | 更名泛化、适用范围与依据溯源 | 建立 4,872 题历史回归题库（0.3c：4,221/4,872） | [Satya-0.2](model-training/satya0/Satya-0.2.md) · [Satya-0.3](model-training/satya0/Satya-0.3.md) |
| **Satya-0.4** | 多条规定并行阅读与旧能力保留 | 历史题库升至 4,495/4,872 | [Satya-0.4](model-training/satya0/Satya-0.4.md) |
| **Satya-0.5 / 0.5b** | 授权/禁止/义务/例外与补充事实 | 真实法条 92/126、精准引文 33/64、模拟题 50/80、历史题库 4,537/4,872（首次通过历史零退步） | [Satya-0.5](model-training/satya0/Satya-0.5.md) · [复现-0.5](model-training/satya0/复现-0.5.md) |
| **Satya-0.6c** | 权利与义务归属、主体片段抽取 | 11 道上轮退步题全修（11/11）、只换主体对照 10/10 组、历史题库 4,538/4,872 | [Satya-0.6](model-training/satya0/Satya-0.6.md) · [退步题复盘](model-training/satya0/退步题复盘-0.6.md) |
| **Satya-0.7 / 0.7b** | 主体身份实质判断、资格核对、单题/批量零差异 | 0.6c 遗留 12 题与 21 组长法条全过（42/42）；964 问 / 4,832 次不同批宽调用 0 差异；4,872 历史题 0 退步；全新 118 问盲测（法条 35/54、事实 50/64）保留本地实验版 | [Satya-0.7](model-training/satya0/Satya-0.7.md) · [复现-0.7](model-training/satya0/复现-0.7.md) |

> 注：因 GitHub 单文件 100 MB 限制，仓库保留全部训练/评测代码、研发报告、锁文件（`locked.json`）、门控记录（`gate.json`）、逐题对照表（`.tsv`）及轻量级头网络参数（`.npz`），不包含大型底层模型权重（`*.safetensors`）与本地虚拟环境（`.venv/`）。本地完整复现步骤见 [`model-training/satya0/复现-0.7.md`](model-training/satya0/复现-0.7.md)。

## 适用范围声明

当前 Satya 演示与 Satya-0 系列实验模型均为研发原型，测试限于给定英文短段落与演示数据，未经独立法律专家复核，不构成真实法律意见，也不用于真实司法或商业争议裁决。
