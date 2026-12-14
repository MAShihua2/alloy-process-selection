# 只有两次追加试验，如何选择合金工艺？

[English](README.md) · [数据字典](DATA_DICTIONARY.md) · [图表索引](display_index.csv) · [复现指南](docs/guide_zh.md)

给定合金成分和一条已测工艺，先试验预测得分最高的候选工艺，再用两条工艺的实测结果和可比文献证据[选择下一条工艺](code/model/replay_main.py)。最终保留实测得分最高的工艺。

<details>
<summary>查看工艺选择流程（图 1）</summary>

![根据初始预测选择首测工艺，利用实测反馈与文献证据更新其余候选的预测，再选择二测工艺。](docs/figures/fig1_ZH.png)

</details>

## 主要结果

我们用 [43 个系列的已发表实验记录](data/main_comparison.csv)模拟选样。三种方法均从各系列得分最低的工艺出发，首测工艺相同。

| 二测依据 | 最优工艺命中数（命中率） | 相对起点的平均增益 |
| --- | ---: | ---: |
| 初始预测排序 | 28/43（65.12%） | 42.00 分 |
| 实测反馈 | 31/43（72.09%） | 45.96 分 |
| 实测反馈与文献证据 | **34/43（79.07%）** | **46.34 分** |

与初始排序相比，实测反馈平均提高 3.96 分。仅 5 个系列有[可比的文献对照](data/literature_matches.csv)，加入后全体平均再提高 0.38 分，合计 **4.34 分**。

## 快速运行

在仓库根目录依次运行 [Ti–6Al–4V 案例](docs/guide_zh.md#ti64-example)和结果核查程序。只需 Python 3.10 或更高版本，无需安装第三方包。

```sh
python3 examples/ti64.py
python3 reproduce.py
```

[实测数据](data/conditions.csv) · [完整复现与绘图](docs/guide_zh.md#如何复核) · [稳健性核查](docs/guide_zh.md#数据与结果核查) · [引用与来源](docs/guide_zh.md#引用与数据来源)
