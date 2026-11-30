class ProviderError(Exception):
    """Any failure of an external speech/LLM provider. Callers fall back."""
