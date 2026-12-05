"""A beginner-friendly chatbot for exploring OpenRouter model parameters."""

from __future__ import annotations

import json
import os
from collections.abc import Generator
from urllib.error import URLError
from urllib.request import Request, urlopen

import streamlit as st
from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIError,
    APIStatusError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)
from openai.types.chat import ChatCompletionMessageParam


OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
MODELS_URL = f"{OPENROUTER_BASE_URL}/models"
DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful, knowledgeable, and professional AI assistant. "
    "Provide clear, accurate, and structured answers."
)
TEMPERATURE_HELP = (
    "Temperature controls the randomness and creativity of AI responses. "
    "Lower values produce more predictable responses, while higher values "
    "produce more varied responses."
)
TOKEN_HELP = (
    "Maximum output tokens control the maximum amount of text the AI can "
    "generate in its response. Tokens are pieces of words, not necessarily "
    "complete words."
)
STREAM_HELP = (
    "Streaming displays the AI response progressively as it is generated "
    "instead of waiting for the entire response."
)


load_dotenv()
st.set_page_config(page_title="AI Playground", page_icon="🤖", layout="wide")


def get_config_value(name: str) -> str:
    """Read a setting from local environment variables or Streamlit secrets."""
    value = os.getenv(name, "").strip()
    if value:
        return value
    try:
        secret_value = st.secrets.get(name, "")
    except FileNotFoundError:
        return ""
    return str(secret_value).strip()


@st.cache_data(ttl=300, show_spinner=False)
def fetch_available_models() -> list[dict[str, str]]:
    """Fetch current model IDs from OpenRouter's public models endpoint."""
    request = Request(MODELS_URL, headers={"Accept": "application/json"})
    with urlopen(request, timeout=10) as response:
        payload = json.load(response)

    entries = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(entries, list):
        raise ValueError("The model list response had an unexpected format.")

    models: list[dict[str, str]] = []
    for entry in entries:
        if isinstance(entry, dict) and isinstance(entry.get("id"), str):
            model_id = entry["id"]
            name = entry.get("name")
            models.append(
                {"id": model_id, "name": name if isinstance(name, str) else model_id}
            )
    if not models:
        raise ValueError("OpenRouter returned no available models.")
    return models


def build_messages(
    system_prompt: str,
    history: list[dict[str, str]],
    user_prompt: str,
) -> list[ChatCompletionMessageParam]:
    """Build the system, previous conversation, and current user messages."""
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": system_prompt}
    ]
    for turn in history:
        messages.append({"role": "user", "content": turn["user"]})
        messages.append({"role": "assistant", "content": turn["assistant"]})
    messages.append({"role": "user", "content": user_prompt})
    return messages


def stream_completion(
    client: OpenAI,
    model: str,
    messages: list[ChatCompletionMessageParam],
    temperature: float,
    max_tokens: int,
) -> Generator[str, None, None]:
    """Yield text chunks as OpenRouter generates them."""
    stream = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=True,
    )
    for chunk in stream:
        if chunk.choices:
            content = chunk.choices[0].delta.content
            if isinstance(content, str) and content:
                yield content


def friendly_api_error(error: APIError) -> str:
    """Translate common OpenRouter errors into actionable messages."""
    if isinstance(error, AuthenticationError):
        return "The API key was rejected. Check OPENROUTER_API_KEY in your .env file."
    if isinstance(error, RateLimitError):
        return "OpenRouter rate limit reached. Wait a little and try again."
    if isinstance(error, APIConnectionError):
        return "Could not connect to OpenRouter. Check your internet connection and retry."
    if isinstance(error, APIStatusError):
        if error.status_code == 402:
            return "Your OpenRouter account has insufficient credits. Add credits and retry."
        if error.status_code == 404:
            return "That model is unavailable. Choose another model from the current list."
        if error.status_code == 403:
            return "The API key is invalid or does not have permission for this request."
        if error.status_code == 400:
            return (
                "OpenRouter rejected the request. Check the selected model and "
                "try a lower token limit."
            )
        return f"OpenRouter returned an error (HTTP {error.status_code}). Please retry."
    return "OpenRouter could not complete the request. Please try again."


st.title("AI Playground")
st.caption("Explore how LLM settings change the answers you get.")

with st.sidebar:
    st.header("LLM Configuration")
    temperature = st.slider(
        "Temperature",
        min_value=0.0,
        max_value=2.0,
        value=0.7,
        step=0.1,
        help=TEMPERATURE_HELP,
    )
    max_tokens = st.number_input(
        "Maximum Output Tokens",
        min_value=50,
        max_value=4000,
        value=500,
        step=50,
        help=TOKEN_HELP,
    )
    stream_enabled = st.toggle(
        "Stream Response",
        value=True,
        help=STREAM_HELP,
    )

    st.subheader("Model Selection")
    try:
        available_models = fetch_available_models()
    except (URLError, TimeoutError, json.JSONDecodeError, ValueError):
        available_models = []
        st.warning(
            "Could not load OpenRouter's current model list. Check your connection "
            "and refresh the page before choosing a model."
        )

    if available_models:
        model_ids = [model["id"] for model in available_models]
        model_labels = {
            model["id"]: f'{model["name"]} ({model["id"]})'
            for model in available_models
        }
        configured_model = get_config_value("OPENROUTER_MODEL")
        if configured_model in model_ids:
            default_index = model_ids.index(configured_model)
        else:
            default_index = 0
            if configured_model:
                st.info(
                    "OPENROUTER_MODEL is not in the current available list. "
                    "Choose a listed model below."
                )
        selected_model = st.selectbox(
            "Available OpenRouter models",
            options=model_ids,
            index=default_index,
            format_func=lambda model_id: model_labels[model_id],
            help="Models are loaded from OpenRouter so the choices reflect current availability.",
        )
    else:
        selected_model = None
        st.info("A model cannot be selected until the current model list loads.")

st.session_state.setdefault("chat_history", [])
heading_column, clear_column = st.columns([5, 1])
with heading_column:
    st.subheader("Your conversation")
with clear_column:
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.chat_history = []
        st.rerun()

for turn in st.session_state.chat_history:
    with st.chat_message("user"):
        st.markdown(turn["user"])
    with st.chat_message("assistant"):
        st.markdown(turn["assistant"])

st.session_state.setdefault("system_prompt", DEFAULT_SYSTEM_PROMPT)
system_prompt = st.text_area(
    "System Prompt",
    height=110,
    help="Set the assistant's role and response style.",
    key="system_prompt",
)

with st.form("prompt_form", clear_on_submit=True):
    user_prompt = st.text_area(
        "User Prompt",
        placeholder="Ask me anything...",
        height=100,
    )
    submitted = st.form_submit_button(
        "Generate Response",
        type="primary",
        disabled=selected_model is None,
        use_container_width=True,
    )

if submitted:
    if not user_prompt.strip():
        st.error("Enter a question before generating a response.")
    elif not system_prompt.strip():
        st.error("Enter a system prompt before generating a response.")
    else:
        api_key = get_config_value("OPENROUTER_API_KEY")
        if not api_key:
            st.error(
                "OPENROUTER_API_KEY is missing. Add your key to the project's .env file."
            )
        elif selected_model is None:
            st.error("Select an available model before generating a response.")
        else:
            client = OpenAI(base_url=OPENROUTER_BASE_URL, api_key=api_key)
            messages = build_messages(
                system_prompt,
                st.session_state.chat_history,
                user_prompt.strip(),
            )
            response_text = ""
            with st.chat_message("user"):
                st.markdown(user_prompt.strip())
            with st.chat_message("assistant"):
                try:
                    if stream_enabled:
                        response_text = st.write_stream(
                            stream_completion(
                                client,
                                selected_model,
                                messages,
                                temperature,
                                int(max_tokens),
                            )
                        )
                    else:
                        completion = client.chat.completions.create(
                            model=selected_model,
                            messages=messages,
                            temperature=temperature,
                            max_tokens=int(max_tokens),
                        )
                        if completion.choices:
                            response_text = (
                                completion.choices[0].message.content or ""
                            )
                        if response_text:
                            st.markdown(response_text)

                    if not response_text:
                        st.error(
                            "The model returned an empty response. Try another "
                            "model or prompt."
                        )
                    else:
                        st.session_state.chat_history.append(
                            {
                                "user": user_prompt.strip(),
                                "assistant": response_text,
                            }
                        )
                except (
                    AuthenticationError,
                    RateLimitError,
                    APIConnectionError,
                    APIStatusError,
                    APIError,
                ) as error:
                    st.error(friendly_api_error(error))
