# 基于 SAMSum 的对话摘要

自然语言处理与大语言模型项目。输入一段英文多人对话，提取关键信息并生成简洁摘要。

原实验比较了抽取式 TextRank 基线和在 SAMSum 上微调的 `facebook/bart-large-cnn`。来自 [SAMSum 数据集](https://huggingface.co/datasets/knkarthick/samsum) 的训练集、验证集和测试集分别包含 14,731、818 和 819 条对话。

## 交互演示

在工作台中粘贴英文对话或载入示例，选择 BART 或 TextRank 后生成摘要。页面显示实际推理模型和耗时，支持复制摘要。填写参考摘要后，还可以查看 ROUGE 评分。项目提供 FastAPI 接口、适配手机的网页、Gradio 演示页和 Dockerfile。

![SAMSum 对话摘要工作台的 BART 实测截图](demo/docs/workspace.png)

[本机启动、Docker 和 API 操作说明](demo/README.md)

## 原实验结果

原 Notebook 使用测试集前 200 条对话做对比。表中分数为逐条计算 ROUGE F1、取平均后乘以 100 的结果。

| 模型 | ROUGE-1 | ROUGE-2 | ROUGE-L |
|---|---:|---:|---:|
| TextRank 基线 | 28.72 | 7.94 | 22.20 |
| 全参微调 BART | 51.03 | 25.80 | 41.04 |

原 Notebook 涵盖数据探索、TextRank 基线、BART 微调、权重选择、摘要生成和错误案例分析。

## 项目文件

- [原始实验 Notebook](COMP7045_Mini_Project.ipynb)
- [项目报告](https://github.com/Nai-bo/COMP7045-Dialogue-Summarization/raw/refs/heads/main/COMP7045_report.pdf)与[答辩幻灯片](https://github.com/Nai-bo/COMP7045-Dialogue-Summarization/raw/refs/heads/main/COMP7045_presentation.pdf)
- [工作台代码与操作说明](demo/README.md)

## 运行原 Notebook

在仓库根目录安装实验依赖。

```bash
python -m pip install -r requirements.txt
```

用 Jupyter 或 Colab 打开 `COMP7045_Mini_Project.ipynb`。运行 BART 微调单元时，请选择 GPU 环境。
