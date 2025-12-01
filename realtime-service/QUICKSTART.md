# Real-time Voice Bot Service - Quick Start

## Installation

```bash
cd realtime-service

# Install Python dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Edit .env with your API keys
```

## Environment Setup

Edit `.env` and add your API keys:

```env
GEMINI_API_KEY=your_gemini_api_key_here
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here
```

## Run the Service

```bash
python main.py
```

The service will start on `http://localhost:8000`

## Test the Pipeline

### 1. Check Health
```bash
curl http://localhost:8000/health
```

### 2. Test Gemini Streaming
```bash
curl -X POST http://localhost:8000/api/test/gemini \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello, how are you?"}'
```

### 3. Test ElevenLabs TTS
```bash
curl -X POST http://localhost:8000/api/test/tts \
  -H "Content-Type: application/json" \
  -d '{"text": "This is a test of text to speech."}'
```

## Full Pipeline Test

To test the complete pipeline with a real Twilio call:

1. **Update Next.js app** to use the Python service
2. **Configure Twilio** webhook to point to your service
3. **Make a test call** and speak into the phone

The flow will be:
```
Your voice → Twilio → WebSocket → RealtimeSTT → Gemini → ElevenLabs → Twilio → You hear AI response
```

## Troubleshooting

### Port Already in Use
```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9
```

### RealtimeSTT Model Download
On first run, RealtimeSTT will download the Whisper model. This may take a few minutes.

### Audio Issues
- Ensure sample rate is 16kHz for STT
- Check that audio codec is working (μ-law ↔ PCM)
- Verify Twilio is sending audio frames

## Next Steps

1. Test each component individually
2. Test the full pipeline with a real call
3. Monitor latency metrics
4. Tune VAD sensitivity for your use case
5. Adjust text buffering for optimal TTS quality
