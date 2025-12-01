# Real-time Voice Bot Service

Python FastAPI service for handling real-time voice conversations using Twilio Media Streams, RealtimeSTT, Gemini AI, and ElevenLabs TTS.

## Architecture

```
Caller → Twilio → WebSocket → RealtimeSTT → Gemini (streaming) → ElevenLabs (streaming) → Twilio → Caller
```

## Quick Start

### 1. Install Dependencies

```bash
cd realtime-service
pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` and fill in your API keys:

```bash
cp .env.example .env
```

Required variables:
- `GEMINI_API_KEY` - Your Google Gemini API key
- `ELEVENLABS_API_KEY` - Your ElevenLabs API key

### 3. Run the Service

```bash
python main.py
```

The service will start on `http://localhost:8000`

## API Endpoints

### WebSocket
- `WS /ws/twilio/media/{call_id}` - Twilio Media Stream endpoint

### REST API
- `GET /` - Health check
- `GET /health` - Detailed health status
- `POST /api/calls/initiate` - Initialize a new call session
- `GET /twiml/connect/{call_id}` - Get TwiML for Twilio
- `GET /api/calls/{call_id}/status` - Get call status
- `GET /api/metrics/{call_id}` - Get call metrics

## Project Structure

```
realtime-service/
├── main.py                    # FastAPI application
├── requirements.txt           # Python dependencies
├── .env.example              # Environment template
├── src/
│   ├── websocket/
│   │   └── twilio_handler.py  # Twilio WebSocket handler
│   ├── audio/
│   │   └── codec.py           # Audio encoding/decoding
│   ├── stt/
│   │   └── realtime_stt.py    # Speech-to-text (TODO)
│   ├── llm/
│   │   └── gemini_stream.py   # Gemini streaming (TODO)
│   ├── tts/
│   │   └── elevenlabs_stream.py # TTS streaming (TODO)
│   ├── orchestrator/
│   │   └── session_manager.py # Call session management
│   └── monitoring/
│       └── metrics.py         # Metrics collection (TODO)
└── tests/
    └── test_pipeline.py       # Integration tests (TODO)
```

## Development Status

### ✅ Completed
- FastAPI application setup
- WebSocket endpoint for Twilio
- Audio codec (μ-law ↔ PCM)
- Session management
- TwiML generation
- Basic logging

### 🚧 In Progress
- RealtimeSTT integration
- Gemini streaming client
- ElevenLabs streaming TTS
- Call orchestration
- Metrics collection

### 📋 TODO
- Jitter buffer
- VAD (Voice Activity Detection)
- Interrupt handling
- Load testing
- Docker deployment

## Integration with Next.js App

The Next.js app should call this service when initiating calls:

```typescript
// In Next.js: app/src/app/api/initiate-call/route.ts
const pythonServiceUrl = 'http://localhost:8000';
const response = await fetch(`${pythonServiceUrl}/api/calls/initiate`, {
  method: 'POST',
  body: JSON.stringify({
    call_id: callId,
    config: { system_prompt, tts_voice }
  })
});

const { twiml_url } = await response.json();

// Then use twiml_url with Twilio
```

## Testing

Run tests:
```bash
pytest tests/
```

## Monitoring

View active calls:
```bash
curl http://localhost:8000/health
```

Get call metrics:
```bash
curl http://localhost:8000/api/metrics/{call_id}
```
