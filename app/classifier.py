import re
import asyncio
from openai import (
    AsyncOpenAI,
    APIError,
    APIConnectionError,
    APITimeoutError,
    RateLimitError,
    AuthenticationError
)
try:
    from app.config import settings
except ImportError:
    try:
        from .config import settings
    except ImportError:
        from config import settings

class SpamClassifier:
    def __init__(self):
        self.api_key = settings.openai_api_key.strip()
        # Detect if it's the default placeholder or empty
        self.is_mock = (
            self.api_key == "your-openai-api-key" 
            or not self.api_key 
            or self.api_key == ""
        )
        
        if not self.is_mock:
            self.client = AsyncOpenAI(api_key=self.api_key, timeout=10.0)
        else:
            self.client = None

    def get_mode_name(self) -> str:
        """Returns the classifier backend name."""
        return "Mock-Fallback (Local Rules)" if self.is_mock else "GPT-4o Mini"

    async def classify(self, message: str) -> str:
        """
        Sends message to GPT-4o Mini for classification, or runs the local mock rules.
        """
        if not message or not message.strip():
            raise ValueError("Message cannot be empty")

        # Mock fallback for demo if API Key is not set
        if self.is_mock:
            await asyncio.sleep(0.15)  # Simulate small network latency
            return self._mock_classify(message)

        system_prompt = (
            "You are a strict structured-message spam classification system.\n\n"
            "Classify the incoming message as either:\n\n"
            "SPAM\n"
            "NOT_SPAM\n\n"
            "Classification Rule:\n\n"
            "Return SPAM ONLY when the message is a raw standalone structured dump containing ALL of these exact fields together with little or no conversational context:\n\n"
            "* Full name:\n"
            "* Phone number:\n"
            "* Confirm Your Postal Code:\n"
            "* conditional_question_2:\n\n"
            "The message should appear like an automatically generated raw form submission or suspicious copied template.\n\n"
            "Return NOT_SPAM if:\n\n"
            "* the message contains greetings, explanations, email-style communication, conversational text, signatures, thank-you messages, or additional human-written context.\n"
            "* only some of the fields are present.\n"
            "* the message is part of a normal conversation or support request.\n\n"
            "Examples:\n\n"
            "SPAM:\n"
            "Full name: Kishore\n"
            "Phone number: 09490948139\n"
            "Confirm Your Postal Code: 500010\n"
            "conditional_question_2: Hyderabad\n\n"
            "NOT_SPAM:\n"
            "Hello Team,\n\n"
            "Please verify the below details.\n\n"
            "Full name: Rahul Sharma\n"
            "Phone number: 9876543210\n"
            "Confirm Your Postal Code: 600028\n"
            "conditional_question_2: Chennai\n\n"
            "Thank you.\n\n"
            "Important:\n\n"
            "* Return ONLY:\n"
            "  SPAM\n"
            "  or\n"
            "  NOT_SPAM\n"
            "* No explanation.\n"
            "* No extra text."
        )

        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message}
                ],
                temperature=0.0,
                max_tokens=10000
            )
            
            result = response.choices[0].message.content.strip().upper()
            
            # Normalize and check results
            if "NOT_SPAM" in result:
                return "NOT_SPAM"
            elif "SPAM" in result:
                return "SPAM"
            else:
                # If LLM returns unexpected text, fallback to checking local heuristic
                return self._mock_classify(message)

        except AuthenticationError as e:
            raise RuntimeError(f"Invalid API Key: Please check your OPENAI_API_KEY in the .env file. Details: {str(e)}")
        except RateLimitError as e:
            raise RuntimeError(f"OpenAI Rate Limit Exceeded. Please try again later. Details: {str(e)}")
        except APITimeoutError as e:
            raise RuntimeError(f"OpenAI API Request Timed Out. Details: {str(e)}")
        except APIConnectionError as e:
            raise RuntimeError(f"Failed to connect to OpenAI API servers. Details: {str(e)}")
        except APIError as e:
            raise RuntimeError(f"OpenAI API error occurred. Details: {str(e)}")
        except Exception as e:
            raise RuntimeError(f"An internal classification error occurred: {str(e)}")

    def _mock_classify(self, message: str) -> str:
        """
        Rule-based classification mimicking the strict structured raw-dump requirement.
        """
        fields = [
            "Full name:",
            "Phone number:",
            "Confirm Your Postal Code:",
            "conditional_question_2:"
        ]
        
        # Rule 1: All four required fields must be present
        if not all(field in message for field in fields):
            return "NOT_SPAM"
            
        # Rule 2: Message must not contain email greetings, signatures, or thank-yous
        lower_msg = message.lower()
        conversational_signals = [
            "hello", "hi ", "dear", "team", "thank", "regards", 
            "sincerely", "please verify", "below details", "here are",
            "best,", "best regards"
        ]
        if any(signal in lower_msg for signal in conversational_signals):
            return "NOT_SPAM"
            
        # Rule 3: Check for extra conversational lines containing alphabetical words
        lines = [line.strip() for line in message.split("\n") if line.strip()]
        non_field_lines_with_text = 0
        for line in lines:
            is_field_line = any(field in line for field in fields)
            if not is_field_line:
                if re.search(r'[a-zA-Z]{3,}', line):
                    non_field_lines_with_text += 1
                    
        if non_field_lines_with_text > 0:
            return "NOT_SPAM"
            
        return "SPAM"
