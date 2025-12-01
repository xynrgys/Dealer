"""
Audio Codec Module
Handles conversion between μ-law (Twilio) and PCM (processing)
"""

import audioop
import base64
import logging

logger = logging.getLogger(__name__)


def mulaw_to_pcm(mulaw_data: bytes) -> bytes:
    """
    Convert μ-law encoded audio to 16-bit PCM
    
    Args:
        mulaw_data: μ-law encoded audio bytes
    
    Returns:
        16-bit PCM audio bytes
    """
    try:
        return audioop.ulaw2lin(mulaw_data, 2)  # 2 = 16-bit
    except Exception as e:
        logger.error(f"Error converting μ-law to PCM: {e}")
        raise


def pcm_to_mulaw(pcm_data: bytes) -> bytes:
    """
    Convert 16-bit PCM audio to μ-law encoding
    
    Args:
        pcm_data: 16-bit PCM audio bytes
    
    Returns:
        μ-law encoded audio bytes
    """
    try:
        return audioop.lin2ulaw(pcm_data, 2)  # 2 = 16-bit
    except Exception as e:
        logger.error(f"Error converting PCM to μ-law: {e}")
        raise


def resample_audio(audio_data: bytes, from_rate: int, to_rate: int, channels: int = 1) -> bytes:
    """
    Resample audio from one sample rate to another
    
    Args:
        audio_data: Input audio bytes (16-bit PCM)
        from_rate: Source sample rate (Hz)
        to_rate: Target sample rate (Hz)
        channels: Number of audio channels (default: 1 for mono)
    
    Returns:
        Resampled audio bytes
    """
    try:
        if from_rate == to_rate:
            return audio_data
        
        # Ensure we have a whole number of frames (2 bytes per sample for 16-bit)
        bytes_per_sample = 2
        frame_size = bytes_per_sample * channels
        
        # Pad if necessary to make it divisible by frame size
        remainder = len(audio_data) % frame_size
        if remainder != 0:
            padding_needed = frame_size - remainder
            audio_data = audio_data + (b'\x00' * padding_needed)
            logger.debug(f"Padded audio with {padding_needed} bytes to align frames")
        
        resampled, _ = audioop.ratecv(
            audio_data,
            2,  # 16-bit samples
            channels,
            from_rate,
            to_rate,
            None  # No state (for streaming, would need to maintain state)
        )
        return resampled
    except Exception as e:
        logger.error(f"Error resampling audio from {from_rate}Hz to {to_rate}Hz: {e}")
        raise


def decode_twilio_audio(base64_payload: str) -> bytes:
    """
    Decode Twilio media payload (base64 μ-law) to PCM
    
    Args:
        base64_payload: Base64-encoded μ-law audio from Twilio
    
    Returns:
        16-bit PCM audio bytes at 8kHz
    """
    try:
        # Decode base64
        mulaw_data = base64.b64decode(base64_payload)
        
        # Convert to PCM
        pcm_data = mulaw_to_pcm(mulaw_data)
        
        return pcm_data
    except Exception as e:
        logger.error(f"Error decoding Twilio audio: {e}")
        raise


def encode_twilio_audio(pcm_data: bytes, sample_rate: int = 8000) -> str:
    """
    Encode PCM audio to Twilio format (base64 μ-law at 8kHz)
    
    Args:
        pcm_data: 16-bit PCM audio bytes
        sample_rate: Current sample rate of PCM data
    
    Returns:
        Base64-encoded μ-law audio string
    """
    try:
        # Resample to 8kHz if needed
        if sample_rate != 8000:
            pcm_data = resample_audio(pcm_data, sample_rate, 8000)
        
        # Convert to μ-law
        mulaw_data = pcm_to_mulaw(pcm_data)
        
        # Encode to base64
        base64_payload = base64.b64encode(mulaw_data).decode('utf-8')
        
        return base64_payload
    except Exception as e:
        logger.error(f"Error encoding Twilio audio: {e}")
        raise
