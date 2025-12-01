"""
Real-time Voice Bot Service - Main Application
FastAPI server for handling Twilio Media Streams and orchestrating
the real-time audio pipeline: STT → Gemini → TTS
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
import uvicorn
import os
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Real-time Voice Bot Service",
    description="Streaming audio pipeline for AI-powered phone calls",
    version="1.0.0"
)

# CORS middleware for Next.js integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        os.getenv("NEXTJS_URL", "http://localhost:3000")
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global session manager (will be implemented)
from src.orchestrator.session_manager import SessionManager
session_manager = SessionManager()

# Preload STT model on startup
from src.stt.simple_whisper_stt import preload_model

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Preloading STT model...")
    preload_model()
    logger.info("STT model preloaded")


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "Real-time Voice Bot",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "active_calls": session_manager.get_active_call_count(),
        "services": {
            "gemini": bool(os.getenv("GEMINI_API_KEY")),
            "elevenlabs": bool(os.getenv("ELEVENLABS_API_KEY")),
        }
    }


@app.websocket("/ws/twilio/media/{call_id}")
async def twilio_media_stream(websocket: WebSocket, call_id: str):
    """
    WebSocket endpoint for Twilio Media Streams
    Receives audio from Twilio, processes through pipeline, sends audio back
    """
    logger.info(f"[WebSocket] ===== NEW CONNECTION ATTEMPT =====")
    logger.info(f"[WebSocket] Call ID: {call_id}")
    logger.info(f"[WebSocket] Client: {websocket.client}")
    
    try:
        # Note: WebSocket will be accepted by TwilioMediaStreamHandler
        
        from src.websocket.twilio_handler import TwilioMediaStreamHandler
        from src.stt.simple_whisper_stt import create_stt_service
        from src.llm.gemini_stream import get_gemini_client
        from src.tts.elevenlabs_stream import get_elevenlabs_client
        
        # Get or create session
        logger.info(f"[WebSocket] Looking for session: {call_id}")
        session = session_manager.get_session(call_id)
        if not session:
            logger.warning(f"[WebSocket] No session found for {call_id}, creating one")
            session = await session_manager.create_session(call_id, {})
        logger.info(f"[WebSocket] Session retrieved/created")
        
        # Get orchestrator
        orchestrator = session.orchestrator
        logger.info(f"[WebSocket] Orchestrator ready")
        
        # Create STT service with callbacks to orchestrator
        logger.info(f"[WebSocket] Creating STT service...")
        stt_service = create_stt_service(
            on_transcription_update=orchestrator.handle_transcript_partial,
            on_transcription_complete=orchestrator.handle_transcript_final,
            on_recording_start=orchestrator.handle_speech_start,
            on_recording_stop=lambda: logger.info(f"[{call_id}] 🔇 Caller stopped speaking")
        )
        logger.info(f"[WebSocket] STT service created")
        
        # Start STT service
        logger.info(f"[WebSocket] Starting STT service...")
        stt_service.start()
        logger.info(f"[WebSocket] ✅ STT service started")
        
        # Create Twilio handler
        logger.info(f"[WebSocket] Creating Twilio handler...")
        handler = TwilioMediaStreamHandler(call_id, session_manager)
        handler.set_stt_service(stt_service)
        logger.info(f"[WebSocket] Twilio handler created")
        
        # Inject components into orchestrator
        logger.info(f"[WebSocket] Injecting components into orchestrator...")
        orchestrator.set_components(
            twilio_handler=handler,
            gemini_client=get_gemini_client(),
            tts_client=get_elevenlabs_client()
        )
        logger.info(f"[WebSocket] ✅ All components ready")
        
        # Handle WebSocket connection (this will accept the websocket)
        logger.info(f"[WebSocket] Starting message handler loop...")
        await handler.handle_connection(websocket)
        logger.info(f"[WebSocket] Message handler loop completed")
    
    except WebSocketDisconnect as e:
        logger.info(f"[WebSocket] ⚠️ WebSocket disconnected for call: {call_id}")
        logger.info(f"[WebSocket] Disconnect code: {e.code if hasattr(e, 'code') else 'N/A'}")
    except Exception as e:
        logger.error(f"[WebSocket] ❌ ERROR in WebSocket handler for call {call_id}: {e}", exc_info=True)
    finally:
        logger.info(f"[WebSocket] Cleaning up call: {call_id}")
        # Cleanup
        if 'stt_service' in locals():
            logger.info(f"[WebSocket] Stopping STT service...")
            stt_service.stop()
        logger.info(f"[WebSocket] Removing session...")
        await session_manager.remove_session(call_id)
        logger.info(f"[WebSocket] ===== CONNECTION CLOSED =====")


@app.post("/api/calls/initiate")
async def initiate_call(request: dict):
    """
    Initialize a new call session
    Called by Next.js app before Twilio connects
    """
    call_id = request.get("call_id")
    config = request.get("config", {})
    
    logger.info(f"Initiating call session: {call_id}")
    
    # Create session
    session = await session_manager.create_session(call_id, config)
    
    # Return TwiML URL for Twilio
    base_url = os.getenv("BASE_URL", "http://localhost:8000")
    twiml_url = f"{base_url}/twiml/connect/{call_id}"
    
    return {
        "success": True,
        "call_id": call_id,
        "twiml_url": twiml_url,
        "websocket_url": f"wss://{base_url.replace('http://', '').replace('https://', '')}/ws/twilio/media/{call_id}"
    }


@app.post("/twiml/connect/{call_id}")
async def get_twiml(call_id: str):
    """
    Generate TwiML to connect Twilio call to our WebSocket
    """
    logger.info(f"[TwiML] Generating TwiML for call: {call_id}")
    
    base_url = os.getenv("BASE_URL", "http://localhost:8000")
    ws_url = f"wss://{base_url.replace('http://', '').replace('https://', '')}/ws/twilio/media/{call_id}"
    
    logger.info(f"[TwiML] BASE_URL: {base_url}")
    logger.info(f"[TwiML] WebSocket URL: {ws_url}")
    
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>Connecting you to our AI assistant. Please wait.</Say>
    <Connect>
        <Stream url="{ws_url}">
            <Parameter name="callId" value="{call_id}" />
        </Stream>
    </Connect>
</Response>"""
    
    logger.info(f"[TwiML] Returning TwiML response")
    return Response(content=twiml, media_type="application/xml")


@app.get("/api/calls/{call_id}/status")
async def get_call_status(call_id: str):
    """Get real-time status of a call"""
    session = session_manager.get_session(call_id)
    
    if not session:
        return {"error": "Call not found"}, 404
    
    return {
        "call_id": call_id,
        "state": session.state.value,
        "duration": session.get_duration(),
        "transcript_count": len(session.conversation_history)
    }


@app.get("/api/metrics/{call_id}")
async def get_call_metrics(call_id: str):
    """Get latency metrics for a call"""
    session = session_manager.get_session(call_id)
    
    if not session:
        return {"error": "Call not found"}, 404
    
    return {
        "call_id": call_id,
        "metrics": session.get_metrics()
    }


if __name__ == "__main__":
    host = os.getenv("SERVICE_HOST", "0.0.0.0")
    port = int(os.getenv("SERVICE_PORT", 8000))
    
    logger.info(f"Starting Real-time Voice Bot Service on {host}:{port}")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,  # Enable auto-reload during development
        reload_excludes=["venv", "__pycache__", "*.pyc", "*.log"],
        log_level=os.getenv("LOG_LEVEL", "info").lower()
    )
