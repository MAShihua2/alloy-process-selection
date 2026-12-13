# 合金工艺选择论文数据与代码

论文题目为 *Combining sparse measurements with literature evidence improves the selection of alloy processing routes*。

## 从哪份数据开始

| 想查看的内容 | 文件 | 读法 |
| --- | --- | --- |
| 每条工艺的实测性能和综合分 | [conditions.csv](data/conditions.csv) | 主评估 254 条，独立系列 41 条。用系列编号和工艺标识共同定位一条记录。 |
| 材料、成形与测试参数 | [route_features.csv](data/route_features.csv) | 每条路线一行。series 保留原始编号，paper_series 对应论文中的编号。 |
| 工艺顺序与热处理参数 | [processing_steps.csv](data/processing_steps.csv) | 按 step 从小到大读取。195 条路线有 525 个有序步骤，另 100 条的步骤列表为空。合并数据时保留后者，成形和测试条件见上一表。 |
| 每项数据的文献出处 | [series.csv](data/series.csv) | 保留原始数据集、研究来源及工作表行号或图表位置。7 个 Wang 系列的论文链接由题录和合金信息匹配，已在 link_basis 标明。 |
| 12 种规则的结果 | [selection_summary.csv](data/selection_summary.csv) | 筛选 cohort 为 main、dataset 为 All，得到图 2 的总体结果。随机规则取所有可行二测选择的期望，命中数可为小数。 |
| 二测选了什么、最终保留什么 | [selection_by_series.csv](data/selection_by_series.csv) | 49 个系列乘 12 种规则，共 588 行。second 是二测工艺，retained 是起点、首测和二测中实测分最高的工艺。 |
| 每张图表用哪些数据与代码 | [display_index.csv](display_index.csv) | 6 张主图、7 张补图、1 张主表和 8 张补表均可按编号检索。 |
| 字段、单位与方法编号 | [DATA_DICTIONARY.md](DATA_DICTIONARY.md) | 说明各表主键、模型字段、来源和计分方式。 |

以图 5 的横向 Ti–6Al–4V 为例，在 conditions.csv 中筛选 LPBF/09，再用工艺编号 lpbf:xlsx:1310 定位热等静压（HIP）。[hip_rankings.csv](data/hip_rankings.csv) 显示，按反馈后均值计算综合分时，HIP 在四条候选中排第一。改用期望综合分后降至第四，加入文献对照后回到第一。[literature_matches.csv](data/literature_matches.csv) 给出对照的方向和出处。

## 如何复核

克隆仓库或下载并解压 ZIP 后，在仓库根目录执行。只核对数据和论文主要结果时，使用 Python 3.10 或以上版本，无需安装额外软件包。

```sh
python reproduce.py
```

如需重新拟合模型或绘图，请按 [英文说明](README.md) 分别创建 Python 3.12 和 3.10 环境。两个环境使用的 NumPy 版本不同。

| 命令 | 功能 |
| --- | --- |
| `python reproduce.py --check-only` | 检查文件是否完整。 |
| `python reproduce.py` | 重算已记录选择的得分、命中数、配对区间和敏感性结果，核对 20 份 CSV。 |
| `python reproduce.py --full` | 增加模型重拟合、二测选择、评分参照和主评估 14,256 组参数复算，合计核对 27 份 CSV，另核对完整参数网格。 |
| `python redraw.py` | 用归档数据重绘 13 张英文图，导出图注和 9 张 LaTeX 表。 |

结果写入 generated/。data/ 保存已核对的结果和来源，inputs/ 保存模型、记录及图表输入，code/ 按分析任务分目录。两种复核模式均使用已保存的语言模型选择，不会调用外部服务。LPBF 嵌套调参和向独立系列转移参数的比较使用已保存的选择记录。

## 读数注意事项

主评估在 43 个系列中选取实测综合分最低的工艺为起点，首测相同。初始排序、实测反馈、实测反馈与文献证据分别命中 29、32 和 35 个系列。后两步带来的平均分差分别为 4.28 和 0.38 分，总差为 4.67 分。各项由未舍入的逐系列结果独立计算。

Borg/02 和 Wang/02 来自同一篇论文，性能目标不同。它们在评估中分别计数，重采样时共用同一个来源。主评估共 36 个来源、37 个按数据集分别留出的组合。6 个独立系列从原研究指定的参照工艺开始，均没有匹配的文献证据，单独统计。

正文中的 Wang 对应存档里的 Zenodo。Wang 只评价屈服强度，延伸率空白不表示 0。图 2c 中的 14 个改选系列比较的是融合方法与初始排序。表 S7 中的 13 个改选系列比较的是仅用实测反馈与初始排序。

[核验记录](docs/verification.txt) 可用于对照本次复算。[数据来源表](data/datasets.csv)列出三套公开数据的作者、DOI 与许可条件。使用实测数据时，请同时引用对应的数据集和原始研究。引用本文结果时，请注明所用版本的 Git 提交编号。
