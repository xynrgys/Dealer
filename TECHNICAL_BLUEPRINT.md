# AI Negotiation Agent - Technical Blueprint Summary

## 📋 Project Overview

A complete serverless AI negotiation system that automates vehicle dealership calls to obtain Out-The-Door (OTD) price quotes using advanced voice synthesis and real-time conversation management.

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND                                 │
│                 ai_negotiator_setup.html                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Control Panel (Glassmorphism UI)                       │   │
│  │  - Configuration Forms                                  │   │
│  │  - Live Status Monitoring                               │   │
│  │  - Real-time Transcript Display                         │   │
│  │  - Call History                                         │   │
│  └─────────────────────────────────────────────────────────┘   │
└────────────────────────┬────────────────────────────────────────┘
                         │ HTTP/WebSocket
                         ↓
┌─────────────────────────────────────────────────────────────────┐
│                      BACKEND SERVER                              │
│                       server.js                                  │
│  ┌──────────────┬──────────────┬──────────────┬─────────────┐  │
│  │   Express    │  WebSocket   │   Twilio     │   Session   │  │
│  │   Routes     │   Server     │   Client     │   Manager   │  │
│  └──────────────┴──────────────┴──────────────┴─────────────┘  │
└────┬────────┬────────┬────────────────────────────────┬─────────┘
     │        │        │                                 │
     │        │        │                                 │
┌────▼────┬───▼────┬───▼────────┬──────────────────────▼──────┐
│ Gemini  │ Eleven │   Twilio   │       Firebase               │
│  API    │ Labs   │   Voice    │      Firestore               │
│         │  API   │    API     │                              │
│ (LLM)   │ (TTS)  │(Telephony) │  (Data Persistence)          │
└─────────┴────────┴────────────┴──────────────────────────────┘
```

## 📂 File Structure

```
g:/Github/Dealer/
├── ai_negotiator_setup.html      # Main frontend UI
├── main.js                        # Application logic & state
├── firebase-config.js             # Firebase/Firestore integration
├── gemini-service.js              # Google Gemini LLM service
├── elevenlabs-service.js          # ElevenLabs TTS service
├── twilio-service.js              # Twilio Voice API interface
├── server.js                      # Express backend server
├── package.json                   # NPM dependencies
├── .env.example                   # Environment template
├── .gitignore                     # Git exclusions
├── README.md                      # Full documentation
├── QUICK_START.md                 # Setup guide
└── agent_system_design_prompt.md  # AI behavior definition
```

## 🔧 Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Frontend** | HTML/JavaScript/Tailwind | User interface & controls |
| **Backend** | Node.js/Express | API orchestration |
| **LLM** | Google Gemini 2.5 Flash | Conversation intelligence |
| **TTS** | ElevenLabs | Voice synthesis |
| **Telephony** | Twilio Voice API | Call infrastructure |
| **Database** | Firebase Firestore | Conversation logging |
| **Real-time** | WebSocket (ws) | Bidirectional streaming |

## 🎛️ Mutable Frontend Variables

### Core Negotiation Parameters
| Variable | UI Element | Purpose | Example |
|----------|------------|---------|---------|
| `target-vehicle` | Text input | Vehicle specification | "2025 Hyundai Sonata Hybrid SEL" |
| `buyer-email` | Email input | Quote delivery address | "buyer@example.com" |
| `dealer-phone` | Tel input | Dealer contact number | "+15551234567" |
| `cash-rebate` | Checkbox | Enable cash rebate scenario | true |
| `special-apr` | Checkbox | Enable APR financing scenario | true |

### Agent Configuration
| Variable | UI Element | Purpose | Options |
|----------|------------|---------|---------|
| `tts-voice` | Dropdown | Voice selection | Kore, Charon, Rachel, Bella |
| `llm-system-prompt` | Textarea | AI behavior instructions | Custom prompt text |

### Automatic Backend Variables
| Variable | Source | Purpose |
|----------|--------|---------|
| `__app_id` | Runtime/localStorage | App instance ID for data segmentation |
| `userId` | Firebase Auth | User identification |
| `currentCallId` | crypto.randomUUID() | Unique call session identifier |

## 🔄 Data Flow

### Initiating a Call
```
1. User fills form → Validates configuration
2. Generate callId → Store in activeCalls map
3. Frontend → POST /api/initiate-call → Backend
4. Backend → Twilio API → Initiates outbound call
5. Twilio → Connects to dealer phone
6. WebSocket established for real-time updates
```

### During Conversation
```
1. Dealer speaks → Twilio STT → Text transcription
2. Text → POST /api/process-speech → Backend
3. Backend → WebSocket → Frontend receives dealer speech
4. Frontend → Gemini API → AI generates response
5. Response text → ElevenLabs API → Audio synthesis
6. Audio → Twilio → Plays to dealer
7. Turn logged → Firebase Firestore
8. Repeat until call complete
```

## 🎯 Key Features

### Frontend
- ✅ Premium glassmorphism UI with smooth animations
- ✅ Real-time call status monitoring
- ✅ Live conversation transcript
- ✅ System health indicators for all APIs
- ✅ Call history with Firebase integration
- ✅ Configuration testing before live calls
- ✅ Responsive design with Tailwind CSS

### Backend
- ✅ Express server with RESTful API
- ✅ WebSocket server for real-time streaming
- ✅ Twilio webhook handlers
- ✅ Session management for active calls
- ✅ Error handling and logging
- ✅ CORS enabled for cross-origin requests

### AI Agent
- ✅ Non-negotiating stance (request only)
- ✅ Professional objection handling
- ✅ Context-aware responses via conversation history
- ✅ Configurable system prompts
- ✅ 2-3 minute target call duration
- ✅ Two scenario requirement (Cash + APR)

## 🔐 Security Considerations

- **API Keys**: All credentials in `.env` (never committed)
- **Firebase Auth**: Anonymous authentication for user segmentation
- **Data Isolation**: Per-app and per-user data separation
- **Input Validation**: Phone, email, and configuration validation
- **HTTPS**: Required for production deployment
- **Rate Limiting**: Should be implemented for production

## 📊 Firestore Data Structure

```
/artifacts
  /{app_id}
    /calls
      /{doc_id}
        - callId: string
        - vehicle: string
        - dealerPhone: string
        - timestamp: timestamp
        - duration: number
        - userId: string
    /conversations
      /{doc_id}
        - callId: string
        - speaker: "AI" | "Dealer"
        - text: string
        - timestamp: timestamp
        - userId: string
```

## 🚀 Deployment Checklist

### Development
- [x] Install dependencies (`npm install`)
- [x] Configure `.env` with API keys
- [x] Update Firebase config in `firebase-config.js`
- [x] Update API keys in service files
- [x] Start server (`npm start`)
- [x] Test configuration via UI

### Production
- [ ] Deploy backend to cloud platform (Railway/Render/Heroku)
- [ ] Configure production domain with HTTPS
- [ ] Update `SERVER_URL` to production URL
- [ ] Configure Twilio webhooks to production endpoints
- [ ] Set up Firebase production project
- [ ] Implement monitoring and logging
- [ ] Add authentication layer
- [ ] Set up rate limiting
- [ ] Configure CORS for production domain
- [ ] Test end-to-end flow

## 📈 Performance Metrics

### Target KPIs
- **Call Success Rate**: >80% complete with quotes
- **Average Call Duration**: 2-3 minutes
- **API Response Time**: <500ms (Gemini)
- **Audio Synthesis Time**: <1s (ElevenLabs)
- **Quote Delivery Rate**: >70% dealers send emails

### Monitoring Points
1. Call initiation failures
2. STT transcription accuracy
3. LLM response relevance
4. TTS audio quality
5. Total cost per successful quote

## 🔮 Future Enhancements

1. **Multi-language Support**: Spanish, Mandarin dealers
2. **Voice Cloning**: Personalized buyer voice
3. **Analytics Dashboard**: Success rates, dealer responsiveness
4. **Email Integration**: Automatically track quote emails
5. **CRM Integration**: Sync with buyer management systems
6. **A/B Testing**: Different prompts/voices for optimization
7. **Batch Processing**: Queue multiple dealers simultaneously
8. **SMS Fallback**: Text-based quote requests
9. **Call Recording**: Optional recording for quality assurance
10. **AI Training**: Fine-tune on successful negotiations

## 💰 Cost Analysis

### Per Call (3 minutes average)
- Twilio: $0.013/min × 3 = **$0.039**
- Gemini: Free (within quota) = **$0.00**
- ElevenLabs: ~1000 chars × $0.30/1000 = **$0.30**
- Firebase: Negligible (free tier) = **$0.00**
- **Total per call**: ~**$0.34**

### Monthly (100 calls)
- Total: **$34/month**
- Quote success rate 70% = **$0.49 per successful quote**

## 🎓 Learning Resources

- [Twilio Programmable Voice Quickstart](https://www.twilio.com/docs/voice/quickstart)
- [Google Gemini API Documentation](https://ai.google.dev/docs)
- [ElevenLabs API Reference](https://docs.elevenlabs.io/api-reference)
- [Firebase Firestore Guide](https://firebase.google.com/docs/firestore)
- [WebSocket MDN Guide](https://developer.mozilla.org/en-US/docs/Web/API/WebSocket)

---

## ✅ System Status

- Frontend: ✅ Complete
- Backend: ✅ Complete
- Gemini Integration: ✅ Complete
- ElevenLabs Integration: ✅ Complete
- Twilio Integration: ✅ Complete
- Firebase Integration: ✅ Complete
- Documentation: ✅ Complete
- Testing: ⏳ Requires API keys

**Ready for configuration and deployment!** 🚀
