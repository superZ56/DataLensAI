"""Wrapper asynchrone du LLM Groq avec selection automatique du modele, sortie JSON contrainte et retries."""
import asyncio
import json
import re
from typing import Any

from tenacity import retry, retry_if_not_exception_type, stop_after_attempt, wait_exponential

from config import settings
from core.logging import log
from core.model_switcher import invalidate_cache, resolve_model

_GUARD = "Réponds UNIQUEMENT par un objet JSON valide, sans texte autour."
# Rate-limit Groq (TPM) : on ne lance qu'un seul appel LLM a la fois pour eviter
# les 429. Le semaphore est partage par tous les agents du pipeline.
_LLM_MUTEX = asyncio.Semaphore(1)


def _rate_aware_wait(state) -> float:
    """Attend le delai suggere par l'API (429) sinon backoff exponentiel."""
    exc = state.outcome.exception() if state.outcome else None
    msg = str(exc) or ""
    m = re.search(r"try again in ([0-9.]+)s", msg)
    if m:
        return float(m.group(1)) + 1.0
    return min(2 ** state.attempt_number, 20)


def extract_json(text: str) -> Any | None:
    """Extrait le premier objet JSON valide d'un texte (supporte markdown)."""
    if not text:
        return None
    if "```" in text:
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    debut = text.find("{")
    fin = text.rfind("}") + 1
    if debut == -1 or fin == 0:
        return None
    try:
        return json.loads(text[debut:fin])
    except json.JSONDecodeError:
        return None


class LLMError(RuntimeError):
    """Erreur d'appel au LLM apres epuisement des retries."""


class DailyLimitError(LLMError):
    """Quota journalier Groq atteint : pas de retry, ca ne reviendra pas avant demain."""


class ModelNotFoundError(LLMError):
    """Le modele n existe plus chez le fournisseur : pas de retry, il faut en changer."""


class LLMClient:
    """Client unique vers Groq, reutilise par tous les agents."""

    def __init__(self) -> None:
        from groq import AsyncGroq
        if not settings.has_api_key:
            raise RuntimeError("GROQ_API_KEY manquante dans ai-service/.env")
        self._client = AsyncGroq(api_key=settings.groq_api_key)
        # Resolu paresseusement au premier appel pour ne pas bloquer l import du module
        self._model: str | None = None

    def _messages(self, system: str, user: str, history: list | None) -> list[dict]:
        messages = [{"role": "system", "content": system}]
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": user})
        return messages

    @retry(
        stop=stop_after_attempt(settings.llm.max_retries),
        wait=_rate_aware_wait,
        retry=retry_if_not_exception_type((DailyLimitError, ModelNotFoundError)),
        reraise=True,
    )
    async def _chat(
        self,
        model: str,
        messages: list[dict],
        json_mode: bool,
        max_tokens: int,
        temperature: float,
    ) -> str:
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "timeout": settings.llm.timeout,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        # Les gpt-oss raisonnent avant de repondre : sans cette limite, la
        # reflexion cachee mange le budget max_tokens et tronque le JSON.
        if model.startswith("openai/gpt-oss"):
            kwargs["reasoning_effort"] = settings.llm.reasoning_effort
        try:
            response = await self._client.chat.completions.create(**kwargs)
        except Exception as e:
            # Quota journalier atteint : inutile de retenter, ca ne revient pas.
            if "per day (TPD)" in str(e):
                log.error(f"LLM quota journalier atteint: {e}")
                raise DailyLimitError(str(e)) from e
            # Modele retire par le fournisseur : retryer ne servira a rien.
            if "model_not_found" in str(e):
                raise ModelNotFoundError(str(e)) from e
            raise
        content = response.choices[0].message.content or ""
        if json_mode:
            # response_format json_object ne garantit pas l'absence de fioritures
            content = content.replace("```json", "").replace("```", "").strip()
        return content

    async def chat(self, system: str, user: str, history: list | None = None, *, max_tokens: int | None = None, temperature: float | None = None) -> str:
        """Reponse texte libre du LLM."""
        model = self._model
        if model is None:
            model = self._model = await resolve_model()
        async with _LLM_MUTEX:
            try:
                return await self._chat(
                    model,
                    self._messages(system, user, history),
                    json_mode=False,
                    max_tokens=max_tokens or settings.llm.max_tokens,
                    temperature=temperature if temperature is not None else settings.llm.temperature,
                )
            except DailyLimitError:
                raise
            except ModelNotFoundError as e:
                # Purge du choix : le prochain appel re-sondera un modele sain.
                invalidate_cache()
                self._model = None
                log.error(f"LLM modele indisponible, re-selection au prochain appel: {e}")
                raise LLMError(str(e)) from e
            except Exception as e:
                log.error(f"LLM chat: {e}")
                raise LLMError(str(e)) from e

    async def chat_json(self, system: str, user: str, history: list | None = None, *, max_tokens: int | None = None, temperature: float | None = None) -> dict:
        """Reponse JSON contrainte du LLM, retournee en dict."""
        user = f"{user}\n\n{_GUARD}"
        content = await self.chat(system, user, history, max_tokens=max_tokens or settings.llm.max_tokens, temperature=temperature if temperature is not None else settings.llm.temperature)
        data = extract_json(content)
        if data is None:
            log.warning("Reponse LLM sans JSON valide, tentative de reparation")
            data = self._repair_json(content)
        if not isinstance(data, dict):
            raise LLMError("Le LLM n a pas retourne d objet JSON.")
        return data

    def _repair_json(self, text: str) -> Any | None:
        """Repare les JSON courants casses: guillemets, virgules, chaines non quotees."""
        if not text:
            return None
        t = text.strip()
        t = re.sub(r",\s*([}\]])", r"\1", t)  # virgules finales
        t = re.sub(r"'", '"', t)  # guillemets simples
        t = re.sub(r"([{,])\s*([A-Za-z_][A-Za-z0-9_]*)\s*:", r'\1"\2":', t)  # cles non quotees
        try:
            return json.loads(t)
        except json.JSONDecodeError:
            return None


# Instance unique partagee par tout le moteur
llm = LLMClient()
