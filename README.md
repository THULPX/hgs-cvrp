# 混合遗传搜索与物流路径优化

给定客户需求和车辆容量，如何让车队用更短的总里程完成配送？

**专用版在全部 20 组中保持原路程**。与同轮重跑的原版比较，专用版平均节省 7.4% 的时间。若进一步限制近邻，平均耗时下降 9.4%，部分路线会变长。

[演示文稿](ppt/CV-A1_HGS-CVRP.pptx)　[原版与首轮](docs/baseline.md)　[逐次记录](benchmarks/v2/runs.csv)　[结果汇总](benchmarks/v2/summary.csv)　[依赖来源](sources.md)

## 方法

本机直接编译 HGS-CVRP 的 C++ 源码，保留默认 SWAP* 搜索。专用版只接受没有时长约束的实例，使用跨模块编译优化。近邻版进一步把每个客户的候选近邻参数从 20 调到 10。近邻关系对称化后，实际数量可能超过 10。

原版和首轮均以 /O2 编译，专用版还启用 /Ob3、/GL 与 /LTCG。不能将提速单独归因于移除时长惩罚。耗时受本机负载影响。

## 第二轮实测

本轮交替运行四种方法，共 80 次。各方法均在连续 300 轮无改善时停止。

| 方法 | 平均路程 | 平均耗时（毫秒） | 相对原版耗时 |
| --- | ---: | ---: | ---: |
| 原版 | 39,118.25 | 1,132 | 基准 |
| 首轮自适应 | 39,076.20 | 1,162 | +2.6% |
| 纯容量专用版 | 39,118.25 | 1,048 | −7.4% |
| 专用版加 10 近邻 | 39,111.35 | 1,025 | −9.4% |

### 缩小邻域更快，但有 8 组路程变长

每个算例运行五个种子，平均路程越低越好。

| 算例 | 原版 | 首轮自适应 | 专用版加 10 近邻 |
| --- | ---: | ---: | ---: |
| X-n101-k25 | 27,605.6 | 27,598.4 | 27,607.6 |
| X-n125-k30 | 55,819.4 | 55,695.2 | 55,804.4 |
| X-n162-k11 | 14,169.0 | 14,161.8 | 14,157.4 |
| X-n200-k36 | 58,879.0 | 58,849.4 | 58,876.0 |

10 近邻版比原版短 11 组、持平 1 组、长 8 组。优先保持原版路程时选纯容量专用版，优先减少等待时可用 10 近邻版。

## 复现实验

实验环境为 Windows 11、Python 3.12.4 和 RTX 3050 Laptop 4 GB。需要 Windows 和带 C++ 工具的 Visual Studio 2022。默认通过 vswhere 定位，亦可将环境变量 VCVARS 指向 vcvars64.bat。

在仓库根目录用 PowerShell 创建环境并运行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe reproduce.py
```

首次运行需要 Git 和网络。后续命令中的 python 均指该虚拟环境的解释器。可单独执行 `python prepare.py` 下载必要输入，使用 `--references` 可同时获取参考仓库。准备完成后，使用上述虚拟环境运行 `python reproduce.py --offline` 可离线重跑。已有首轮结果时可加 `--v2-only`。脚本会先将旧结果备份至 history。

- [run.py](run.py) 实现原版和首轮对照，[run_v2.py](run_v2.py) 实现本轮方法。
- [analyze.py](analyze.py) 从本地详细输出重算统计并检查一致性。复跑写入 results 与 results_v2，不会改写 benchmarks 下的交付快照。
- [benchmarks/v1](benchmarks/v1) 与 [benchmarks/v2](benchmarks/v2) 只保留小型记录。大文件和上游仓库由 .gitignore 排除。
- `python -m unittest discover -s tests -v` 用标准库离线检查结果快照与 PPT 结构，无需显卡或训练。GitHub Actions 运行相同检查。

原版与修改版均使用 MSVC /O2。停止条件相同，实际迭代次数可不同。耗时包含进程启动和读写。

[第三方许可说明](LICENSE.md)。
