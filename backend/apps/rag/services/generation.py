import os
import requests
import logging
import re
import time
from django.conf import settings

logger = logging.getLogger(__name__)

class GenerationService:
    def __init__(self):
        self.openai_api_key = os.environ.get("OPENAI_API_KEY", "mock-key")
        self.local_llm_url = os.environ.get("LOCAL_LLM_URL", "http://localhost:1234/v1")
        self.use_local = bool(self.local_llm_url)

    def generate_answer(self, query: str, context: list) -> dict:
        """
        Builds the prompt from the semantic context and queries the LLM.
        """
        logger.info("[Step 4] Building prompt for LLM generation.")

        # Clean duplicates from context
        seen = set()
        clean_context = []
        for c in context:
            if c['document'] not in seen:
                seen.add(c['document'])
                clean_context.append(c)
        if clean_context:
            book_title = clean_context[0]['metadata'].get('title', 'Unknown Book')
            context_text = "\n\n".join([f"Source: {c['metadata'].get('title')} - {c['document']}" for c in clean_context])
            
            system_prompt = f"""You are an intelligent book summarization assistant.

Book Title: {book_title}

Context:
{context_text}

Task:
Generate a concise and accurate summary of the book.

Instructions:
- Use ONLY the provided context
- Write 3–4 clear sentences
- Start with a direct overview of the story
- Mention main character(s) and central theme
- Keep it simple and readable
- Do NOT add information not present in context
- Do NOT ask questions

Output:
A clean, well-structured summary."""
        else:
            context_text = ""
            system_prompt = (
                "You are an intelligent book assistant.\n"
                "You should answer the user's question using your general intelligence. "
                "Answer clearly and directly in 2-4 sentences."
            )

        user_prompt = f"Question:\n{query}"
        logger.info(f"[Step 4] Final Prompt sent to LLM: \nSystem: {system_prompt}\nUser: {user_prompt[:200]}...")

        answer = self.query_llm(system_prompt, user_prompt)

        # Format citations to max 2 items, properly structured as dictionaries for frontend
        citations = [
            {
                "title": f"{c['metadata'].get('title', 'Unknown Book')} / Excerpt",
                "snippet": c['document'][:150] + "..."
            }
            for c in clean_context[:2]
        ]

        return {
            "answer": answer,
            "citations": citations,
            "confidence_score": 0.89 if "not available" not in answer else 0.0
        }

    def query_llm(self, system_prompt: str, user_prompt: str) -> str:
        """
        LLM call chain: LM Studio (local) -> OpenRouter -> Gemini -> graceful error.
        """
        # 1. Try LM Studio (local)
        try:
            logger.info("[Step 4] Querying LM Studio at http://localhost:1234/v1/chat/completions")
            payload = {
                "model": "gpt-3.5-turbo",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0.5
            }
            resp = requests.post(
                "http://localhost:1234/v1/chat/completions",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=5
            )
            resp.raise_for_status()
            logger.info("[Step 5] Received response from LM Studio")
            return resp.json()['choices'][0]['message']['content']
        except requests.exceptions.RequestException:
            logger.warning("[Step 4] LM Studio failed. Falling back to OpenRouter...")

        # 2. Try OpenRouter (cloud, OpenAI-compatible, free tier)
        try:
            openrouter_key = os.environ.get("OPENROUTER_API_KEY", "")
            if not openrouter_key:
                raise requests.exceptions.RequestException("OPENROUTER_API_KEY is missing")
            logger.info(f"[Step 4] Using OpenRouter key: {openrouter_key[:12]}...")
            or_payload = {
                "model": "meta-llama/llama-3.3-8b-instruct:free",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0.5
            }
            or_headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {openrouter_key}",
                "HTTP-Referer": "http://localhost:3000",
                "X-Title": "AuraDocs Book Intelligence"
            }
            logger.info("[Step 4] Querying OpenRouter API...")
            resp = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                json=or_payload,
                headers=or_headers,
                timeout=30
            )
            logger.info(f"[Step 5] OpenRouter status: {resp.status_code} - {resp.text[:300]}")
            resp.raise_for_status()
            return resp.json()['choices'][0]['message']['content']
        except requests.exceptions.RequestException as or_err:
            logger.error(f"[Step 5 Error] OpenRouter failed: {or_err}")

        # 3. Try Gemini as last resort
        try:
            gemini_key = os.environ.get("GEMINI_API_KEY", "")
            if not gemini_key:
                raise requests.exceptions.RequestException("GEMINI_API_KEY is missing")
            logger.info(f"[Step 4] Using Gemini key: {gemini_key[:10]}...")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
            gemini_payload = {
                "contents": [{
                    "parts": [{"text": f"System:\n{system_prompt}\n\nUser:\n{user_prompt}"}]
                }]
            }
            logger.info("[Step 4] Querying Gemini API...")
            resp = requests.post(url, json=gemini_payload, headers={"Content-Type": "application/json"}, timeout=15)
            logger.info(f"[Step 5] Gemini status: {resp.status_code} - {resp.text[:200]}")
            resp.raise_for_status()
            data = resp.json()
            return data['candidates'][0]['content']['parts'][0]['text']
        except requests.exceptions.RequestException as gemini_err:
            logger.error(f"[Step 5 Error] Gemini failed: {gemini_err}")

        logger.warning("[Fallback] Returning rule-based summary because all LLM providers failed.")
        return self._rule_based_summary(system_prompt, user_prompt)

    def query_openrouter(self, prompt: str, temperature: float = 0.7) -> str:
        """
        OpenRouter-only call used by AI Insight actions.
        Raises an exception on failure so callers can return proper API errors.
        """
        openrouter_key = os.environ.get("OPENROUTER_API_KEY", "")
        if not openrouter_key:
            raise ValueError("OPENROUTER_API_KEY is missing")

        model = os.environ.get("OPENROUTER_MODEL", "google/gemma-3-27b-it:free")

        payload = {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": temperature
        }
        headers = {
            "Authorization": f"Bearer {openrouter_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:3000",
            "X-Title": "AuraDocs Book Intelligence"
        }

        logger.info(f"[Insight] Sending OpenRouter prompt with model: {model}")
        logger.info(f"PROMPT: {prompt[:1500]}")
        data = None
        last_error = None
        for attempt in range(3):
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=20
            )
            if response.status_code == 429 and attempt < 2:
                wait_s = 1.5 * (attempt + 1)
                logger.warning(f"[Insight] OpenRouter rate-limited. Retrying in {wait_s:.1f}s.")
                time.sleep(wait_s)
                continue
            if response.status_code >= 400:
                last_error = f"OpenRouter error {response.status_code}: {response.text[:500]}"
                break
            data = response.json()
            break

        if data is None:
            raise ValueError(last_error or "OpenRouter request failed without response payload")

        if "choices" not in data or not data["choices"]:
            raise ValueError(f"Invalid OpenRouter response: {data}")

        result = data["choices"][0]["message"]["content"]
        logger.info(f"LLM RESPONSE: {result[:1000]}")
        return result

    def _rule_based_summary(self, system_prompt: str, user_prompt: str) -> str:
        """
        Safe fallback when all model providers fail.
        Produces a short readable summary from prompt context.
        """
        merged_prompt = f"{system_prompt}\n\n{user_prompt}"
        title_match = re.search(r"Book(?: Title)?:\s*(.+)", merged_prompt, re.IGNORECASE)
        context_match = re.search(r"Context:\s*(.+?)(?:\n\s*(Task:|Rules:|Instructions:|Output:|Summary:|Question:)|$)", merged_prompt, re.IGNORECASE | re.DOTALL)

        book_title = title_match.group(1).strip() if title_match else "This book"
        context = context_match.group(1).strip() if context_match else ""

        # Remove noisy retrieval prefixes and crawler noise before sentence extraction.
        clean_context = re.sub(r"Source:\s*[^-]+-\s*", "", context, flags=re.IGNORECASE)
        clean_context = re.sub(r"\b(Title:\s*|Author:\s*)", "", clean_context, flags=re.IGNORECASE)
        clean_context = clean_context.replace("Deep description could not be fully expanded by selenium.", "")
        clean_context = re.sub(r"\s+", " ", clean_context).strip()
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean_context) if s.strip()]

        if not sentences:
            return f"{book_title} is presented as a notable work with meaningful ideas and themes. The available context is limited, but the title suggests a focused narrative with clear takeaways."

        if len(sentences) >= 4:
            return " ".join(sentences[:4])
        if len(sentences) == 3:
            return " ".join(sentences)
        if len(sentences) == 2:
            return f"{sentences[0]} {sentences[1]} Together, these details highlight the core ideas and overall direction of the book."
        return f"{sentences[0]} This book centers on the key ideas introduced in the context and presents them in a focused narrative."
