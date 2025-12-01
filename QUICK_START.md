# Quick Start Guide - AI Negotiation Agent

## ⚡ 5-Minute Setup

### Step 1: Install Dependencies
```bash
npm install
```

### Step 2: Get Your API Keys

1. **Twilio** (Free trial available)
   - Sign up at [twilio.com/try-twilio](https://www.twilio.com/try-twilio)
   - Get Account SID, Auth Token from Console
   - Purchase a phone number (or use trial number)

2. **Google Gemini** (Free tier available)
   - Visit [makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey)
   - Create API key
   - Copy the key

3. **ElevenLabs** (Free tier: 10k characters/month)
   - Sign up at [elevenlabs.io](https://elevenlabs.io/)
   - Navigate to Profile → API Keys
   - Generate new key

4. **Firebase** (Free tier)
   - Go to [console.firebase.google.com](https://console.firebase.google.com/)
   - Create new project
   - Enable Firestore Database
   - Enable Anonymous Authentication
   - Copy web config

### Step 3: Configure Environment

Create `.env` file:
```bash
cp .env.example .env
```

Edit `.env` with your credentials:
```env
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_NUMBER=+11234567890

SERVER_URL=http://localhost:3000
PORT=3000

GEMINI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
ELEVENLABS_API_KEY=sk_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### Step 4: Configure Firebase in Frontend

Edit `firebase-config.js` (lines 7-14):
```javascript
const firebaseConfig = {
    apiKey: "AIza...",
    authDomain: "your-project.firebaseapp.com",
    projectId: "your-project-id",
    storageBucket: "your-project.appspot.com",
    messagingSenderId: "123456789",
    appId: "1:123456789:web:abc123"
};
```

### Step 5: Update Frontend API Keys

**gemini-service.js** (line 4):
```javascript
const GEMINI_API_KEY = 'AIzaSy...';
```

**elevenlabs-service.js** (line 4):
```javascript
const ELEVENLABS_API_KEY = 'sk_...';
```

**twilio-service.js** (line 5):
```javascript
const BACKEND_API_URL = 'http://localhost:3000';
```

### Step 6: Start the Server

```bash
npm start
```

You should see:
```
🚀 AI Negotiation Agent server running on port 3000
Frontend: http://localhost:3000/ai_negotiator_setup.html
Health check: http://localhost:3000/api/health
```

### Step 7: Open Control Panel

Navigate to: **http://localhost:3000/ai_negotiator_setup.html**

## 🧪 Testing Without Making Real Calls

### Test Configuration Only
1. Fill in the form with test data:
   - Vehicle: "2025 Honda Accord"
   - Email: "test@example.com"
   - Phone: "+11234567890"

2. Click **"Test Configuration"**
   - This checks API connectivity without making calls
   - All status indicators should turn green

### Test Individual Services

**Test Gemini:**
```javascript
// Open browser console on the frontend
import { testGeminiConnection } from './gemini-service.js';
await testGeminiConnection();
```

**Test ElevenLabs:**
```javascript
import { testElevenLabsConnection } from './elevenlabs-service.js';
await testElevenLabsConnection();
```

## 🎯 Making Your First Call

1. **Fill in Configuration:**
   - Target Vehicle: "2025 Toyota Camry Hybrid SE"
   - Buyer's Email: your-email@example.com
   - Dealer Phone: +1-555-123-4567 (use a real dealer number)
   - Keep default system prompt
   - Choose a voice (recommend "Kore")

2. **Click "Initiate Call"**
   - Watch the status change to "In Progress"
   - View live transcript as conversation happens
   - Monitor call duration

3. **What to Expect:**
   - AI greets the dealer
   - Requests two written OTD quotes
   - Handles objections professionally
   - Ends call efficiently (2-3 minutes)

## 🔍 Monitoring

### Real-Time Status
- **Call Status**: Idle → Initiating → In Progress → Completed
- **Live Transcript**: See both sides of conversation
- **System Status**: Green = operational, Red = error
- **Call Duration**: Running timer

### Firebase Logs
View in Firebase Console:
1. Go to Firestore Database
2. Navigate to `artifacts/{app_id}/conversations`
3. See all conversation turns with timestamps

## 🐛 Common Issues

### "Twilio authentication failed"
- Double-check Account SID and Auth Token
- Ensure no extra spaces in `.env`

### "Gemini API error"
- Verify API key is correct
- Check quota limits in Google Cloud Console
- Ensure you're using Gemini 2.0 Flash model

### "Call doesn't connect"
- For production, server must be publicly accessible
- Use ngrok for testing: `ngrok http 3000`
- Update `SERVER_URL` in `.env` to ngrok URL

### "No audio"
- Check ElevenLabs API key
- Verify voice ID in `elevenlabs-service.js`
- Check network connectivity

## 📊 Understanding Costs

### Free Tier Limits
- **Gemini**: 60 requests/minute (free)
- **ElevenLabs**: 10,000 characters/month (free tier)
- **Twilio**: Trial credit for testing
- **Firebase**: 50k reads/day, 20k writes/day (free)

### Estimated Cost Per Call
- Twilio: ~$0.013/minute
- ElevenLabs: ~$0.30 per call (assuming 1k characters)
- Gemini: Free (within limits)
- **Total**: ~$0.35 per 3-minute call

## 🚀 Production Deployment

### Deploy to Cloud
1. **Deploy backend** to Railway, Render, or Heroku
2. **Update `SERVER_URL`** to your production domain
3. **Configure Twilio webhooks** to point to production
4. **Add HTTPS** (required for production)
5. **Set up monitoring** (logs, errors, call analytics)

### Security Checklist
- [ ] All API keys in environment variables
- [ ] `.env` not committed to git
- [ ] HTTPS enabled
- [ ] CORS properly configured
- [ ] Rate limiting implemented
- [ ] Authentication added if needed

## 📚 Next Steps

1. **Customize System Prompt**: Edit `agent_system_design_prompt.md`
2. **Add More Voices**: Check ElevenLabs voice library
3. **Implement Analytics**: Track success rates, avg duration
4. **Add Email Notifications**: Notify when quotes arrive
5. **Build Admin Dashboard**: Manage multiple campaigns

## 🆘 Need Help?

- Check the main [README.md](README.md)
- Review [agent_system_design_prompt.md](agent_system_design_prompt.md)
- Test individual services in browser console
- Check server logs for errors

---

**Ready to negotiate?** Start the server and visit the control panel! 🎉
