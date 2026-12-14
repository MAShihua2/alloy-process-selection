# 只有两次追加试验，如何选择合金工艺？

[English](README.md) · [运行 Ti–6Al–4V 案例](#ti64-example) · [复现论文](#如何复核) · [数据字典](DATA_DICTIONARY.md) · [图表索引](display_index.csv)

同一种合金采用不同的热处理或变形工艺，强度和延性可能相差很大。逐一试验所有候选工艺成本高，而历史数据只覆盖了部分工艺组合。如果已知一条工艺的实测性能，怎样利用接下来的两次试验，找到候选中性能最好的工艺？

我们利用已发表的实验记录，模拟逐次获得实测结果的过程。在起点和首次追加试验相同的条件下，按初始预测排序选样，在 43 个系列中有 **28 个**找到了最优工艺。利用实测反馈校正预测，再加入可比文献提供的工艺对照，命中数增至 **34 个**。

## 如何选择下一条工艺

![图 1。从已知工艺 S 出发，先测试 B，用两次已知测量的预测误差和可比文献更新其余候选，再测试 D，最终保留实测得分最高的工艺。](docs/figures/fig1_ZH.png)

1. **选择首测工艺。** 用[历史数据训练的模型](code/training/README.md)预测各候选工艺的性能，将预测综合分最高的未测工艺用于第一次追加试验，简称首测。
2. **更新其余候选的预测。** 比较起点和首测的预测值与实测值，根据工艺相似性[校正其余候选的预测](code/feedback_fit/README.md)。如果[可比文献](code/matching/README.md)对照了已测工艺与某条候选工艺，再利用文献报告的性能变化方向或幅度更新该候选。
3. **选择二测工艺并确定最终方案。** 将期望综合分最高的候选工艺用于第二次追加试验，简称二测。最后在起点、首测和二测三条工艺中，保留**实测综合分最高**的一条。

图 1 用五条工艺说明方法。[二测选择代码](code/model/replay_main.py)只能使用起点和首测的实测值。下方的 [Ti–6Al–4V 案例](#ti64-example)展示了一个含六条工艺的真实系列。

## 主要发现

主评估先用完整实验记录确定每个系列中实测综合分最低的工艺，将其设为共同起点。此后只在选定一条工艺后，才向模型提供该工艺的实测值。最终保留的工艺达到该系列最高实测综合分，即为命中。平均增益指最终保留工艺相对起点的分数增量，各系列权重相同。

| 二测选样依据 | 命中数 | 命中率 | 平均增益（分） |
| --- | ---: | ---: | ---: |
| 初始预测排序（R0） | 28/43 | 65.12% | 42.00 |
| 实测反馈（R5） | 31/43 | 72.09% | 45.96 |
| 实测反馈与可比文献（R11） | **34/43** | **79.07%** | **46.34** |

**预测更准，二测就会改选吗？** 首测后，32 个系列仍有至少两条候选工艺。引入实测反馈后，其中 20 个系列的各项性能预测误差（平均绝对误差）均有下降。这 20 个系列中，有 13 个系列的[二测选择保持不变](data/Fig3_choices.csv)。

**文献证据在何时有用？** 43 个系列中只有 5 个找到了可比的文献对照。加入这些证据后，4 个系列改变了二测选择，3 个系列最终保留的工艺得分提高。按全部 43 个系列平均，实测反馈带来 3.96 分的提升，文献证据进一步增加 0.38 分，合计提高 **4.34 分**。由于匹配到文献的系列较少，仍需在更多系列中验证这一增益。

[方法汇总](data/selection_summary.csv) · [逐系列比较](data/main_comparison.csv) · [配对区间](data/Fig2_intervals.csv) · [稳健性核查](#数据与结果核查)

## 数据集

每个系列包含同一合金在可比测试条件下的多条工艺。对于同时考察屈服强度和断裂延伸率的系列，先将两项性能分别除以各自的参照值，再取较小的比值乘以 100 作为综合分。Wang 系列只考察屈服强度。[数据字典](DATA_DICTIONARY.md#scores-and-ranking)列出了各数据集的参照值。

| 评估范围 | 系列数 | 工艺记录数 | 起点 |
| --- | ---: | ---: | --- |
| 主评估 | 43 | 254 | 各系列实测综合分最低的工艺 |
| 补充评估 | 6 | 41 | 本研究从各篇原文中选定的已测工艺 |

295 条工艺记录中，部分评估任务共用实测值。用 `series` 和 `condition` 联合定位一条工艺，用 `series` 和 `code` 查询一种方法在该系列中的结果。[工艺特征表](data/route_features.csv)中的 `series` 和 `paper_series` 可将存档里的 `Zenodo/` 编号对应到正文的 `Wang/` 编号。Wang 的延伸率留空表示该项未参与评分。

## 从哪份数据开始

| 想查什么 | 从这里进入 |
| --- | --- |
| 实测性能、工艺条件与出处 | [工艺记录](data/conditions.csv) · [有序加工步骤](data/processing_steps.csv) · [原始研究](data/series.csv) |
| 性能预测和最终选择 | [候选预测](data/main_model_predictions.csv) · [预测误差](data/prediction_metrics.csv) · [536 条选样记录](data/selection_by_series.csv) |
| 论文中的某张图表 | [13 张图与 10 张表的索引](display_index.csv) · [图 2 配对记录](data/Fig2_paired.csv) · [图 3 与表 S7](data/Fig3_choices.csv) |
| 六个补充系列的结果 | [候选排名](data/independent_rankings.csv) · [逐系列配对结果](data/independent_pairs.csv) |
| 计算输入与源代码 | [模型与试验记录](inputs/records/) · [选样算法](code/model/README.md) · [分析脚本](code/analysis/) |

查看[主评估汇总表](data/selection_summary.csv)时，筛选 `cohort=main` 和 `dataset=All`。8 种数值规则各覆盖 43 个系列，4 种语言模型设置各覆盖 30 个系列（8 个 Borg 和 22 个 LPBF）。比较不同方法时，请使用相同的系列。补充评估的 12 种规则均覆盖 6 个系列。

<a id="ti64-example"></a>

## 单系列案例 · Ti–6Al–4V

**再试一次退火，还是改做热等静压（HIP）？** 图 5 的 `LPBF/09` 系列采用横向拉伸试样。两种方法均从成形态出发，首测均为 800 °C 真空退火 4 h，随后需要从剩余四条工艺中选出一条。

在仓库根目录运行[示例程序](examples/ti64.py)。默认模式读取四张 CSV 表，核对归档的候选排名、二测选择和最终得分。只需 Python 3.10 或更高版本。

```sh
python3 examples/ti64.py
```

[Qiu 等的研究](https://doi.org/10.1016/j.msea.2013.04.099)表明，相比成形态，热等静压后屈服强度降低，断裂延伸率升高。引入这两个变化方向后，HIP 的**期望综合分**从 57.06 升至 75.74，另外三条工艺的分数保持不变。

| 规则 | HIP 排名 | 二测工艺 | 最终保留 | 实测综合分 |
| --- | ---: | --- | --- | ---: |
| R5 | 第 4 名 | 800 °C 退火 2 h | 首测的 4 h 退火 | 89.81 |
| R11 | 第 1 名 | 920 °C、100 MPa 下 HIP 2 h | 二测的 HIP | 94.93 |

[Tao 等报告的实测数据](https://doi.org/10.1007/s41230-018-8064-8)显示，HIP 试样的屈服强度为 861 MPa，断裂延伸率为 13.0%。两条最终保留工艺的综合分均由延伸率决定。用未舍入的实测综合分计算，改选 HIP 后提高了 **5.11 分**。

<details>
<summary>展开图 5，追溯实测值、文献对照与候选排名</summary>

![图 5。文献证据改变热等静压的预期得分与候选排名，右下图列出五个匹配系列的实测得分变化。](docs/figures/fig5.png)

在[实测记录](data/conditions.csv)、[文献对照](data/literature_matches.csv)和[候选排名](data/hip_rankings.csv)中查找 `LPBF/09` 和工艺编号 `lpbf:xlsx:1310`。在[选样表](data/selection_by_series.csv)中对照 `second` 与 `retained`，可以看到 R5 试验了 2 h 退火，最终仍保留 4 h 退火。

</details>

## 如何复核

克隆仓库或解压下载的 ZIP 后，在根目录中执行命令。以下示例适用于 macOS 和 Linux。Windows 用户请使用各虚拟环境下 `Scripts` 目录中的 Python。运行时保留 Python 断言，所有输出写入 `generated/`。

### 快速复核

```sh
python3 reproduce.py --check-only
python3 reproduce.py
```

第一条命令核对[文件校验值](SHA256SUMS)。第二条还会重新匹配已整理的文献对照、计算已记录选择的得分和配对区间，核对 24 张 CSV 表。出现 `All requested checks passed.` 即表示通过。此步骤只使用 Python 标准库。

### 重算单个案例或完整复现

```sh
python3.12 -m venv .analysis
.analysis/bin/python -m pip install -r requirements.txt
.analysis/bin/python examples/ti64.py --replay
.analysis/bin/python reproduce.py --full
```

案例的 `--replay` 模式将已保存的初始预测、模型参数和匹配的文献证据交给[选样算法](code/model/replay_main.py)，在读取未测候选的实测结果前，重新计算两种规则的二测选择和八个期望分。完整复现还会重新拟合预测模型和反馈模型，核对 31 张 CSV 表及 14,256 组参数设置。详见[验证记录](docs/verification.txt)。

数值分析已在 macOS 的 CPython 3.12.13 环境中验证。若 x86-64 Linux 上的树模型预测有差异，请参阅 [Linux 编译说明](docs/numerical_environment.md)。依赖安装完成后可离线运行。

### 重绘论文图表

```sh
python3.10 -m venv .graphics
.graphics/bin/python -m pip install -r code/plotting/requirements.txt
.graphics/bin/python redraw.py --zh
```

[绘图程序](code/plotting/README.md)需要不同版本的 NumPy，因此使用独立环境。以上命令生成 13 张英文图的 PDF 和 SVG 文件、图注、中文版图 1 和 10 张可编辑的 LaTeX 表。只生成表格时，用标准库执行 `python3 redraw.py --tables-only` 即可。

## 数据与结果核查

43 个主系列来自 36 个文献来源。Borg/02 和 Wang/02 共用三条屈服强度记录，评价目标不同，按两个任务分别计分，重采样时共用一个来源。每次重新拟合均排除目标来源、相关文献和等价输入。

**主结果对样本选择有多敏感？** 融合方法比初始排序平均提高 4.34 分。剔除贡献最大的 Borg/05 后，差值为 2.40 分。若同时排除参与早期拟合或选模的来源，得分差和命中率差的区间均包含零。

<details>
<summary>表 S9 · 早期数据重合、Borg/05 的贡献与配对区间</summary>

主评估的 254 条记录中，124 条与早期拟合数据的标识和实测值一致。早期选模验证集的 48 条记录中，39 条与主评估 21 组中的记录有相同标识和实测值，其中 38 条输入也相同。Wang/01 的最终退火时间由 50 分钟修正为 50 小时。按来源统计，25 组与早期拟合重合，其中 22 组也与早期选模重合。

另有 18 组的 16 个来源（91 条记录）均未参与早期拟合和选模。R0、R5 和 R11 分别命中 12、14 和 15 组，平均累积增益为 44.67、52.46 和 52.81 分。该子集仍参与了文献匹配规则的回顾性制定。Borg/05 也在该子集中，贡献了全部 43 组总净增益 186.83 分中的 86.23 分（46.2%）。下表比较 R11 与 R0，差值均由未舍入的结果计算，括号内是按来源配对重采样 2,000 次所得的 95% 区间。

| 纳入范围 | 系列数 | 来源数 | 命中率之差（百分点） | 平均增益之差（分） |
| --- | ---: | ---: | ---: | ---: |
| 主评估 | 43 | 36 | 13.95（2.33 至 26.67） | 4.34（1.00 至 9.44） |
| 无早期来源重合 | 18 | 16 | 16.67（−5.88 至 38.89） | 8.14（0.74 至 19.30） |
| 剔除 Borg/05 | 42 | 35 | 11.90（0.00 至 23.81） | 2.40（0.71 至 4.48） |
| 同时施加两项限制 | 17 | 15 | 11.76（−11.76 至 33.33） | 3.54（−0.21 至 8.18） |

[逐条核查](data/robustness_overlap.csv) · [来源归组](data/robustness_series.csv) · [各组结果](data/robustness_summary.csv) · [配对差值](data/robustness_paired.csv) · [计算代码](code/robustness.py)

</details>

<details>
<summary>补充系列、数据修正与敏感性分析</summary>

另有 6 个补充系列的起点由本研究从原文实测工艺中选取，包括 4 个成形态、1 个固溶态和 1 个冷轧态，均没有匹配的文献证据。相对系列内排序，反馈方法的 10.55 分平均增益差全部来自 CrCoNi–AlTi 系列。

Wang/02 的 1123 K 和 1173 K 已换算为 849.85 °C 和 899.85 °C。修正后，预测输入和 Wang/13 的首测选择发生变化，因此语言模型比较排除 Wang 全部 13 组，仅保留 Borg 的 8 组和 LPBF 的 22 组。[数据修订说明](docs/record_corrections.md) 记录了温度、拉伸应变率、历史提示词及原文定位。图 2c 中的 14 个改选系列来自 R11 与 R0 的比较，表 S7 中的 13 个改选系列来自 R5 与 R0 的比较。

[来源核查记录](docs/record_corrections.md) 补充了 LPBF/14、LPBF/15 和 LPBF/17 的试样方向，以及 EOS M280 制备的 17-4 PH 试样的室温测试条件。AlSi10Mg–SLM500 系列从成形态（AB）开始，原文以 T6B 为基准。[温度核查记录](docs/temperature_correction.md) 说明了 Wang/02 的更正及其对预测输入的影响。

安装分析依赖后，运行 `python code/analysis/check_rate_scale.py` 可检查应变率编码对预测的影响。排除提示词中含缩放应变率的 4 个主系列后，融合方法命中 20/26，同时使用实测和文献的语言模型命中 18/26。完整复算结果见[核验记录](docs/verification.txt)。

[配对区间](data/paired_intervals.csv) · [评分参照](data/reference_summary.csv) · [敏感性分析](data/sensitivity_checks.csv) · [参数选择](data/grid_selected.csv)

</details>

<details>
<summary>哪些步骤会重算，哪些使用已有记录？</summary>

| 步骤 | 复现范围 |
| --- | --- |
| [初始预测](code/training/README.md)与[反馈校正](code/feedback_fit/README.md) | 使用已整理的特征、历史实测值、来源排除记录及论文中的超参数重新拟合。原始文献的特征提取和早期模型选择已事先完成。 |
| [文献匹配](code/matching/README.md) | 在人工检索和整理的文献对照上运行最终匹配规则。规则根据本研究系列回顾性制定。 |
| [工艺选择](code/model/README.md) | 重算主评估数值规则的选择，并与评分前记录核对。组内排序基线在全部 49 个系列上重新拟合，补充系列使用已保存的反馈参数。 |
| [评分及调参](code/methods_checks/README.md) | 重算主评估参数网格。LPBF 嵌套调参和向补充系列迁移参数的分析使用既有决策记录。 |
| [语言模型比较](data/lm_choices.csv) | 使用已归档的提示词、匿名映射及决策，无需调用外部模型。196 条记录中有 144 条纳入分析，其中 78 条来自直接选择，66 条在缺少可比证据时沿用了对应选择。 |

工艺步骤表记录了 195 条工艺的 525 个有序步骤。另 100 条记录的步骤列表为空，合并数据时请保留这些工艺。7 个 Wang 系列的论文链接依据题录与合金信息匹配，见来源表中的 `link_basis` 字段。

</details>

## 引用与数据来源

本文题为 *Combining sparse measurements with literature evidence improves the selection of alloy processing routes*，作者为 Shihua Ma、Jiangpan Wei、Zhupan Cui、Wei Shao 和 Zhenggang Wu。引用研究结果时请注明所用的 Git 提交编号。

使用实验数据时，请按[数据来源表](data/datasets.csv)和[原始研究索引](data/series.csv)引用对应数据集与原始文献。三套数据集的许可信息见来源表，具体材料适用各自的使用条款。
