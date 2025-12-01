"""
Twilio Media Stream WebSocket Handler
Handles bidirectional audio streaming with Twilio
"""

from fastapi import WebSocket, WebSocketDisconnect
from typing import Optional
import json
import logging
from src.audio.codec import decode_twilio_audio, encode_twilio_audio
from src.orchestrator.session_manager import SessionManager

logger = logging.getLogger(__name__)


class TwilioMediaStreamHandler:
    """Handles Twilio Media Stream WebSocket connections"""
    
    def __init__(self, call_id: str, session_manager):
        self.call_id = call_id
        self.session_manager = session_manager
        self.websocket: Optional[WebSocket] = None
        self.stream_sid = None
        self.stt_service = None
    
    def set_stt_service(self, stt_service):
        """Set the STT service for this handler"""
        self.stt_service = stt_service
    
    async def handle_connection(self, websocket: WebSocket):
        """Main WebSocket connection handler"""
        logger.info(f"[Twilio] Accepting WebSocket for call: {self.call_id}")
        await websocket.accept()
        self.websocket = websocket
        
        logger.info(f"[Twilio] ✅ WebSocket connected for call: {self.call_id}")
        logger.info(f"[Twilio] Waiting for messages from Twilio...")
        
        message_count = 0
        try:
            while True:
                # Receive message from Twilio
                message = await websocket.receive_text()
                message_count += 1
                data = json.loads(message)
                
                event = data.get('event')
                logger.info(f"[Twilio] Message #{message_count}: event='{event}'")
                
                if event == 'start':
                    await self._handle_start(data)
                elif event == 'media':
                    if message_count % 100 == 0:  # Log every 100th media message
                        logger.debug(f"[Twilio] Received {message_count} media messages")
                    await self._handle_media(data)
                elif event == 'stop':
                    await self._handle_stop(data)
                else:
                    logger.warning(f"[Twilio] Unknown event: {event}")
        
        except WebSocketDisconnect:
            logger.info(f"[Twilio] WebSocket disconnected for call: {self.call_id} (received {message_count} messages)")
        except Exception as e:
            logger.error(f"[Twilio] ❌ Error in WebSocket handler: {e}", exc_info=True)
    
    async def _handle_start(self, data: dict):
        """Handle stream start event"""
        self.stream_sid = data.get('streamSid')
        start_data = data.get('start', {})
        
        logger.info(f"[Twilio] 🎬 Stream started: {self.stream_sid}")
        logger.debug(f"[Twilio] Stream metadata: {start_data}")
        
        # Update session state
        session = self.session_manager.get_session(self.call_id)
        if session:
            session.state = "active"
    
    async def _handle_media(self, data: dict):
        """Handle incoming audio media"""
        media = data.get('media', {})
        payload = media.get('payload')
        
        if not payload:
            return
        
        try:
            # Decode Twilio audio (base64 μ-law → PCM)
            pcm_audio = decode_twilio_audio(payload)
            
            # Resample 8kHz → 16kHz for STT
            from src.audio.codec import resample_audio
            pcm_16k = resample_audio(pcm_audio, 8000, 16000)
            
            # Feed to STT service
            if self.stt_service:
                self.stt_service.feed_audio(pcm_16k, sample_rate=16000)
            else:
                logger.warning("[Twilio] STT service not set, audio not processed")
        
        except Exception as e:
            logger.error(f"[Twilio] Error processing media: {e}")
    
    async def _handle_stop(self, data: dict):
        """Handle stream stop event"""
        logger.info(f"[Twilio] 🛑 Stream stopped: {self.stream_sid}")
        
        # Update session state
        session = self.session_manager.get_session(self.call_id)
        if session:
            session.state = "completed"
    
    async def send_audio(self, pcm_audio: bytes, sample_rate: int = 16000):
        """Send audio back to Twilio"""
        if not self.websocket:
            logger.warning("[Twilio] Cannot send audio: WebSocket not connected")
            return
        
        try:
            # Encode PCM → Twilio format (base64 μ-law at 8kHz)
            payload = encode_twilio_audio(pcm_audio, sample_rate)
            
            # Send media message
            message = {
                "event": "media",
                "streamSid": self.stream_sid,
                "media": {
                    "payload": payload
                }
            }
            
            await self.websocket.send_text(json.dumps(message))
            logger.debug(f"[Twilio] Sent {len(payload)} bytes of audio to Twilio")
        
        except Exception as e:
            logger.error(f"[Twilio] Error sending audio: {e}")
    
    async def clear_audio(self):
        """Clear Twilio's audio buffer (for interrupts)"""
        if not self.websocket:
            return
        
        try:
            message = {
                "event": "clear",
                "streamSid": self.stream_sid
            }
            
            await self.websocket.send_text(json.dumps(message))
            logger.info("[Twilio] Sent clear command to Twilio")
        
        except Exception as e:
            logger.error(f"[Twilio] Error clearing audio: {e}")
