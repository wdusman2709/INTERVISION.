from .gemini_provider import evaluate
PROVIDERS={"gemini":evaluate}
def get_provider(name="gemini"):
    if name not in PROVIDERS: raise ValueError(f"Unsupported AI provider: {name}")
    return PROVIDERS[name]
