"""
phi3_service.py
Industry-grade Ollama phi3 integration with:
- Streaming support
- Retry logic with exponential backoff
- Context window management
- Token estimation
- Knowledge base injection
- Persona system prompt management
"""

import json
import logging
import time
from typing import Generator, Optional

import requests
from django.conf import settings

logger = logging.getLogger('chatbot')


class Phi3Service:
    """Complete service layer for Ollama phi3:latest model."""

    def __init__(self):
        self.base_url    = settings.OLLAMA_BASE_URL
        self.model       = settings.OLLAMA_MODEL        # 'phi3:latest'
        self.timeout     = settings.OLLAMA_TIMEOUT
        self.max_tokens  = settings.OLLAMA_MAX_TOKENS
        self.temperature = settings.OLLAMA_TEMPERATURE
        self.max_retries = 3

    # ─── Connection ───────────────────────────────────────────────────────────

    def is_available(self) -> bool:
        """Check if Ollama is running and phi3 is available."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=4)
            if resp.status_code == 200:
                models = [m['name'] for m in resp.json().get('models', [])]
                return any('phi3' in m.lower() for m in models)
            return False
        except Exception:
            return False

    def get_model_info(self) -> dict:
        """Get info about the phi3 model."""
        try:
            resp = requests.post(
                f"{self.base_url}/api/show",
                json={"name": self.model},
                timeout=5,
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
        return {}

    def list_models(self) -> list:
        """List all available Ollama models."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=4)
            if resp.status_code == 200:
                return [m['name'] for m in resp.json().get('models', [])]
        except Exception:
            pass
        return []

    # ─── System Prompt ────────────────────────────────────────────────────────

    def build_system_prompt(self, persona: str, session_id=None) -> str:
        """Build system prompt: DB override > settings default + knowledge base."""
        from .models import SystemPromptTemplate, KnowledgeBase

        # Check for admin-defined override
        try:
            override = SystemPromptTemplate.objects.get(persona=persona, is_active=True)
            base_prompt = override.prompt
        except SystemPromptTemplate.DoesNotExist:
            persona_cfg = settings.CHATBOT_PERSONAS.get(persona, settings.CHATBOT_PERSONAS['general'])
            base_prompt = persona_cfg['system']

        # Inject active knowledge base entries
        kb_entries = KnowledgeBase.objects.filter(persona=persona, is_active=True).order_by('-priority')[:5]
        if kb_entries:
            kb_section = "\n\n## Knowledge Base\n" + "\n".join(
                f"### {e.title}\n{e.content}" for e in kb_entries
            )
            base_prompt += kb_section

        return base_prompt

    # ─── Message Formatting ───────────────────────────────────────────────────

    def format_messages(self, session, user_message: str, persona: str) -> list:
        """Format full conversation history for Ollama /api/chat."""
        from .models import Message

        messages = []

        # System prompt
        system_prompt = self.build_system_prompt(persona, session_id=session.id if session else None)
        messages.append({"role": "system", "content": system_prompt})

        # History (last N messages to respect context window)
        if session:
            history = list(
                Message.objects.filter(
                    session=session,
                    is_deleted=False,
                    role__in=['user', 'assistant'],
                ).order_by('-created_at')[:settings.CHATBOT_MAX_HISTORY_MESSAGES]
            )[::-1]
            

            for msg in history:
                messages.append({"role": msg.role, "content": msg.content})

        # Current user message
        messages.append({"role": "user", "content": user_message})
        return messages

    # ─── Chat (non-streaming) ─────────────────────────────────────────────────

    def chat(self, session, user_message: str, persona: str) -> dict:
        """Send a message and get a full response. Returns dict with content + metadata."""
        messages = self.format_messages(session, user_message, persona)

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
                "top_p": 0.9,
                "top_k": 40,
                "repeat_penalty": 1.1,
            },
        }

        start_ms = time.time() * 1000

        for attempt in range(self.max_retries):
            try:
                resp = requests.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                    timeout=self.timeout,
                )
                resp.raise_for_status()
                data = resp.json()
                elapsed = int(time.time() * 1000 - start_ms)

                content = data.get('message', {}).get('content', '').strip()
                eval_count = data.get('eval_count', 0)
                prompt_eval_count = data.get('prompt_eval_count', 0)

                logger.info(f"phi3 response: {elapsed}ms, {eval_count} tokens, persona={persona}")

                return {
                    'content': content,
                    'response_time_ms': elapsed,
                    'prompt_tokens': prompt_eval_count,
                    'completion_tokens': eval_count,
                    'model': self.model,
                    'success': True,
                }

            except requests.exceptions.ConnectionError:
                if attempt == self.max_retries - 1:
                    raise Exception(
                        f"Cannot connect to Ollama at {self.base_url}. "
                        "Please run: ollama serve"
                    )
                time.sleep(2 ** attempt)

            except requests.exceptions.Timeout:
                if attempt == self.max_retries - 1:
                    raise Exception("phi3 model timed out. It may still be loading.")
                time.sleep(2 ** attempt)

            except requests.exceptions.HTTPError as e:
                error_body = e.response.text if e.response else str(e)
                raise Exception(f"Ollama API error: {error_body}")

    # ─── Streaming Chat ───────────────────────────────────────────────────────

    def chat_stream(self, session, user_message: str, persona: str) -> Generator[str, None, None]:
        """Stream phi3 response token by token via Server-Sent Events."""
        messages = self.format_messages(session, user_message, persona)

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
                "top_p": 0.9,
                "top_k": 40,
                "repeat_penalty": 1.1,
            },
        }

        try:
            with requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                stream=True,
                timeout=self.timeout,
            ) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if line:
                        try:
                            chunk = json.loads(line)
                            token = chunk.get('message', {}).get('content', '')
                            if token:
                                yield token
                            if chunk.get('done', False):
                                break
                        except json.JSONDecodeError:
                            continue

        except requests.exceptions.ConnectionError:
            yield "\n\n⚠️ **Connection Error**: Ollama is not running. Please start it with `ollama serve`."
        except requests.exceptions.Timeout:
            yield "\n\n⚠️ **Timeout**: phi3 took too long to respond. The model may still be loading."
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f"\n\n⚠️ **Error**: {str(e)}"

    # ─── Utility ─────────────────────────────────────────────────────────────

    def generate_session_title(self, first_message: str) -> str:
        """Ask phi3 to generate a short title for a new conversation."""
        prompt = (
            f"Generate a very short title (4-6 words max) for a conversation that starts with:\n"
            f'"{first_message[:200]}"\n\n'
            "Return ONLY the title, nothing else. No quotes, no punctuation at the end."
        )
        try:
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "options": {"temperature": 0.5, "num_predict": 30},
            }
            resp = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=20,
            )
            resp.raise_for_status()
            title = resp.json().get('message', {}).get('content', '').strip()
            # Clean up any quotes or extra punctuation
            title = title.strip('"\'').strip()
            return title[:80] if title else "New Conversation"
        except Exception:
            return first_message[:60].strip() or "New Conversation"

    @staticmethod
    def estimate_tokens(text: str) -> int:
        """Rough token estimate: ~4 chars per token."""
        return max(1, len(text) // 4)
