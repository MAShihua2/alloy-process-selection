# 合金工艺选择论文数据与代码

论文题目为 *Combining sparse measurements with literature evidence improves the selection of alloy processing routes*。

## 从哪份数据开始

| 想查看的内容 | 文件 | 读法 |
| --- | --- | --- |
| 每条工艺的实测性能和综合分 | [conditions.csv](data/conditions.csv) | 主评估 254 条，补充系列 41 条。用系列编号和工艺标识共同定位一条记录。 |
| 材料、成形与测试参数 | [route_features.csv](data/route_features.csv) | 每条路线一行。series 保留原始编号，paper_series 对应论文中的编号。 |
| 工艺顺序与热处理参数 | [processing_steps.csv](data/processing_steps.csv) | 按 step 从小到大读取。195 条路线有 525 个有序步骤，另 100 条的步骤列表为空。合并数据时保留后者，成形和测试条件见上一表。 |
| 每项数据的文献出处 | [series.csv](data/series.csv) | 保留原始数据集、研究来源及工作表行号或图表位置。7 个 Wang 系列的论文链接由题录和合金信息匹配，已在 link_basis 标明。 |
| 12 种规则的结果 | [selection_summary.csv](data/selection_summary.csv) | 筛选 cohort 为 main、dataset 为 All，按各规则实际覆盖的系列数读取。随机规则取所有可行二测选择的期望，命中数可为小数。 |
| 二测选了什么、最终保留什么 | [selection_by_series.csv](data/selection_by_series.csv) | 主评估中 8 种数值规则各覆盖 43 组，4 种语言模型设置各覆盖 30 组。补充评估中 12 种规则各覆盖 6 组，合计 536 行。second 是二测工艺，retained 是起点、首测和二测中实测分最高的工艺。 |
| 哪些数据参与过早期拟合或选模 | [逐条记录](data/robustness_overlap.csv)、[逐系列记录](data/robustness_series.csv) | 分别核对来源、工艺标识、实测值和输入特征。 |
| 去除重合来源和最大贡献系列后结果如何 | [分组结果](data/robustness_summary.csv)、[配对差值](data/robustness_paired.csv) | 表 S9 使用相同预测和选择，只改变纳入统计的系列。 |
| 每张图表用哪些数据与代码 | [display_index.csv](display_index.csv) | 6 张主图、7 张补图、1 张主表和 9 张补表均可按编号检索。 |
| 字段、单位与方法编号 | [DATA_DICTIONARY.md](DATA_DICTIONARY.md) | 说明各表主键、模型字段、来源和计分方式。 |

以图 5 的横向 Ti–6Al–4V 为例，在 conditions.csv 中筛选 LPBF/09，再用工艺编号 lpbf:xlsx:1310 定位热等静压（HIP）。[hip_rankings.csv](data/hip_rankings.csv) 显示，按反馈后均值计算综合分时，HIP 在四条候选中排第一。改用期望综合分后降至第四，加入文献对照后回到第一。[literature_matches.csv](data/literature_matches.csv) 给出对照的方向和出处。

## 如何复核

克隆仓库或下载并解压 ZIP 后，在仓库根目录执行。只核对数据和论文主要结果时，使用 Python 3.10 或以上版本，无需安装额外软件包。

```sh
python reproduce.py
```

如需重新拟合模型或绘图，请按 [英文说明](README.md) 分别创建 Python 3.12 和 3.10 环境。两个环境使用的 NumPy 版本不同。在支持融合乘加指令的 Linux x86-64 机器上，如果树模型复算存在差异，请参阅 [Linux x86-64 的树模型重拟合说明](docs/numerical_environment.md)。安装 GCC、Python 开发头文件和 Cython 3.2.6 后，在已激活的 Python 3.12 环境中执行以下命令。

```sh
bash tools/prepare_fma.sh
PYTHONPATH="$PWD/.analysis/fma:${PYTHONPATH:-}" python -B reproduce.py --full
```

| 命令 | 功能 |
| --- | --- |
| `python reproduce.py --check-only` | 检查文件是否完整。 |
| `python reproduce.py` | 重算已记录选择的得分、命中数、配对区间和敏感性结果，核对 24 份 CSV。 |
| `python reproduce.py --full` | 增加模型重拟合、二测选择、评分参照和主评估 14,256 组参数复算，合计核对 31 份 CSV，另核对完整参数网格。 |
| `python redraw.py` | 用归档数据重绘 13 张英文图，导出图注和 10 张 LaTeX 表。 |

结果写入 generated/。data/ 保存已核对的结果和来源，inputs/ 保存模型、记录及图表输入，code/ 按分析任务分目录。两种复核模式均使用已保存的语言模型选择，不会调用外部服务。LPBF 嵌套调参和向补充系列转移参数的比较使用已保存的选择记录。

## 读数注意事项

主评估包含 43 个系列、36 个来源和 37 个按数据集分别留出的组合。Borg/02 和 Wang/02 来自同一篇论文，性能目标不同，分别计数，重采样时共用同一个来源。每组以实测综合分最低的工艺为起点，首测相同。初始排序（R0）、实测反馈（R5）和实测反馈加文献证据（R11）分别命中 28、31 和 34 组，平均累积增益为 42.00、45.96 和 46.34 分。实测反馈贡献 3.96 分，文献证据再贡献 0.38 分。只有 5 组匹配到文献对照，其中 4 组相对 R5 改选，3 组最终得分提高。

主评估的 254 条记录中，124 条与早期拟合数据的标识和实测值一致。重新拟合时逐一排除了目标来源、相关论文和等价输入。早期选模验证集的 48 条记录中，39 条与主评估 21 组中的记录有相同标识和实测值，其中 38 条输入也相同。Wang/01 的最终退火时间由 50 分钟修正为 50 小时。按来源统计，25 组与早期拟合重合，其中 22 组也与早期选模重合。

另有 18 组的 16 个来源（91 条记录）均未参与早期拟合和选模。R0、R5 和 R11 分别命中 12、14 和 15 组，平均累积增益为 44.67、52.46 和 52.81 分。该子集仍参与了文献匹配规则的回顾性制定。Borg/05 也在该子集中，贡献了全部 43 组总净增益 186.83 分中的 86.23 分（46.2%）。下表比较 R11 与 R0，差值均由未舍入的结果计算，括号内是按来源配对重采样 2,000 次所得的 95% 区间。

| 纳入范围 | 系列数 | 来源数 | 命中率之差（百分点） | 平均增益之差（分） |
| --- | ---: | ---: | ---: | ---: |
| 主评估 | 43 | 36 | 13.95（2.33 至 26.67） | 4.34（1.00 至 9.44） |
| 无早期来源重合 | 18 | 16 | 16.67（−5.88 至 38.89） | 8.14（0.74 至 19.30） |
| 剔除 Borg/05 | 42 | 35 | 11.90（0.00 至 23.81） | 2.40（0.71 至 4.48） |
| 同时施加两项限制 | 17 | 15 | 11.76（−11.76 至 33.33） | 3.54（−0.21 至 8.18） |

同时施加两项限制后，两个区间均包含零。另有 6 个补充系列的起点由本研究从原文实测工艺中选取，包括 4 个成形态、1 个固溶态和 1 个冷轧态，均没有匹配的文献证据。相对系列内排序，反馈方法的 10.55 分平均增益差全部来自 CrCoNi–AlTi 系列。

正文中的 Wang 对应存档里的 Zenodo。Wang 只评价屈服强度，延伸率空白不表示 0。Wang/02 的 1123 K 和 1173 K 已换算为 849.85 °C 和 899.85 °C。修正后，预测输入和 Wang/13 的首测选择发生变化，因此语言模型比较排除 Wang 全部 13 组，仅保留 Borg 的 8 组和 LPBF 的 22 组。[数据修订说明](docs/record_corrections.md) 记录了温度、拉伸应变率、历史提示词及原文定位。图 2c 的 14 个改选系列比较 R11 与 R0，表 S7 的 13 个改选系列比较 R5 与 R0。

[来源核查记录](docs/record_corrections.md) 补充了 LPBF/14、LPBF/15 和 LPBF/17 的试样方向，以及 EOS M280 制备的 17-4 PH 试样的室温测试条件。AlSi10Mg–SLM500 系列从成形态（AB）开始，原文以 T6B 为基准。[温度核查记录](docs/temperature_correction.md) 说明了 Wang/02 的更正及其对预测输入的影响。

安装分析依赖后，运行 `python code/analysis/check_rate_scale.py` 可检查应变率编码对预测的影响。排除提示词中含缩放应变率的 4 个主系列后，融合方法命中 20/26，同时使用实测和文献的语言模型命中 18/26。完整复算结果见[核验记录](docs/verification.txt)。
