"""Create LangChain chat model from environment (Ollama or OpenAI)."""
import os
import logging

logger = logging.getLogger(__name__)


def get_chat_model():
    provider = os.getenv('LLM_PROVIDER', 'ollama').lower()
    temperature = float(os.getenv('LLM_TEMPERATURE', os.getenv('OPENAI_TEMPERATURE', '0.3')))

    if provider == 'ollama':
        from langchain_community.chat_models import ChatOllama

        model = os.getenv('OLLAMA_MODEL', 'qwen2.5:3b')
        base_url = os.getenv('OLLAMA_BASE_URL', 'http://host.docker.internal:11434')
        logger.info(f"Using Ollama model={model} base_url={base_url}")
        return ChatOllama(
            model=model,
            base_url=base_url,
            temperature=temperature,
        )

    from langchain_community.chat_models import ChatOpenAI
    from config import OPENAI_API_KEY, OPENAI_MODEL

    logger.info(f"Using OpenAI model={OPENAI_MODEL}")
    return ChatOpenAI(
        api_key=OPENAI_API_KEY,
        model=OPENAI_MODEL,
        temperature=temperature,
    )


def get_model_name_for_cost() -> str:
    provider = os.getenv('LLM_PROVIDER', 'ollama').lower()
    if provider == 'ollama':
        return os.getenv('OLLAMA_MODEL', 'qwen2.5:3b')
    from config import OPENAI_MODEL
    return OPENAI_MODEL
