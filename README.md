# 🌾 Baliraja AI

WhatsApp AI Assistant for Maharashtra Farmers — answers farming questions,
analyzes crop photos, and gives market prices, all in Marathi, via WhatsApp.

## 📁 Project Structure

```
baliraja_ai/
├── config/
│   ├── __init__.py
│   └── database.py          # MongoDB connection
├── controllers/
│   ├── __init__.py
│   ├── whatsapp_controller.py   # Twilio webhook endpoint
│   └── health_controller.py     # /health check endpoint
├── services/
│   ├── __init__.py
│   ├── ai_service.py         # Gemini AI calls
│   ├── whatsapp_service.py   # Sends WhatsApp replies via Twilio
│   └── database_service.py   # MongoDB read/write helpers
├── models/
│   ├── __init__.py
│   └── models.py             # Pydantic data models
├── main.py                   # FastAPI app entry point
├── requirements.txt
├── .env                      # Your real secrets (DO NOT share this)
├── .env.example              # Template for .env
├── .gitignore
└── README.md
```

## 🛠️ Setup (Step by Step — VS Code)

### 1. Open the folder in VS Code
`File → Open Folder` → select `baliraja_ai`.

### 2. Create a virtual environment
Open a terminal inside VS Code (`` Ctrl + ` ``) and run:

```bash
python -m venv venv
```

### 3. Activate the virtual environment

**Windows (PowerShell):**
```bash
venv\Scripts\activate
```

**Windows (cmd.exe):**
```bash
venv\Scripts\activate.bat
```

You should see `(venv)` appear at the start of your terminal line. If it doesn't,
make sure VS Code's terminal is set to PowerShell or Command Prompt (not Git Bash,
which uses a different activation command: `source venv/Scripts/activate`).

### 4. Install all dependencies

```bash
pip install -r requirements.txt
```

### 5. Set up your `.env` file
A `.env` file is already included with placeholder values. Open it and replace:

- `GEMINI_API_KEY` → get this free from https://aistudio.google.com (Get API Key)
- `TWILIO_ACCOUNT_SID` and `TWILIO_AUTH_TOKEN` → get these from https://twilio.com (Console Dashboard)
- `MONGODB_URL` → if you don't have MongoDB installed locally, use a free cloud
  database at https://www.mongodb.com/cloud/atlas and paste the connection string here

### 6. Make sure MongoDB is running
If using local MongoDB, make sure the MongoDB service/daemon is started on your
machine before running the app. If using MongoDB Atlas (cloud), just make sure
your `MONGODB_URL` in `.env` is correct — no local install needed.

### 7. Run the project

```bash
python main.py
```

If everything is correct, you'll see:

```
✅ MongoDB connected: baliraja_ai
✅ Baliraja AI started!
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 8. Test it
Open your browser and visit:

- http://localhost:8000 → should show `{"message": "🌾 Baliraja AI is running!"}`
- http://localhost:8000/health → should show database connection status
- http://localhost:8000/docs → interactive API documentation (FastAPI auto-generates this)

### 9. Connect WhatsApp (optional, for real messages)
To receive real WhatsApp messages, Twilio needs a public URL pointing to your
`/webhook` endpoint. Since `localhost` isn't reachable from the internet, use a
tool like [ngrok](https://ngrok.com) to expose it temporarily:

```bash
ngrok http 8000
```

Copy the `https://xxxx.ngrok-free.app` URL ngrok gives you, then in your Twilio
WhatsApp Sandbox settings, set the webhook URL to:

```
https://xxxx.ngrok-free.app/webhook
```

## ❗ Common Beginner Issues

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'fastapi'` | Virtual environment isn't activated, or `pip install -r requirements.txt` wasn't run |
| `ModuleNotFoundError: No module named 'config'` | You're running the file from inside a subfolder. Always run `python main.py` from the project root folder |
| MongoDB connection failed | MongoDB isn't running locally, or your `MONGODB_URL` in `.env` is wrong |
| Gemini returns "API key missing" | You haven't replaced the placeholder in `.env` with your real Gemini key |
| Twilio messages not sending | Check `TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` in `.env`, and confirm your Twilio WhatsApp sandbox is active |
