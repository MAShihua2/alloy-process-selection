# Alloy process selection

Data and code for *Combining sparse measurements with literature evidence improves the selection of alloy processing routes*.

[Measurements](data/conditions.csv) · [Sources and units](data/README.md) · [Literature evidence](data/literature_matches.csv) · [Selection code](code/model/replay_main.py)

**Which processing route should we test next if only two more trials are possible?** For a fixed alloy composition, we start with one measured route and test the candidate with the highest predicted score. We then use both measurements and any comparable literature evidence to update predictions and choose the second trial. We keep the best measured route among the three.

We replayed 43 experimental series from the [Borg, Wang and LPBF datasets](data/datasets.csv). All three methods started from the lowest-scoring route in each series and shared the same first trial. Five series had comparable literature evidence.

<details>
<summary>中文简介与复现指引</summary>

给定合金成分和一条已测工艺，如何用两次追加试验找到最优工艺？首测选择预测得分最高的候选工艺，再用起点和首测的实测结果校正预测。有可比文献时，进一步更新相关候选的预测。二测后，保留三条工艺中实测得分最高的一条。

在 43 个已发表的实验系列中，三种方法均从各系列实测得分最低的工艺出发，首测相同。按初始排序、仅用实测反馈、融合实测反馈与文献证据，分别命中最优工艺 28、31 和 34 次。

在仓库根目录运行 `python3 reproduce.py` 可核对主要结果。重新拟合模型请按下方步骤运行完整复现。打开 `generated/selection_summary.csv`，筛选 `cohort=main` 和 `dataset=All`，查看 R0、R5、R11 三行的命中率和平均增益。

</details>

## Reproduce the results

**Quick check** — Run `python3 reproduce.py` from the repository root with Python 3.10 or later. It scores the archived decisions against the measurements and verifies 24 tables using only the standard library.

**Full run** — To refit the predictors and feedback models and verify all 31 tables, use a clean Python 3.12 environment.

```sh
python -m pip install -r requirements.txt
python reproduce.py --full
```

Both runs use archived language-model responses and curated literature comparisons. No API key is needed. If tree fits differ on x86-64 Linux, see the [build instructions](code/training/prepare_fma.sh).

## Check the main result

In `generated/selection_summary.csv`, filter for `cohort=main` and `dataset=All`. A hit means the retained route attained the best measured score in its series. Mean gain is measured from the starting route.

| Basis for the second trial | Optima found | Hit rate | Mean gain (points) |
| --- | ---: | ---: | ---: |
| Initial ranking (R0) | 28/43 | 65.12% | 42.00 |
| Measurement feedback (R5) | 31/43 | 72.09% | 45.96 |
| Feedback and literature (R11) | **34/43** | **79.07%** | **46.34** |

<details>
<summary>Find the numerical results for Figs. 2–6 and Table S9 · 论文图表数据索引</summary>

The quick check creates the following files in `generated/`.

| Paper | What to check | Files and filters |
| --- | --- | --- |
| Fig. 2 | Trial choices and paired differences | `selection_by_series.csv`, `Fig2_paired.csv` (`changed=True` for the 14 switches), `Fig2_intervals.csv` |
| Fig. 3 | Prediction errors and second choices | `prediction_metrics.csv` (`split=untested`), `Fig3_choices.csv` |
| Fig. 4 | Effect of the first-trial measurement | `paired_intervals.csv` (`contrast=both measurements minus start only`). See the [input records](data/analysis/first_trial_ablation.csv) for individual series. |
| Fig. 5 | Five series with comparable evidence and the Ti–6Al–4V case | `main_comparison.csv` (`matched=1`), `hip_rankings.csv` (`LPBF/09`) |
| Fig. 6 | Six additional series | `independent_rankings.csv`, `independent_pairs.csv` |
| Table S9 | Sensitivity to source overlap and removal of Borg/05 | `robustness_summary.csv`, `robustness_paired.csv` (`method=R11`, `comparator=R0`) |

</details>
