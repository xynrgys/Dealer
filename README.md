# AI Negotiation Agent

An advanced AI-powered vehicle negotiation system that automates dealer calls to obtain Out-The-Door (OTD) quotes without negotiating or committing to purchases.

## 🚀 Features

- **Intelligent Voice Agent**: Uses Google Gemini 2.5 Flash for natural conversation
- **Realistic Voice Synthesis**: ElevenLabs TTS for professional audio output
- **Live Call Management**: Twilio Voice API integration
- **Real-time Monitoring**: Live transcript and call status updates
- **Data Persistence**: Firebase Firestore for conversation logging
- **Premium UI**: Modern glassmorphism design with smooth animations

## 🏗️ System Architecture

### Frontend
- **Technology**: HTML, JavaScript, Tailwind CSS
- **File**: `ai_negotiator_setup.html`
- **Features**: Parameter configuration, live status monitoring, call history

### Backend
- **Technology**: Node.js, Express
- **File**: `server.js`
- **Features**: Twilio webhooks, WebSocket streaming, API orchestration

### Services
1. **Gemini API** (`gemini-service.js`) - LLM processing
2. **ElevenLabs API** (`elevenlabs-service.js`) - Text-to-speech
3. **Twilio API** (`twilio-service.js`) - Call infrastructure
4. **Firebase** (`firebase-config.js`) - Data persistence

## 📋 Prerequisites

- Node.js 18+ installed
- Twilio account with phone number
- Google Cloud account (Gemini API access)
- ElevenLabs API key
- Firebase project

## 🔧 Setup Instructions

### 1. Clone and Install

```bash
cd g:/Github/Dealer
npm install
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Required variables:
- `TWILIO_ACCOUNT_SID` - From Twilio Console
- `TWILIO_AUTH_TOKEN` - From Twilio Console
- `TWILIO_PHONE_NUMBER` - Your Twilio phone number
- `GEMINI_API_KEY` - From Google AI Studio
- `ELEVENLABS_API_KEY` - From ElevenLabs dashboard
- `SERVER_URL` - Your server's public URL (for webhooks)

### 3. Configure Firebase

1. Create a Firebase project at [console.firebase.google.com](https://console.firebase.google.com)
2. Enable Firestore Database
3. Enable Anonymous Authentication
4. Copy your config and update `firebase-config.js`:

```javascript
const firebaseConfig = {
    apiKey: "YOUR_API_KEY",
    authDomain: "YOUR_PROJECT_ID.firebaseapp.com",
    projectId: "YOUR_PROJECT_ID",
    // ... rest of config
};
```

### 4. Update API Keys in Frontend

Update the following files with your API keys:
- `gemini-service.js` - Add your Gemini API key
- `elevenlabs-service.js` - Add your ElevenLabs API key
- `twilio-service.js` - Update backend URL

### 5. Start the Server

```bash
npm start
```

Or for development with auto-reload:

```bash
npm run dev
```

### 6. Access the Control Panel

Open your browser to:
```
http://localhost:3000/ai_negotiator_setup.html
```

## 🎯 Usage

### Configuring a Call

1. **Core Parameters**:
   - Enter target vehicle details
   - Provide buyer's email for quote delivery
   - Enter dealer's phone number

2. **Agent Configuration**:
   - Select TTS voice (Kore, Charon, Rachel, Bella)
   - Customize system prompt if needed

3. **Initiate Call**:
   - Click "Test Configuration" to verify API connections
   - Click "Initiate Call" to start the negotiation

### Monitoring

- **Call Status**: Real-time status updates
- **Live Transcript**: See conversation as it happens
- **System Status**: Check all API connections
- **Recent Calls**: View call history

## 📊 Mutable Frontend Variables

All configurable parameters exposed in the UI:

### Core Negotiation
- `target-vehicle` - Specific car model
- `buyer-email` - Email for quote delivery
- `dealer-phone` - Dealer contact number
- Required scenarios (Cash Rebate, Special APR)

### Agent Configuration
- `tts-voice` - Voice selection for synthesis
- `llm-system-prompt` - AI behavior instructions

### Automatic (Backend)
- `__app_id` - Application instance ID
- `userId` - Firebase user identifier
- `currentCallId` - Unique call session ID

## 🔐 Security Notes

- **Never commit `.env`** to version control
- Keep all API keys secure
- Use HTTPS for production deployments
- Implement proper authentication for production

## 📱 Twilio Webhook Configuration

For production, configure these webhooks in Twilio Console:

- **Voice URL**: `https://your-domain.com/api/twiml/{callId}`
- **Status Callback**: `https://your-domain.com/api/call-status-callback`

## 🐛 Troubleshooting

### Call Not Connecting
- Verify Twilio credentials in `.env`
- Check phone number format (+1XXXXXXXXXX)
- Ensure server URL is publicly accessible

### No AI Responses
- Verify Gemini API key is correct
- Check API quotas in Google Cloud Console
- Review system prompt configuration

### Audio Issues
- Confirm ElevenLabs API key is valid
- Check voice ID mappings in `elevenlabs-service.js`
- Test with different voice options

## 📚 Documentation

- [Twilio Voice API](https://www.twilio.com/docs/voice)
- [Google Gemini API](https://ai.google.dev/docs)
- [ElevenLabs API](https://docs.elevenlabs.io/)
- [Firebase Firestore](https://firebase.google.com/docs/firestore)

## 📄 License

MIT License - see LICENSE file for details

## 🤝 Contributing

Contributions are welcome! Please open an issue or submit a pull request.

## ⚠️ Disclaimer

This tool is for legitimate vehicle purchasing research only. Ensure compliance with all local telemarketing and recording laws. Always inform call participants if recording is enabled.
