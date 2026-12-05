# AI Playground – Understanding LLM Parameters

A beginner-friendly chatbot built with Python, Streamlit, and the OpenAI SDK.
It connects to OpenRouter and lets you experiment with temperature, maximum
output tokens, and streamed responses.

## Prerequisites

- Python 3.11 or newer
- An OpenRouter account and API key
- Internet access to load the current OpenRouter model list and send requests

## Installation

Open the project folder in VS Code, then open **Terminal → New Terminal**.
Run these commands from the folder containing `app.py`.

If this project does not already have a virtual environment, create one (it
keeps this project's Python packages separate):

```powershell
py -m venv venv
```

Activate it in PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell says script execution is disabled, allow scripts for only this
terminal session, then activate the environment:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\venv\Scripts\Activate.ps1
```

The `(venv)` prefix in the terminal means the environment is active. Install
the project packages:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Configure the OpenRouter API key

1. Open the project's `.env` file.
2. Set `OPENROUTER_API_KEY` to your OpenRouter key. Keep the key private and
   do not commit `.env` to source control.
3. Optionally set `OPENROUTER_MODEL` to a model ID from the app's current
   model dropdown. If it is blank, the app selects the first model returned
   by OpenRouter.

For example, the file has this format (replace the empty key locally):

```dotenv
OPENROUTER_API_KEY=
OPENROUTER_MODEL=
```

The `.env.example` file is a safe template and contains no credentials.
Model choices are fetched from OpenRouter when the app loads; the app does not
assume a hard-coded model is currently available.

## Run the application

With the virtual environment active, run:

```powershell
python -m streamlit run app.py
```

Streamlit opens the app in your browser. The sidebar contains model and
generation settings; the main area contains the prompts and chat history.

## Understanding the settings

### Temperature

Temperature controls randomness and creativity. Lower values tend to produce
more predictable answers; higher values can produce more varied answers.
Different models may interpret this setting somewhat differently.

### Maximum Output Tokens

This setting limits how much text the model can generate in one response.
Tokens are pieces of words and punctuation, not necessarily whole words.
Responses may stop when this limit is reached.

### Streaming

When streaming is enabled, text appears progressively as the model generates
it. When disabled, the app waits and then displays the complete response.
