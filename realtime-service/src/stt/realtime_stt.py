"""
RealtimeSTT Service
Handles real-time speech-to-text with Voice Activity Detection
"""

import os
import logging
import asyncio
import numpy as np
from typing import Callable, Optional
from RealtimeSTT import AudioToTextRecorder
import queue
import threading

logger = logging.getLogger(__name__)


class RealtimeSTTService:
    """Service for real-time speech-to-text transcription"""
    
    def __init__(
        self,
        on_transcription_update: Optional[Callable] = None,
        on_transcription_complete: Optional[Callable] = None,
        on_recording_start: Optional[Callable] = None,
        on_recording_stop: Optional[Callable] = None
    ):
        """
        Initialize RealtimeSTT service
        
        Args:
            on_transcription_update: Callback for partial transcripts
            on_transcription_complete: Callback for final transcripts
            on_recording_start: Callback when recording starts
            on_recording_stop: Callback when recording stops
        """
        self.on_transcription_update = on_transcription_update
        self.on_transcription_complete = on_transcription_complete
        self.on_recording_start = on_recording_start
        self.on_recording_stop = on_recording_stop
        
        # Configuration from environment
        self.model = os.getenv('STT_MODEL', 'tiny.en')
        self.language = os.getenv('STT_LANGUAGE', 'en')
        self.silero_sensitivity = float(os.getenv('VAD_SENSITIVITY', '0.4'))
        self.post_speech_silence = float(os.getenv('POST_SPEECH_SILENCE_MS', '900')) / 1000.0
        
        # Audio queue for feeding frames
        self.audio_queue = queue.Queue()
        self.is_running = False
        self.recorder_thread = None
        
        # Capture the running event loop
        try:
            self.loop = asyncio.get_running_loop()
        except RuntimeError:
            logger.warning("No running event loop found during initialization")
            self.loop = None
        
        logger.info(f"RealtimeSTT initialized with model: {self.model}")
        
        # Initialize recorder
        self._init_recorder()
    
    def _init_recorder(self):
        """Initialize the AudioToTextRecorder"""
        try:
            self.recorder = AudioToTextRecorder(
                model=self.model,
                language=self.language,
                silero_sensitivity=0.01,  # VERY low = detect almost everything
                webrtc_sensitivity=0,  # 0 = disabled
                post_speech_silence_duration=self.post_speech_silence,
                min_length_of_recording=0.3,
                min_gap_between_recordings=0,
                enable_realtime_transcription=True,
                realtime_processing_pause=0.1,
                use_microphone=False,
                on_recording_start=self._handle_recording_start,
                on_recording_stop=self._handle_recording_stop,
                on_realtime_transcription_update=self._handle_transcription_update,
                on_realtime_transcription_stabilized=self._handle_transcription_complete,
            )
            
            logger.info("AudioToTextRecorder initialized successfully")
            logger.info("VAD configured for phone audio (very permissive)")
        
        except Exception as e:
            logger.error(f"Error initializing recorder: {e}", exc_info=True)
            raise
    
    def _handle_recording_start(self):
        """Handle recording start event"""
        logger.debug("Recording started (VAD detected speech)")
        if self.on_recording_start and self.loop:
            try:
                asyncio.run_coroutine_threadsafe(self.on_recording_start(), self.loop)
            except RuntimeError:
                pass  # Loop might be closed during shutdown
    
    def _handle_recording_stop(self):
        """Handle recording stop event"""
        logger.debug("Recording stopped (VAD detected silence)")
        if self.on_recording_stop and self.loop:
            try:
                # Check if it's a coroutine function
                import inspect
                if inspect.iscoroutinefunction(self.on_recording_stop):
                    asyncio.run_coroutine_threadsafe(self.on_recording_stop(), self.loop)
                else:
                    # It's a regular function, just call it
                    self.on_recording_stop()
            except RuntimeError:
                pass
    
    def _handle_transcription_update(self, text: str):
        """Handle partial transcript update"""
        logger.debug(f"Partial transcript: {text}")
        if self.on_transcription_update and self.loop:
            try:
                asyncio.run_coroutine_threadsafe(self.on_transcription_update(text), self.loop)
            except RuntimeError:
                pass
    
    def _handle_transcription_complete(self, text: str):
        """Handle final transcript"""
        logger.info(f"Final transcript: {text}")
        if self.on_transcription_complete and self.loop:
            try:
                asyncio.run_coroutine_threadsafe(self.on_transcription_complete(text), self.loop)
            except RuntimeError:
                pass
    
    def start(self):
        """Start the STT service"""
        if self.is_running:
            logger.warning("STT service already running")
            return
        
        self.is_running = True
        
        # Start recorder in a separate thread
        self.recorder_thread = threading.Thread(target=self._run_recorder, daemon=True)
        self.recorder_thread.start()
        
        logger.info("RealtimeSTT service started")
    
    def _run_recorder(self):
        """Run the recorder (blocking, runs in thread)"""
        try:
            logger.info("Starting recorder loop")
            
            # Start the recorder
            self.recorder.start()
            
            # Keep feeding audio from queue
            while self.is_running:
                try:
                    # Get audio from queue (with timeout)
                    audio_chunk = self.audio_queue.get(timeout=0.1)
                    
                    # Feed to recorder
                    self.recorder.feed_audio(audio_chunk)
                
                except queue.Empty:
                    continue
                except Exception as e:
                    logger.error(f"Error feeding audio: {e}")
        
        except Exception as e:
            logger.error(f"Error in recorder loop: {e}", exc_info=True)
        finally:
            logger.info("Recorder loop stopped")
    
    def feed_audio(self, pcm_data: bytes, sample_rate: int = 16000):
        """
        Feed audio data to the STT engine
        
        Args:
            pcm_data: 16-bit PCM audio data
            sample_rate: Sample rate (should be 16000 for RealtimeSTT)
        """
        try:
            # Convert bytes to numpy array
            audio_array = np.frombuffer(pcm_data, dtype=np.int16)
            
            # Normalize to float32 [-1, 1]
            audio_float = audio_array.astype(np.float32) / 32768.0
            
            # Add to queue
            self.audio_queue.put(audio_float)
        
        except Exception as e:
            logger.error(f"Error feeding audio: {e}")
    
    def stop(self):
        """Stop the STT service"""
        if not self.is_running:
            return
        
        logger.info("Stopping RealtimeSTT service")
        
        self.is_running = False
        
        # Stop recorder
        if self.recorder:
            self.recorder.stop()
        
        # Wait for thread to finish
        if self.recorder_thread:
            self.recorder_thread.join(timeout=2.0)
        
        logger.info("RealtimeSTT service stopped")
    
    def shutdown(self):
        """Shutdown and cleanup"""
        self.stop()
        
        if self.recorder:
            self.recorder.shutdown()
        
        logger.info("RealtimeSTT service shutdown complete")


# Factory function for creating STT service instances
def create_stt_service(
    on_transcription_update: Optional[Callable] = None,
    on_transcription_complete: Optional[Callable] = None,
    on_recording_start: Optional[Callable] = None,
    on_recording_stop: Optional[Callable] = None
) -> RealtimeSTTService:
    """Create and return a new STT service instance"""
    return RealtimeSTTService(
        on_transcription_update=on_transcription_update,
        on_transcription_complete=on_transcription_complete,
        on_recording_start=on_recording_start,
        on_recording_stop=on_recording_stop
    )
