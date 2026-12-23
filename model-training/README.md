# Satya 裁决模型首轮训练

首轮训练复核法律文本中的缺陷报告。输入是 Lexifina 记录的初判理由和引用片段，输出是预测复核会确认还是驳回该报告。原文片段有时不包含引用目标、其他条款或必要事实。这个任务的标签是项目的复核结论，适合测量复核结果预测，不能用来证明模型独立核实了法条或能裁决真实争议。

数据固定在 [Lexifina 的公开提交](https://github.com/lexifina/lean-us-law/tree/07d1dc154aefdea4e156a0fdb794ed8ac71d43cc)，仓库声明 CC0。数据处理排除后续撤回和改类的可关联记录，移除重复的原文与初判组合，按条款 ID 分割，再在每个集合内平衡标签。来源清单保留上游 ID 和复核理由，其中复核理由不进入训练输入。最终测试含 200 条，测试结果代表这个人为平衡的样本。

基础模型是 [Qwen2.5-0.5B-Instruct 的 MLX 4-bit 版本](https://huggingface.co/mlx-community/Qwen2.5-0.5B-Instruct-4bit/tree/a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3)。本地训练使用 MLX-LM 的 QLoRA。测试在同一套问题上比较基础模型、训练后模型和按问题类型猜测的基线。微调模型也做一组移除引文的测试。模型分数由两个候选答案的 token 概率计算。

```bash
python3 -m venv .venv
.venv/bin/pip install mlx-lm==0.32.2 mlx==0.32.5 transformers==5.24.1 zstandard==0.26.0
SATYA_PYTHON=.venv/bin/python bash run.sh /path/to/lean-us-law /path/to/base-model runs/review-v1
```

每次训练用新目录。数据分割与版本写入 `data/manifest.json`，权重写入 `adapter/`，逐题预测与指标写入 `eval/`。网站演示的版本化修订、引用检查和实际争议裁决是独立的验收范围。

## 首次实跑

本地 Apple GPU 跑完 384 步，训练 8 层的 LoRA，约 146.6 万可训练参数。使用 1,536 条训练、128 条验证、200 条测试记录。基础权重和本次训练产出均存于本地 `runs/`。

| 200 条留出样本 | 正确数 | 准确率 |
|---|---:|---:|
| Qwen 基础模型 | 100 | 50.0% |
| 按缺陷类型猜测 | 125 | 62.5% |
| 微调模型，保留引文 | 127 | 63.5% |
| 微调模型，移除引文 | 123 | 61.5% |

微调后仍将 100 条实际被驳回的报告中的 57 条判为成立。加入引文只带来 4 题的净差，微调模型也只超过缺陷类型基线 2 题。当前评测不足以证明模型能用原文核实法律缺陷。下一轮需要用同一条指控配两组能改变结论的证据，补齐相关条文和引用目标，再用独立验证器检查缺陷和修订结果。

本次基础权重 SHA-256 为 `ddffab9cbc7bf6dde941c6724841eeca8981fcfa81ca20ff8efff1396326d153`。最终适配器 SHA-256 为 `0ab6d31c243b3b3713a386a038da183552f26aff5ff3d49c821c3ab819cf2f02`。
