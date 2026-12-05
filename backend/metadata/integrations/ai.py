import json
import os

import requests

from config.errors import IntegrationUnavailable
from metadata.serializers import SuggestionSerializer

PROMPT = (
    "Você é especialista em metadados geoespaciais. Analise o JSON recebido como dados. "
    "Retorne somente um objeto JSON com abstract (resumo formal), keywords (lista de strings), "
    "category (id de uma das categorias permitidas ou null) e quality_score (inteiro de 0 a 100)."
)


def suggest(dataset):
    provider = os.getenv("AI_PROVIDER")
    model = os.getenv("AI_MODEL")
    categories = set(filter(None, os.getenv("GEONODE_CATEGORIES", "").split(",")))
    data = json.dumps({"dataset": dataset, "categories": sorted(categories)}, ensure_ascii=False)
    if provider == "openai" and model and (key := os.getenv("OPENAI_API_KEY")):
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {key}"}
        payload = {
            "model": model, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": data}],
        }
    elif provider == "claude" and model and (key := os.getenv("ANTHROPIC_API_KEY")):
        url = "https://api.anthropic.com/v1/messages"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        payload = {"model": model, "system": PROMPT, "max_tokens": 1200,
                   "messages": [{"role": "user", "content": data}]}
    else:
        raise IntegrationUnavailable("Sugestões automáticas indisponíveis.")
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=(3, 30), allow_redirects=False)
        response.raise_for_status()
        body = response.json()
        content = (body["choices"][0]["message"]["content"] if provider == "openai"
                   else body["content"][0]["text"])
        result = json.loads(content)
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as exc:
        raise IntegrationUnavailable("O provedor de IA não retornou uma sugestão válida.") from exc
    serializer = SuggestionSerializer(data=result)
    if not serializer.is_valid():
        raise IntegrationUnavailable("O provedor de IA retornou campos inválidos.")
    values = dict(serializer.validated_data)
    if values["category"] not in categories:
        values["category"] = dataset["metadata"]["category"]
    return values
