# Cloudflare Tunnel Setup Guide

I have downloaded `cloudflared.exe` to your `realtime-service` directory.

## 1. Start the Tunnel
Open a **new terminal** in VS Code (PowerShell) and run:

```powershell
cd g:\Github\Dealer\realtime-service
.\cloudflared.exe tunnel --url http://localhost:8000
```

## 2. Get the Public URL
The command will output a box with a URL like:
`https://some-random-name.trycloudflare.com`

Copy this URL.

## 3. Update Configuration
1. Open `g:\Github\Dealer\realtime-service\.env`.
2. Find `BASE_URL` and replace it with your new URL:
   ```env
   BASE_URL=https://some-random-name.trycloudflare.com
   ```

## 4. Restart the Server
1. Go to the terminal running `main.py`.
2. Stop it (Ctrl+C).
3. Start it again:
   ```powershell
   .\venv\Scripts\python.exe main.py
   ```

## Notes
- The URL changes every time you restart the tunnel (unless you configure a named tunnel with a Cloudflare account).
- Keep the tunnel terminal **open** while testing.
