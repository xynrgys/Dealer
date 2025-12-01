"""
Gemini Streaming Client
Handles streaming text generation from Google Gemini AI
"""

import os
import logging
from typing import AsyncIterator, List, Dict
import google.generativeai as genai

logger = logging.getLogger(__name__)


class GeminiStreamingClient:
    """Client for streaming responses from Gemini AI"""
    
    def __init__(self):
        self.api_key = os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in environment")
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        
        # Model configuration
        self.model_name = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
        self.max_tokens = int(os.getenv('GEMINI_MAX_TOKENS', '150'))
        self.temperature = float(os.getenv('GEMINI_TEMPERATURE', '0.7'))
        
        # Initialize model
        self.model = genai.GenerativeModel(
            model_name=self.model_name,
            generation_config={
                'temperature': self.temperature,
                'max_output_tokens': self.max_tokens,
                'top_p': 0.95,
                'top_k': 40,
            }
        )
        
        logger.info(f"Gemini client initialized with model: {self.model_name}")
    
    async def stream_response(
        self,
        user_input: str,
        system_prompt: str,
        conversation_history: List[Dict] = None
    ) -> AsyncIterator[str]:
        """
        Stream text chunks from Gemini
        
        Args:
            user_input: The user's message
            system_prompt: System instructions for the AI
            conversation_history: Previous conversation turns
        
        Yields:
            Text chunks as they are generated
        """
        try:
            # Build conversation context
            messages = []
            
            if conversation_history:
                for turn in conversation_history:
                    messages.append({
                        'role': turn.get('role', 'user'),
                        'parts': [turn.get('text', '')]
                    })
            
            # Add current user input
            messages.append({
                'role': 'user',
                'parts': [user_input]
            })
            
            # Create prompt with system instruction
            full_prompt = f"{system_prompt}\n\nConversation:\n"
            for msg in messages:
                role = "User" if msg['role'] == 'user' else "Assistant"
                full_prompt += f"{role}: {msg['parts'][0]}\n"
            full_prompt += "Assistant:"
            
            # Log user input
            logger.info(f"Gemini Request: {user_input}")
            logger.debug(f"Sending prompt to Gemini (length: {len(full_prompt)})")
            
            # Stream response
            try:
                response = await self.model.generate_content_async(
                    full_prompt,
                    stream=True
                )
                
                chunk_count = 0
                full_response_text = ""
                
                async for chunk in response:
                    if chunk.text:
                        chunk_count += 1
                        full_response_text += chunk.text
                        logger.debug(f"Received chunk {chunk_count}: {len(chunk.text)} chars")
                        yield chunk.text
                
                if chunk_count == 0:
                    logger.warning("Gemini returned empty response stream. Using fallback.")
                    yield "I apologize, but I'm having trouble processing that request right now. Could you please repeat it?"
                else:
                    logger.info(f"Gemini Response: {full_response_text}")
                    logger.info(f"Gemini streaming complete: {chunk_count} chunks")

            except StopAsyncIteration:
                logger.warning("Gemini stream ended prematurely (StopAsyncIteration). Using fallback.")
                yield "I apologize, I lost my train of thought. Could you say that again?"
            except Exception as e:
                logger.error(f"Error iterating Gemini response: {e}")
                # If we haven't yielded anything yet, yield a fallback
                if 'chunk_count' not in locals() or chunk_count == 0:
                    yield "I'm experiencing a technical glitch. Please give me a moment."
        
        except Exception as e:
            logger.error(f"Error in Gemini streaming: {e}", exc_info=True)
            # Ensure we always yield something so the pipeline doesn't break
            yield "System error. Please check the logs."
    
    async def generate_quick_response(
        self,
        user_input: str,
        system_prompt: str = "You are a helpful assistant."
    ) -> str:
        """
        Generate a complete response (non-streaming) for testing
        
        Args:
            user_input: The user's message
            system_prompt: System instructions
        
        Returns:
            Complete generated text
        """
        try:
            prompt = f"{system_prompt}\n\nUser: {user_input}\nAssistant:"
            
            response = await self.model.generate_content_async(prompt)
            
            return response.text
        
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise


# Global instance
_gemini_client = None


def get_gemini_client() -> GeminiStreamingClient:
    """Get or create the global Gemini client instance"""
    global _gemini_client
    if _gemini_client is None:
        _gemini_client = GeminiStreamingClient()
    return _gemini_client
