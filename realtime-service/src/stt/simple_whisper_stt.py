"""
Simple Whisper STT Service
Direct Whisper transcription without aggressive VAD filtering
Designed for phone audio from Twilio
"""

import os
import logging
import asyncio
import numpy as np
from typing import Callable, Optional
import queue
import threading
import time
from faster_whisper import WhisperModel

logger = logging.getLogger(__name__)

# Global cache for the model
_GLOBAL_WHISPER_MODEL = None


class SimpleWhisperSTT:
    """Simple STT service using Whisper directly without aggressive VAD"""
    
    def __init__(
        self,
        on_transcription_update: Optional[Callable] = None,
        on_transcription_complete: Optional[Callable] = None,
        on_recording_start: Optional[Callable] = None,
        on_recording_stop: Optional[Callable] = None
    ):
        self.on_transcription_update = on_transcription_update
        self.on_transcription_complete = on_transcription_complete
        self.on_recording_start = on_recording_start
        self.on_recording_stop = on_recording_stop
        
        # Configuration
        self.model_name = os.getenv('STT_MODEL', 'tiny.en')
        self.language = os.getenv('STT_LANGUAGE', 'en')
        self.silence_duration = float(os.getenv('POST_SPEECH_SILENCE_MS', '600')) / 1000.0
        
        # Audio buffer
        self.audio_buffer = []
        self.audio_queue = queue.Queue()
        self.is_running = False
        self.worker_thread = None
        self.last_audio_time = None
        
        # Capture event loop
        try:
            self.loop = asyncio.get_running_loop()
        except RuntimeError:
            self.loop = None
        
        # Load Whisper model
        global _GLOBAL_WHISPER_MODEL
        if _GLOBAL_WHISPER_MODEL is None:
            logger.info(f"Loading Whisper model: {self.model_name}")
            _GLOBAL_WHISPER_MODEL = WhisperModel(self.model_name, device="cpu", compute_type="int8")
            logger.info("Whisper model loaded successfully")
        else:
            logger.info("Using cached Whisper model")
            
        self.model = _GLOBAL_WHISPER_MODEL
    
    def start(self):
        """Start the STT service"""
        if self.is_running:
            return
        
        self.is_running = True
        self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker_thread.start()
        logger.info("Simple Whisper STT started")
    
    def _worker_loop(self):
        """Worker thread that processes audio"""
        try:
            amplitude_samples = []  # Track amplitude for analysis
            
            while self.is_running:
                try:
                    # Get audio from queue
                    audio_chunk = self.audio_queue.get(timeout=0.1)
                    
                    # Check if audio chunk is actually silent (low amplitude)
                    # Phone audio has background noise, so we need a higher threshold
                    audio_amplitude = np.abs(audio_chunk).mean()
                    amplitude_samples.append(audio_amplitude)
                    
                    # Log every 50th sample to avoid spam
                    if len(amplitude_samples) % 50 == 0:
                        recent_avg = np.mean(amplitude_samples[-50:])
                        recent_max = np.max(amplitude_samples[-50:])
                        logger.info(f"📊 Amplitude stats (last 50 packets): avg={recent_avg:.4f}, max={recent_max:.4f}, threshold=0.005")
                    
                    # Threshold: 0.005 is ~25x the noise floor (0.0002)
                    # This should detect speech while ignoring line noise
                    is_silent = audio_amplitude < 0.005
                    
                    if not is_silent:
                        # Only update last_audio_time if there's actual sound
                        self.audio_buffer.extend(audio_chunk)
                        self.last_audio_time = time.time()
                        logger.debug(f"🔊 Speech detected (amplitude: {audio_amplitude:.4f})")
                    else:
                        # Silent audio - still add to buffer but don't update timer
                        # This allows us to capture the full utterance including pauses
                        self.audio_buffer.extend(audio_chunk)
                        logger.debug(f"🔇 Silence (amplitude: {audio_amplitude:.4f})")
                    
                except queue.Empty:
                    pass  # No audio in queue, continue to silence check below
                
                # ALWAYS check for silence after processing audio (or timeout)
                if self.audio_buffer and self.last_audio_time:
                    silence_time = time.time() - self.last_audio_time
                    
                    # Log silence detection
                    if silence_time >= self.silence_duration * 0.8:  # 80% threshold
                        logger.debug(f"Silence detected: {silence_time:.2f}s (threshold: {self.silence_duration}s)")
                    
                    if silence_time >= self.silence_duration:
                        # Process the buffer
                        logger.info(f"🎤 Silence threshold reached ({silence_time:.2f}s), processing {len(self.audio_buffer)/16000:.2f}s of audio")
                        self._process_buffer()
                        self.audio_buffer = []
                        self.last_audio_time = None
                    
        except Exception as e:
            logger.error(f"Error in worker loop: {e}", exc_info=True)
    
    def _process_buffer(self):
        """Process accumulated audio buffer"""
        try:
            if len(self.audio_buffer) < 4800:  # Less than 0.3s at 16kHz
                logger.debug("Buffer too short, skipping")
                return
            
            # Convert to numpy array
            audio_array = np.array(self.audio_buffer, dtype=np.float32)
            
            # Transcribe with Whisper
            logger.debug(f"Transcribing {len(audio_array)/16000:.2f}s of audio")
            
            segments, info = self.model.transcribe(
                audio_array,
                language=self.language,
                vad_filter=False,  # DISABLE VAD!
                beam_size=1,  # Faster
                best_of=1,  # Faster
            )
            
            # Collect text
            text = " ".join([segment.text for segment in segments]).strip()
            
            logger.info(f"Transcription result: '{text}'")
            
            # Call callback
            if text and self.on_transcription_complete and self.loop:
                try:
                    asyncio.run_coroutine_threadsafe(
                        self.on_transcription_complete(text),
                        self.loop
                    )
                except RuntimeError:
                    pass
            
        except Exception as e:
            logger.error(f"Error processing buffer: {e}", exc_info=True)
    
    def feed_audio(self, pcm_data: bytes, sample_rate: int = 16000):
        """Feed audio data to the STT engine"""
        try:
            # Convert bytes to numpy array
            audio_array = np.frombuffer(pcm_data, dtype=np.int16)
            
            # Normalize to float32 [-1, 1]
            audio_float = audio_array.astype(np.float32) / 32768.0
            
            # Add to queue
            self.audio_queue.put(audio_float.tolist())
            
        except Exception as e:
            logger.error(f"Error feeding audio: {e}")
    
    def stop(self):
        """Stop the STT service"""
        if not self.is_running:
            return
        
        logger.info("Stopping Simple Whisper STT")
        self.is_running = False
        
        # Process any remaining audio
        if self.audio_buffer:
            self._process_buffer()
        
        if self.worker_thread:
            self.worker_thread.join(timeout=2.0)
        
        logger.info("Simple Whisper STT stopped")


def preload_model():
    """Preload the Whisper model into memory"""
    global _GLOBAL_WHISPER_MODEL
    if _GLOBAL_WHISPER_MODEL is None:
        model_name = os.getenv('STT_MODEL', 'tiny.en')
        logger.info(f"Preloading Whisper model: {model_name}")
        _GLOBAL_WHISPER_MODEL = WhisperModel(model_name, device="cpu", compute_type="int8")
        logger.info("Whisper model preloaded successfully")


def create_stt_service(
    on_transcription_update: Optional[Callable] = None,
    on_transcription_complete: Optional[Callable] = None,
    on_recording_start: Optional[Callable] = None,
    on_recording_stop: Optional[Callable] = None
) -> SimpleWhisperSTT:
    """Create and return a new STT service instance"""
    return SimpleWhisperSTT(
        on_transcription_update=on_transcription_update,
        on_transcription_complete=on_transcription_complete,
        on_recording_start=on_recording_start,
        on_recording_stop=on_recording_stop
    )
