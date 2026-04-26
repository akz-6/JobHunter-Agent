import time
import requests
import json
from openai import OpenAI
from JobHunterAgent.config.settings import settings
from JobHunterAgent.memory.llm_cache import llm_cache

class LMClient:
    def __init__(self):
        self.base_url = settings.LM_STUDIO_URL
        if not self.base_url.endswith("/v1") and not self.base_url.endswith("/v1/"):
            self.base_url = f"{self.base_url.rstrip('/')}/v1"
            
        self.timeout = settings.LM_STUDIO_TIMEOUT
        self.max_retries = settings.LM_STUDIO_MAX_RETRIES
        self.client = None
        self._detect_and_init()

    def _detect_and_init(self):
        """Auto-detects if LM Studio is running and initializes the client."""
        try:
            # Endpoint fixed to /v1/models
            response = requests.get(f"{self.base_url}/models", timeout=5)
            if response.status_code == 200:
                print(f"[LM Client] Detected LM Studio at {self.base_url}")
                self.client = OpenAI(base_url=self.base_url, api_key="lm-studio")
            else:
                print(f"[LM Client] LM Studio returned {response.status_code}. Using manual initialization.")
                self.client = OpenAI(base_url=self.base_url, api_key="lm-studio")
        except requests.exceptions.RequestException as e:
            print(f"[LM Client] LM Studio not detected at {self.base_url}: {e}")
            print("[LM Client] Will attempt connection during first call.")
            self.client = OpenAI(base_url=self.base_url, api_key="lm-studio")

    def _extract_content(self, completion) -> str:
        """Safely returns message content or None."""
        try:
            if hasattr(completion, "choices") and len(completion.choices) > 0:
                content = completion.choices[0].message.content
                if settings.DEBUG:
                    print(f"[LM Client] DEBUG Raw response (first 500 chars): {str(content)[:500]}")
                return content
            return None
        except (AttributeError, IndexError, KeyError) as e:
            print(f"[LM Client] Error extracting content: {e}")
            return None

    def call_llm(self, messages, model=None, temperature=0.7, json_mode=False):
        """Calls the LLM with automatic caching and exponential retry logic."""
        model = model or settings.MODEL_NAME
        retry_delay = settings.LM_STUDIO_RETRY_DELAY
        
        # Check cache first
        prompt_str = json.dumps(messages, sort_keys=True)
        cached = llm_cache.get_cached_response(prompt_str)
        if cached:
            if settings.DEBUG:
                print("[LM Client] Cache hit!")
            return cached

        for attempt in range(self.max_retries):
            try:
                # R1 FIX: LM Studio may reject 'json_object'. Use 'text' and parse manually.
                response_format = {"type": "text"}
                
                # OpenAI client uses /v1/chat/completions internally when given base_url with /v1
                completion = self.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    timeout=self.timeout,
                    response_format=response_format
                )
                
                response_content = self._extract_content(completion)
                
                if response_content is not None:
                    # Cache the response
                    llm_cache.cache_response(prompt_str, response_content)
                    
                    if json_mode:
                        try:
                            # Attempt manual parse if json_mode requested
                            clean_content = response_content.strip()
                            if "```json" in clean_content:
                                clean_content = clean_content.split("```json")[1].split("```")[0].strip()
                            elif "```" in clean_content:
                                clean_content = clean_content.split("```")[1].split("```")[0].strip()
                            
                            parsed = json.loads(clean_content)
                            print("[LM Client] Successfully parsed structured JSON.")
                            return parsed
                        except json.JSONDecodeError:
                            print("[LM Client] Failed to parse JSON. Returning raw text.")
                            return {"raw": response_content}
                    
                    return response_content
                else:
                    raise Exception("Malformed response from LM Studio: content is None")

            except Exception as e:
                print(f"[LM Client] Attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    sleep_time = retry_delay * (2 ** attempt)
                    print(f"[LM Client] Retrying in {sleep_time}s...")
                    time.sleep(sleep_time)
                else:
                    print(f"[LM Client] Max retries reached for LM Studio: {e}")
                    return None

lm_client = LMClient()
