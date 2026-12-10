# Dialogue Brief

Dialogue Brief runs English dialogue summarization in a browser. Paste a conversation or load an example, select BART or TextRank, and click **生成摘要**. The output shows the generated summary, model used, and runtime. To score a summary against a reference, open **评估选项** and paste the reference before generating.

## Run locally

From the repository root, enter the demo directory and create a Python 3.12 virtual environment.

```bash
cd demo
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` on Windows PowerShell or `source .venv/bin/activate` on macOS or Linux. Install the requirements and start the server.

```bash
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

| Local URL | Purpose |
|---|---|
| [localhost:8000/demo/](http://127.0.0.1:8000/demo/) | Responsive workspace |
| [localhost:8000/gradio/](http://127.0.0.1:8000/gradio/) | Gradio interface |
| [localhost:8000/docs](http://127.0.0.1:8000/docs) | Interactive FastAPI reference |

TextRank runs on CPU with the installed dependencies. For BART, install PyTorch 2.6 or later and set `BART_MODEL_ID` before starting Uvicorn. Provide a local Hugging Face checkpoint directory, or use the [public SAMSum BART checkpoint](https://huggingface.co/philschmid/bart-large-cnn-samsum) to try the integration.

```powershell
python -m pip install "torch>=2.6"
$env:BART_MODEL_ID = "philschmid/bart-large-cnn-samsum"
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

On macOS or Linux, set the same variable with `export BART_MODEL_ID=philschmid/bart-large-cnn-samsum`. The public checkpoint is a third-party model. The BART screenshot in the main README came from a local SAMSum pilot checkpoint. The benchmark results in the main README come from the original training notebook.

The first BART request loads the model and may download its files when a Hugging Face model ID is configured. The demo defaults to a 512-token input limit and uses two beams. If BART loading or generation fails, the app displays the TextRank result and marks the fallback.

## Run in Docker

Run these commands in `demo/`.

```bash
docker build -t dialogue-brief .
docker run --rm -p 127.0.0.1:8000:8000 dialogue-brief
```

To run BART in the container, add `-e BART_MODEL_ID=philschmid/bart-large-cnn-samsum` before the image name. To use a local checkpoint, mount its directory read-only at `/models/bart` and pass `-e BART_MODEL_ID=/models/bart`.

```powershell
$model = (Resolve-Path 'C:/path/to/bart-checkpoint').Path
docker run --rm -p 127.0.0.1:8000:8000 --mount "type=bind,source=$model,target=/models/bart,readonly" -e BART_MODEL_ID=/models/bart dialogue-brief
```

## API and code

`POST /api/summarize` takes a JSON request.

```json
{
  "text": "Amanda: I baked cookies.\nJerry: Can you bring some tomorrow?\nAmanda: Yes.",
  "mode": "textrank",
  "num_sentences": 2,
  "reference": "Amanda will bring cookies tomorrow."
}
```

The response includes `summary`, `effective_mode`, `latency_ms`, `fallback_used`, `truncated`, and optional `rouge`. The API accepts up to 20,000 input characters. BART also enforces its tokenizer input limit.

- `app.py` serves the browser UI and Gradio, validates requests, and selects the inference path.
- `summarizer.py` contains CPU TextRank, lazy-loaded BART inference, and ROUGE scoring.
- `schemas.py` defines the request and response types.
- `static/` contains the browser workspace and calls the same FastAPI endpoint.

Run the existing checks from `demo/` with `python -m pytest -q tests`.
