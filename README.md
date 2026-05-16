# Phi3Chat — Industry-Grade AI Chatbot (Django + Ollama phi3:latest)

A production-quality Django chatbot powered by **Microsoft phi3:latest** running 100% locally via Ollama.
Eight specialized industry personas, real-time streaming, session management, analytics, and a knowledge base system.

---

## ✨ Features

### Core Chat
- **Real-time streaming** via Server-Sent Events (SSE) — tokens appear as phi3 generates them
- **8 Industry Personas** with custom system prompts, icons, and colors
- **Markdown rendering** — code blocks, bold, lists, blockquotes, inline code
- **Starter chips** — context-aware quick-start prompts per persona
- **Reaction system** — 👍/👎 on every AI response
- **Session auto-titling** — phi3 generates a smart title after first exchange

### Session Management
- Create, pin, archive, rename sessions
- Full chat history with pagination
- Export conversation as `.txt`
- Per-session star rating + comment feedback
- Anonymous (session key) + authenticated user support

### Knowledge Base
- Admin-managed knowledge snippets injected into system prompts per persona
- Priority ordering — high-priority snippets appear first
- `seed_knowledge_base` management command with realistic industry data

### System Prompt Control
- Override any persona's system prompt via Django Admin
- Knowledge base entries appended automatically
- Hot-reload — changes apply to next message without restart

### Analytics Dashboard
- Total sessions, messages, users, avg response time
- Per-persona usage bar chart
- Reaction satisfaction rate gauge
- Recent sessions table with direct links

### Admin Panel
- Full CRUD for all models
- Inline knowledge base management
- System prompt editor per persona
- Message-level reaction and timing data

---

## 🏗 Project Structure

```
phi3_chatbot/
├── manage.py
├── requirements.txt
├── README.md
├── db.sqlite3                          # Auto-created after migrate
├── phi3_chatbot/
│   ├── settings.py                     # All config: Ollama, personas, rate limits
│   ├── urls.py
│   └── wsgi.py
└── chatbot/
    ├── models.py                       # ChatSession, Message, Feedback, KnowledgeBase, SystemPromptTemplate, UsageAnalytics
    ├── views.py                        # All views + SSE streaming endpoint
    ├── phi3_service.py                 # Ollama phi3 integration layer
    ├── urls.py                         # 15 URL patterns
    ├── admin.py                        # Full admin for all models
    ├── apps.py
    ├── templatetags/
    │   └── chatbot_tags.py             # get_item, divide, persona_name, persona_color
    ├── management/commands/
    │   └── seed_knowledge_base.py      # Seeds KB with industry data
    └── templates/chatbot/
        ├── base.html                   # Topbar, status chip, toast, loader
        ├── index.html                  # Persona selection landing
        ├── chat.html                   # Full chat UI with streaming
        └── analytics.html             # Usage dashboard
```

---

## 🤖 8 Industry Personas

| Icon | Name | Persona | Use Case |
|------|------|---------|----------|
| 🤖 | Aria | General Assistant | Any question or task |
| 🎧 | Nova | Customer Support | Complaints, refunds, account issues |
| 👔 | Sage | HR Assistant | Leave, policies, payroll, performance |
| ⚙️ | Nexus | Tech Support | Debugging, troubleshooting, dev help |
| 📈 | Blaze | Sales Advisor | Pricing, ROI, product value |
| ⚖️ | Lex | Legal Assistant | Contracts, compliance, law info |
| 💰 | Finn | Finance Advisor | Investing, budgeting, financial planning |
| 🏥 | Medi | Health Assistant | Wellness, medications, health info |

---

## 🚀 Quick Start

### 1. Install Ollama & phi3

```bash
# Download Ollama: https://ollama.com/download
ollama serve                    # Start Ollama server (keep running)
ollama pull phi3:latest         # Download phi3 model (~2.3 GB)
```

### 2. Set up the Django project

```bash
cd phi3_chatbot
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Create logs directory & run migrations

```bash
mkdir logs
python manage.py makemigrations chatbot
python manage.py migrate
```

### 4. Create admin user

```bash
python manage.py createsuperuser
```

### 5. Seed the knowledge base

```bash
python manage.py seed_knowledge_base
```

### 6. Run the development server

```bash
python manage.py runserver
```

Open **http://127.0.0.1:8000** in your browser.

---

## 🌐 URL Reference

| URL | View | Description |
|-----|------|-------------|
| `/` | `index` | Persona selection landing page |
| `/chat/` | `chat_view` | Chat with default (general) persona |
| `/chat/<session_id>/` | `chat_view` | Resume existing session |
| `/chat/new/<persona>/` | `chat_view` | Start new session with persona |
| `/analytics/` | `analytics` | Usage dashboard |
| `/api/send/` | `send_message` | POST — non-streaming message |
| `/api/stream/` | `stream_message` | POST — SSE streaming message |
| `/api/sessions/new/` | `new_session` | POST — create session |
| `/api/sessions/list/` | `get_sessions_list` | GET — sidebar refresh |
| `/api/sessions/<id>/archive/` | `archive_session` | POST — soft delete |
| `/api/sessions/<id>/pin/` | `pin_session` | POST — toggle pin |
| `/api/sessions/<id>/rename/` | `rename_session` | POST — rename title |
| `/api/sessions/<id>/export/` | `export_session` | GET — download .txt |
| `/api/sessions/<id>/feedback/` | `submit_feedback` | POST — star rating |
| `/api/messages/<id>/react/` | `react_message` | POST — like/dislike |
| `/api/status/` | `ollama_status` | GET — health check |
| `/admin/` | Django Admin | Full management panel |

---

## ⚙️ Configuration

All settings in `phi3_chatbot/settings.py` or via environment variables:

```bash
# Ollama
export OLLAMA_BASE_URL=http://localhost:11434   # Default
export OLLAMA_MODEL=phi3:latest                 # Default
export OLLAMA_TIMEOUT=120                       # Seconds
export OLLAMA_MAX_TOKENS=2048
export OLLAMA_TEMPERATURE=0.7

# Chatbot limits
# CHATBOT_RATE_LIMIT_PER_MINUTE = 20
# CHATBOT_MAX_MESSAGE_LENGTH = 4000
# CHATBOT_MAX_HISTORY_MESSAGES = 50
```

---

## 🧠 How Streaming Works

```
Browser → POST /api/stream/ → Django view
  ↓
Creates ChatSession (if new)
Saves user Message to DB
  ↓
Opens streaming request to Ollama /api/chat (stream=True)
  ↓
Django reads NDJSON chunks from Ollama
  ↓
Yields SSE events: meta → token → token → ... → done
  ↓
Browser EventSource reads tokens, updates DOM in real-time
  ↓
On 'done' event: full text saved to DB, reactions added
```

---

## 🗄 Database Models

| Model | Purpose |
|-------|---------|
| `ChatSession` | One conversation (UUID PK, persona, title, status, pin, token count) |
| `Message` | One message (role, content, reaction, response_ms, tokens) |
| `KnowledgeBase` | Injected context snippets per persona |
| `SystemPromptTemplate` | Admin-editable system prompt overrides |
| `Feedback` | Star rating + comment per session |
| `UsageAnalytics` | Daily aggregated stats per persona |

---

## 📦 Dependencies

```
Django>=4.2          # Web framework
requests>=2.31       # Ollama HTTP client
Pillow>=10.0         # Image handling (admin)
```

No LangChain, no OpenAI, no cloud dependency — pure Django + Ollama.

---

## 🔌 Adding a New Persona

1. Add entry to `CHATBOT_PERSONAS` in `settings.py`:

```python
'data_analyst': {
    'name': 'Atlas',
    'role': 'Data Analyst',
    'icon': '📊',
    'color': '#06b6d4',
    'system': "You are Atlas, an expert data analyst...",
},
```

2. Add starter chips to `chat.html` for the new persona key.

3. Optionally seed knowledge base entries via admin or `seed_knowledge_base` command.

---

## 🚀 Production Checklist

- [ ] Set `SECRET_KEY` from environment variable
- [ ] Set `DEBUG = False`
- [ ] Configure `ALLOWED_HOSTS`
- [ ] Switch to PostgreSQL (`psycopg2-binary`)
- [ ] Use Gunicorn + Nginx
- [ ] Run `python manage.py collectstatic`
- [ ] Set up Celery for background tasks (async analytics aggregation)
- [ ] Configure Redis for caching and rate limiting
- [ ] Enable HTTPS (Let's Encrypt / CloudFlare)
- [ ] Set `OLLAMA_BASE_URL` to your production Ollama server

---

## 💡 Tips

- **First message is slower** — phi3 loads into GPU VRAM (~5-15s). Keep Ollama warm.
- **phi3:mini vs phi3:latest** — `phi3:latest` is the 3.8B model. `phi3:medium` (14B) gives better quality but needs more VRAM.
- **Context length** — phi3 supports 4K tokens. `CHATBOT_MAX_HISTORY_MESSAGES=50` keeps history within limits.
- **Knowledge base** — Add company-specific FAQs via admin → Knowledge Base for instant persona customization without retraining.
