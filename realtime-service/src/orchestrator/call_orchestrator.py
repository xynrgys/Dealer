"""
Call Orchestrator
Manages the real-time pipeline: STT → Gemini → TTS → Twilio
"""

import os
import asyncio
import logging
import time
from enum import Enum
from typing import Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class CallState(Enum):
    """Call state machine states"""
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"
    INTERRUPTED = "interrupted"
    COMPLETED = "completed"


class CallOrchestrator:
    """Orchestrates the real-time conversation pipeline for a single call"""
    
    def __init__(self, call_id: str, config: dict):
        self.call_id = call_id
        self.config = config
        self.state = CallState.IDLE
        self.conversation_history = []
        self.current_playback_task: Optional[asyncio.Task] = None
        self.created_at = datetime.now()
        
        # Debouncing - prevent rapid API calls
        self.last_api_call = None
        self.min_call_interval = float(os.getenv('MIN_API_CALL_INTERVAL', '1.5'))  # seconds
        
        # Response cache for common phrases
        self.response_cache = {
            'hello': 'Hi! How can I help you today?',
            'hi': 'Hello! What can I do for you?',
            'hey': 'Hey there! How can I assist you?',
            'thanks': "You're welcome!",
            'thank you': "You're very welcome!",
            'bye': 'Goodbye! Have a great day!',
            'goodbye': 'Goodbye! Take care!',
        }
        
        # Components (will be injected)
        self.twilio_handler = None
        self.gemini_client = None
        self.tts_client = None
        
        # Metrics
        self.metrics = {
            'total_turns': 0,
            'gemini_calls': 0,
            'tts_calls': 0,
            'interrupts': 0,
            'cached_responses': 0,
            'debounced_calls': 0
        }
        
        logger.info(f"Call orchestrator created for {call_id}")
    
    def set_components(self, twilio_handler, gemini_client, tts_client):
        """Inject dependencies"""
        self.twilio_handler = twilio_handler
        self.gemini_client = gemini_client
        self.tts_client = tts_client
    
    async def handle_speech_start(self):
        """
        Handle speech start event from STT (VAD)
        Triggers interruption of current playback
        """
        logger.info("Speech detected, triggering interrupt")
        await self.handle_interrupt()
    
    async def handle_transcript_partial(self, text: str):
        """
        Handle partial transcript from STT
        Could trigger early response for very long utterances
        """
        logger.debug(f"Partial transcript: {text}")
        
        # For now, we'll wait for final transcripts
        # In production, could trigger response if text > threshold
        if len(text) > 100:
            logger.info("Long partial detected, could trigger early response")
    
    async def handle_transcript_final(self, text: str):
        """
        Handle final transcript from STT
        Triggers the LLM → TTS → Twilio pipeline
        """
        logger.info(f"Final transcript: {text}")
        
        # Skip empty or very short transcripts (likely noise)
        if not text or not text.strip():
            logger.debug("Skipping empty transcript")
            return
        
        # Skip very short utterances (< 3 characters, likely noise)
        if len(text.strip()) < 3:
            logger.debug(f"Skipping short transcript: '{text}' (length: {len(text.strip())})")
            return
        
        # Debouncing: Prevent rapid-fire API calls
        current_time = time.time()
        if self.last_api_call and (current_time - self.last_api_call) < self.min_call_interval:
            elapsed = current_time - self.last_api_call
            logger.info(f"⏱️ Debouncing: Skipping API call (only {elapsed:.2f}s since last call, min: {self.min_call_interval}s)")
            self.metrics['debounced_calls'] += 1
            return
        
        # Check cache for common phrases
        text_lower = text.strip().lower()
        if text_lower in self.response_cache:
            logger.info(f"💾 Cache hit for: '{text}' -> Using cached response")
            self.metrics['cached_responses'] += 1
            
            # Use cached response directly
            cached_response = self.response_cache[text_lower]
            await self._speak_text(cached_response)
            
            # Add to history
            self.conversation_history.append({
                'role': 'user',
                'text': text,
                'timestamp': datetime.now().isoformat()
            })
            self.conversation_history.append({
                'role': 'assistant',
                'text': cached_response,
                'timestamp': datetime.now().isoformat(),
                'cached': True
            })
            return
        
        # Add to conversation history
        self.conversation_history.append({
            'role': 'user',
            'text': text,
            'timestamp': datetime.now().isoformat()
        })
        
        self.metrics['total_turns'] += 1
        
        # Update last API call timestamp
        self.last_api_call = current_time
        
        # Trigger response generation
        await self.generate_and_speak_response(text)
    
    async def generate_and_speak_response(self, user_input: str):
        """
        Main pipeline: Gemini streaming → ElevenLabs streaming → Twilio
        """
        try:
            # Update state
            self.state = CallState.PROCESSING
            
            # Get system prompt from config
            system_prompt = self.config.get(
                'system_prompt',
                'You are a helpful AI assistant on a phone call. Keep responses brief and conversational.'
            )
            
            logger.info("Starting Gemini → TTS → Twilio pipeline")
            
            # Stream from Gemini
            text_stream = self.gemini_client.stream_response(
                user_input=user_input,
                system_prompt=system_prompt,
                conversation_history=self.conversation_history[:-1]  # Exclude current turn
            )
            
            self.metrics['gemini_calls'] += 1
            
            # Stream to ElevenLabs
            audio_stream = self.tts_client.stream_audio(text_stream)
            
            self.metrics['tts_calls'] += 1
            
            # Update state
            self.state = CallState.SPEAKING
            
            # Collect full response text for history
            full_response = ""
            
            # Play audio chunks to Twilio
            chunk_count = 0
            async for audio_chunk in audio_stream:
                # Check for interruption
                if self.state == CallState.INTERRUPTED:
                    logger.info("Playback interrupted")
                    break
                
                # Send to Twilio
                await self.twilio_handler.send_audio(audio_chunk, sample_rate=8000)
                chunk_count += 1
            
            logger.info(f"Played {chunk_count} audio chunks to Twilio")
            
            # Add AI response to history
            # Note: In production, we'd collect the text as it streams
            self.conversation_history.append({
                'role': 'assistant',
                'text': full_response or "[Audio response]",
                'timestamp': datetime.now().isoformat()
            })
            
            # Return to listening
            self.state = CallState.LISTENING
        
        except Exception as e:
            logger.error(f"Error in response pipeline: {e}", exc_info=True)
            self.state = CallState.LISTENING
    
    async def _speak_text(self, text: str):
        """
        Speak text directly without calling Gemini (for cached responses)
        """
        try:
            self.state = CallState.SPEAKING
            
            # Create async generator from single text
            async def text_generator():
                yield text
            
            # Stream to ElevenLabs
            audio_stream = self.tts_client.stream_audio(text_generator())
            self.metrics['tts_calls'] += 1
            
            # Play audio chunks to Twilio
            chunk_count = 0
            async for audio_chunk in audio_stream:
                if self.state == CallState.INTERRUPTED:
                    logger.info("Cached response interrupted")
                    break
                
                await self.twilio_handler.send_audio(audio_chunk, sample_rate=8000)
                chunk_count += 1
            
            logger.info(f"Played {chunk_count} cached audio chunks")
            self.state = CallState.LISTENING
            
        except Exception as e:
            logger.error(f"Error speaking cached text: {e}", exc_info=True)
            self.state = CallState.LISTENING
    
    async def handle_interrupt(self):
        """
        Handle caller interruption
        Stops current playback and clears Twilio buffer
        """
        logger.info("Handling interrupt")
        
        self.state = CallState.INTERRUPTED
        self.metrics['interrupts'] += 1
        
        # Cancel current playback task if exists
        if self.current_playback_task and not self.current_playback_task.done():
            self.current_playback_task.cancel()
        
        # Clear Twilio audio buffer
        await self.twilio_handler.clear_audio()
        
        # Return to listening
        self.state = CallState.LISTENING
    
    def get_metrics(self) -> dict:
        """Get call metrics"""
        duration = (datetime.now() - self.created_at).total_seconds()
        
        return {
            **self.metrics,
            'duration_seconds': duration,
            'state': self.state.value,
            'conversation_turns': len(self.conversation_history)
        }
    
    async def cleanup(self):
        """Cleanup resources"""
        logger.info(f"Cleaning up call orchestrator for {self.call_id}")
        
        self.state = CallState.COMPLETED
        
        # Cancel any pending tasks
        if self.current_playback_task and not self.current_playback_task.done():
            self.current_playback_task.cancel()
