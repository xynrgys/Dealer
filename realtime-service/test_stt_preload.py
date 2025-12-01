
import sys
import os
import logging

# Add src to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    logger.info("Testing import...")
    from src.stt.simple_whisper_stt import preload_model, SimpleWhisperSTT
    
    logger.info("Testing preload_model()...")
    preload_model()
    
    logger.info("Testing SimpleWhisperSTT instantiation...")
    stt = SimpleWhisperSTT()
    
    logger.info("✅ Test passed!")
    
except Exception as e:
    logger.error(f"❌ Test failed: {e}", exc_info=True)
