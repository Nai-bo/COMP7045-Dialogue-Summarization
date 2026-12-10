# Dialogue Summarization on SAMSum

COMP7045 Natural Language Processing & Large Language Model project. The task is to summarize a multi-speaker English conversation as a short piece of text.

The original notebook compares an extractive TextRank baseline with `facebook/bart-large-cnn` fine-tuned on SAMSum. The [SAMSum dataset](https://huggingface.co/datasets/knkarthick/samsum) provides 14,731 training, 818 validation, and 819 test examples.

## Demo

[Dialogue Brief](demo/README.md) is an interactive workspace for pasting a conversation, running BART or TextRank, and copying the summary. It reports the model used, latency, and optional ROUGE scores against a reference. The demo includes a FastAPI endpoint, a responsive web UI, a Gradio page, and a Dockerfile.

![The Dialogue Brief workspace showing a BART-generated summary](demo/docs/workspace.png)

[Local setup, Docker, and API examples](demo/README.md)

## Notebook results

The original notebook evaluated the first 200 test conversations. The table reports mean per-example ROUGE F1 on a 0–100 scale.

| Model | ROUGE-1 | ROUGE-2 | ROUGE-L |
|---|---:|---:|---:|
| TextRank baseline | 28.72 | 7.94 | 22.20 |
| Fine-tuned BART | 51.03 | 25.80 | 41.04 |

The notebook covers data exploration, an extractive baseline, BART fine-tuning, checkpoint selection, generation, and qualitative error analysis.

## Repository contents

- [Original notebook](COMP7045_Mini_Project.ipynb)
- [Project report](COMP7045_report.pdf) and [presentation](COMP7045_presentation.pdf)
- [Demo implementation and instructions](demo/README.md)

## Notebook setup

```bash
python -m pip install -r requirements.txt
```

Open `COMP7045_Mini_Project.ipynb` in Jupyter or Colab. Use a GPU runtime for the BART fine-tuning cells.
