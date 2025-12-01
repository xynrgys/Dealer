"""
ElevenLabs Streaming TTS Client
Handles streaming text-to-speech via ElevenLabs WebSocket API
"""

import os
import logging
import json
import base64
import asyncio
import websockets
from typing import AsyncIterator

logger = logging.getLogger(__name__)


class ElevenLabsStreamingTTS:
    """Client for streaming TTS from ElevenLabs"""
    
    def __init__(self):
        self.api_key = os.getenv('ELEVENLABS_API_KEY')
        if not self.api_key:
            raise ValueError("ELEVENLABS_API_KEY not found in environment")
        
        # Configuration
        self.model_id = os.getenv('ELEVENLABS_MODEL', 'eleven_turbo_v2_5')
        self.voice_id = os.getenv('ELEVENLABS_VOICE_ID', 'TX3LPaxmHKxFdv7VOQHJ')  # Kore
        
        # WebSocket URL
        # WebSocket URL - Request 8kHz PCM directly to avoid resampling artifacts
        self.ws_url = f"wss://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}/stream-input?model_id={self.model_id}&output_format=pcm_8000"
        
        logger.info(f"ElevenLabs TTS initialized with model: {self.model_id}, voice: {self.voice_id}")
    
    async def stream_audio(
        self,
        text_chunks: AsyncIterator[str],
        voice_settings: dict = None
    ) -> AsyncIterator[bytes]:
        """
        Stream audio from text chunks
        
        Args:
            text_chunks: Async iterator of text chunks from LLM
            voice_settings: Optional voice configuration
        
        Yields:
            Audio chunks as bytes (PCM format)
        """
        if voice_settings is None:
            voice_settings = {
                "stability": 0.5,
                "similarity_boost": 0.75,
                "use_speaker_boost": True
            }
        
        try:
            async with websockets.connect(
                self.ws_url,
                additional_headers={"xi-api-key": self.api_key}
            ) as websocket:
                
                logger.info("Connected to ElevenLabs WebSocket")
                
                # Send initial configuration
                await websocket.send(json.dumps({
                    "text": " ",
                    "voice_settings": voice_settings,
                    "xi_api_key": self.api_key
                }))
                
                # Create task for sending text (producer)
                send_task = asyncio.create_task(
                    self._send_text_chunks(websocket, text_chunks)
                )
                
                # Consume audio chunks (consumer)
                # We iterate directly because _receive_audio_chunks is an async generator
                try:
                    async for audio_chunk in self._receive_audio_chunks(websocket):
                        yield audio_chunk
                finally:
                    # Ensure send task is cancelled if we stop receiving
                    if not send_task.done():
                        send_task.cancel()
                        try:
                            await send_task
                        except asyncio.CancelledError:
                            pass
                
                # Wait for send task to complete
                await send_task
                
                logger.info("ElevenLabs streaming complete")
        
        except Exception as e:
            logger.error(f"Error in ElevenLabs streaming: {e}", exc_info=True)
            raise
    
    async def _send_text_chunks(
        self,
        websocket,
        text_chunks: AsyncIterator[str]
    ):
        """
        Send text chunks to ElevenLabs with intelligent buffering
        Accumulates tokens into phrases for better prosody
        """
        try:
            buffer = ""
            chunk_count = 0
            
            # Sentence-ending punctuation
            sentence_enders = {'.', '!', '?', '\n'}
            # Phrase-ending punctuation (for mid-sentence pauses)
            phrase_enders = {',', ';', ':', '-'}
            
            async for text_chunk in text_chunks:
                if not text_chunk.strip():
                    continue
                
                buffer += text_chunk
                
                # Check if we should flush the buffer
                should_flush = False
                
                # Flush on sentence end
                if any(buffer.rstrip().endswith(char) for char in sentence_enders):
                    should_flush = True
                
                # Flush on phrase end if buffer is long enough
                elif any(buffer.rstrip().endswith(char) for char in phrase_enders) and len(buffer) > 20:
                    should_flush = True
                
                # Flush if buffer gets too long (prevent delay)
                elif len(buffer) > 100:
                    should_flush = True
                
                if should_flush and buffer.strip():
                    chunk_count += 1
                    logger.debug(f"Sending buffered text chunk {chunk_count}: '{buffer.strip()[:50]}...'")
                    logger.info(f"ElevenLabs TTS Request (Chunk {chunk_count}): {buffer.strip()}")
                    
                    await websocket.send(json.dumps({
                        "text": buffer.strip(),
                        "try_trigger_generation": True
                    }))
                    
                    buffer = ""
            
            # Send any remaining text
            if buffer.strip():
                chunk_count += 1
                logger.debug(f"Sending final buffered chunk {chunk_count}: '{buffer.strip()}'")
                logger.info(f"ElevenLabs TTS Request (Final Chunk {chunk_count}): {buffer.strip()}")
                
                await websocket.send(json.dumps({
                    "text": buffer.strip(),
                    "try_trigger_generation": True
                }))
            
            # Signal end of text
            await websocket.send(json.dumps({"text": ""}))
            logger.info(f"Sent {chunk_count} buffered text chunks to ElevenLabs")
        
        except Exception as e:
            logger.error(f"Error sending text chunks: {e}")
            raise
    
    async def _receive_audio_chunks(self, websocket) -> AsyncIterator[bytes]:
        """Receive audio chunks from ElevenLabs"""
        try:
            chunk_count = 0
            while True:
                response = await websocket.recv()
                data = json.loads(response)
                
                # Check for audio data
                if data.get('audio'):
                    chunk_count += 1
                    # Decode base64 audio
                    audio_bytes = base64.b64decode(data['audio'])
                    logger.debug(f"Received audio chunk {chunk_count}: {len(audio_bytes)} bytes")
                    yield audio_bytes
                
                # Check if streaming is complete
                if data.get('isFinal'):
                    logger.info(f"Received {chunk_count} audio chunks from ElevenLabs")
                    break
        
        except Exception as e:
            logger.error(f"Error receiving audio chunks: {e}")
            raise
    
    async def synthesize_text(
        self,
        text: str,
        voice_settings: dict = None
    ) -> bytes:
        """
        Synthesize complete text to audio (non-streaming)
        
        Args:
            text: Text to synthesize
            voice_settings: Optional voice configuration
        
        Returns:
            Complete audio as bytes
        """
        try:
            # Use REST API for non-streaming synthesis
            import aiohttp
            
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
            
            if voice_settings is None:
                voice_settings = {
                    "stability": 0.5,
                    "similarity_boost": 0.75
                }
            
            payload = {
                "text": text,
                "model_id": self.model_id,
                "voice_settings": voice_settings
            }
            
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": self.api_key
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status == 200:
                        audio_data = await response.read()
                        logger.info(f"Synthesized {len(audio_data)} bytes of audio")
                        return audio_data
                    else:
                        error_text = await response.text()
                        raise Exception(f"ElevenLabs API error: {response.status} - {error_text}")
        
        except Exception as e:
            logger.error(f"Error synthesizing text: {e}")
            raise


# Global instance
_elevenlabs_client = None


def get_elevenlabs_client() -> ElevenLabsStreamingTTS:
    """Get or create the global ElevenLabs client instance"""
    global _elevenlabs_client
    if _elevenlabs_client is None:
        _elevenlabs_client = ElevenLabsStreamingTTS()
    return _elevenlabs_client
