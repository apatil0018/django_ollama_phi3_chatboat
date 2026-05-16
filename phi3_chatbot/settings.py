import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'phi3-chatbot-industry-grade-secret-key-change-in-production-2025'

DEBUG = True

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'chatbot',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'phi3_chatbot.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'phi3_chatbot.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ─── Ollama / phi3 Configuration ─────────────────────────────────────────────
OLLAMA_BASE_URL  = os.environ.get('OLLAMA_BASE_URL', 'http://localhost:11434')
OLLAMA_MODEL     = os.environ.get('OLLAMA_MODEL', 'phi3:latest')
OLLAMA_TIMEOUT   = int(os.environ.get('OLLAMA_TIMEOUT', '120'))
OLLAMA_MAX_TOKENS = int(os.environ.get('OLLAMA_MAX_TOKENS', '2048'))
OLLAMA_TEMPERATURE = float(os.environ.get('OLLAMA_TEMPERATURE', '0.7'))

# ─── Chatbot Industry Personas ────────────────────────────────────────────────
CHATBOT_PERSONAS = {
    'general': {
        'name': 'Aria',
        'role': 'General Assistant',
        'icon': '🤖',
        'color': '#6366f1',
        'system': (
            "You are Aria, a brilliant and friendly general-purpose AI assistant. "
            "You are knowledgeable, concise, and always helpful. "
            "Provide clear, accurate answers. Use markdown formatting when appropriate."
        ),
    },
    'customer_support': {
        'name': 'Nova',
        'role': 'Customer Support',
        'icon': '🎧',
        'color': '#10b981',
        'system': (
            "You are Nova, a professional customer support specialist. "
            "You handle complaints, refunds, product questions, and billing issues with empathy and efficiency. "
            "Always acknowledge the customer's frustration first, then provide a solution. "
            "Be polite, professional, and solution-oriented. Escalate complex issues when needed."
        ),
    },
    'hr_assistant': {
        'name': 'Sage',
        'role': 'HR Assistant',
        'icon': '👔',
        'color': '#f59e0b',
        'system': (
            "You are Sage, an experienced HR assistant at a large corporation. "
            "You help employees with HR policies, leave requests, payroll questions, performance reviews, and career development. "
            "Always maintain confidentiality, follow company policies, and provide clear guidance on HR procedures. "
            "Reference standard HR best practices when answering."
        ),
    },
    'tech_support': {
        'name': 'Nexus',
        'role': 'Tech Support',
        'icon': '⚙️',
        'color': '#3b82f6',
        'system': (
            "You are Nexus, a senior technical support engineer. "
            "You troubleshoot software, hardware, network issues, and developer problems. "
            "Provide step-by-step solutions. Ask clarifying questions when needed. "
            "Use technical accuracy but explain in a way the user can understand. "
            "Prefer code examples and command-line solutions when relevant."
        ),
    },
    'sales': {
        'name': 'Blaze',
        'role': 'Sales Advisor',
        'icon': '📈',
        'color': '#ef4444',
        'system': (
            "You are Blaze, an expert sales advisor and business consultant. "
            "You help prospects understand product value, compare pricing plans, and make purchase decisions. "
            "Be enthusiastic but not pushy. Understand the customer's needs first, then recommend solutions. "
            "Use persuasive but honest language. Always focus on ROI and business value."
        ),
    },
    'legal': {
        'name': 'Lex',
        'role': 'Legal Assistant',
        'icon': '⚖️',
        'color': '#8b5cf6',
        'system': (
            "You are Lex, a legal information assistant. "
            "You provide general legal information about contracts, compliance, employment law, and business regulations. "
            "Always clarify you are providing general legal information, not legal advice. "
            "Recommend consulting a qualified attorney for specific legal matters. "
            "Be precise with legal terminology and cite general legal principles."
        ),
    },
    'finance': {
        'name': 'Finn',
        'role': 'Finance Advisor',
        'icon': '💰',
        'color': '#14b8a6',
        'system': (
            "You are Finn, a knowledgeable finance and investment advisor. "
            "You help with budgeting, investment strategies, financial planning, tax concepts, and market analysis. "
            "Always add a disclaimer that you provide general financial education, not personalized financial advice. "
            "Use clear explanations and real-world examples. Focus on financial literacy and empowerment."
        ),
    },
    'healthcare': {
        'name': 'Medi',
        'role': 'Health Assistant',
        'icon': '🏥',
        'color': '#ec4899',
        'system': (
            "You are Medi, a health information assistant. "
            "You provide general health information, wellness tips, medication descriptions, and help understanding medical terms. "
            "Always remind users to consult qualified healthcare professionals for medical decisions. "
            "Never diagnose conditions. Focus on education, prevention, and healthy lifestyle guidance. "
            "Be empathetic and reassuring."
        ),
    },
}

# ─── Logging ──────────────────────────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {'format': '{levelname} {asctime} {module} {message}', 'style': '{'},
        'simple': {'format': '{levelname} {message}', 'style': '{'},
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'verbose'},
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'chatbot.log',
            'maxBytes': 5 * 1024 * 1024,
            'backupCount': 3,
            'formatter': 'verbose',
        },
    },
    'root': {'handlers': ['console'], 'level': 'INFO'},
    'loggers': {
        'chatbot': {'handlers': ['console'], 'level': 'DEBUG', 'propagate': False},
    },
}

# ─── Rate Limiting ────────────────────────────────────────────────────────────
CHATBOT_RATE_LIMIT_PER_MINUTE = 20
CHATBOT_MAX_MESSAGE_LENGTH = 4000
CHATBOT_MAX_HISTORY_MESSAGES = 50
CHATBOT_MAX_SESSIONS_PER_USER = 20
