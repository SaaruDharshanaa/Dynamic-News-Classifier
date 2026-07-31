# Dynamic News Classifier 📰

This beginner project accepts a `.csv` or `.xlsx` news dataset and uses **Ollama**, an AI model running on your own computer, to classify each article.

## 1. Install VS Code

1. Install [Visual Studio Code](https://code.visualstudio.com/).
2. Open VS Code.
3. Click **Extensions** in the left sidebar.
4. Install the extension called **Python** by Microsoft.

## 2. Install Python

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/).
2. During installation, tick **Add Python to PATH**.
3. Restart VS Code after installation.

## 3. Install Ollama and an AI model

1. Install Ollama from [ollama.com](https://ollama.com/).
2. In VS Code, open **Terminal → New Terminal**.
3. Run this command:

```powershell
ollama pull llama3.2:3b
```

This download is the local AI brain. The first download can take time.

## 4. Open this project in VS Code

1. Extract or copy the `news-classifier` folder somewhere easy, such as Documents.
2. In VS Code, choose **File → Open Folder**.
3. Select the `news-classifier` folder.
4. Open **Terminal → New Terminal**.

## 5. Create a Python environment and install packages

Run these commands one at a time in the VS Code terminal:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks activation, run this once in the terminal and then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

In VS Code, press `Ctrl+Shift+P`, choose **Python: Select Interpreter**, then select the interpreter containing `.venv`.

## 6. Start the website

Make sure Ollama is open/running, then run:

```powershell
uvicorn app:app --reload
```

Open this link in your browser: <http://127.0.0.1:8000>

## 7. Test it

1. On the website, select `sample_news.csv`.
2. Click **Classify Dataset**.
3. Read the results and click **Download Results as CSV**.

## Dataset format

The app requires article text in one of these column names: `content`, `text`, `article`, `description`, or `body`.

Optional title column names: `title`, `headline`, or `news_title`.

Example:

```csv
title,content
"Market update","Shares rose after the central bank policy announcement."
```

## How the dynamic categories work

The AI always picks one stable broad category (Technology, Sports, Health, etc.) for clean filtering. It then creates a flexible subcategory, tags, and summary from the article. This lets new subjects such as quantum computing or climate litigation work without changing your code.

## Limits and next improvements

The first version processes 30 rows per upload because local AI reads articles one by one. Change `MAX_ROWS_PER_REQUEST` in `app.py` later after testing. For very large datasets, the next improvement is background processing with a progress bar.
