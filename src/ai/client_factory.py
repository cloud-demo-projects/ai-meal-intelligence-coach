import os
from ai.azure_openai_client import AzureOpenAIClient

class AIClientFactory:

    _client = None

    @classmethod
    def get_client(cls):

        if cls._client is None:

            provider = os.environ.get("AI_PROVIDER", "azure")

            if provider == "azure":
                cls._client = AzureOpenAIClient()

            else:
                raise ValueError("Unsupported AI provider")

        return cls._client