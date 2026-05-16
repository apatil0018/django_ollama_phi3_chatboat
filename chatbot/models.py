import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class ChatSession(models.Model):
    """A conversation session between a user and a persona."""

    STATUS_CHOICES = [
        ('active',   'Active'),
        ('archived', 'Archived'),
        ('deleted',  'Deleted'),
    ]

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user       = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='chat_sessions')
    session_key = models.CharField(max_length=40, blank=True, db_index=True)  # Django session key for anon users
    persona    = models.CharField(max_length=50, default='general')
    title      = models.CharField(max_length=255, default='New Conversation')
    status     = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    is_pinned  = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    message_count = models.PositiveIntegerField(default=0)
    token_count   = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Chat Session'
        verbose_name_plural = 'Chat Sessions'

    def __str__(self):
        return f"[{self.persona}] {self.title[:50]}"

    def get_persona_display_name(self):
        from django.conf import settings
        return settings.CHATBOT_PERSONAS.get(self.persona, {}).get('name', self.persona.title())

    def get_recent_messages(self, count=10):
        return self.messages.filter(is_deleted=False).order_by('-created_at')[:count][::-1]


class Message(models.Model):
    """A single message in a chat session."""

    ROLE_CHOICES = [
        ('user',      'User'),
        ('assistant', 'Assistant'),
        ('system',    'System'),
    ]

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session    = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name='messages')
    role       = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content    = models.TextField()
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    # LLM metadata
    model_used      = models.CharField(max_length=100, blank=True)
    response_time_ms = models.PositiveIntegerField(null=True, blank=True)
    prompt_tokens   = models.PositiveIntegerField(null=True, blank=True)
    completion_tokens = models.PositiveIntegerField(null=True, blank=True)

    # Reaction
    REACTION_CHOICES = [('like', '👍'), ('dislike', '👎'), ('none', '')]
    reaction = models.CharField(max_length=10, choices=REACTION_CHOICES, default='none', blank=True)

    class Meta:
        ordering = ['created_at']
        verbose_name = 'Message'

    def __str__(self):
        return f"[{self.role}] {self.content[:60]}"

    @property
    def word_count(self):
        return len(self.content.split())


class UsageAnalytics(models.Model):
    """Daily aggregated usage stats per persona."""

    date        = models.DateField(default=timezone.now)
    persona     = models.CharField(max_length=50)
    total_sessions   = models.PositiveIntegerField(default=0)
    total_messages   = models.PositiveIntegerField(default=0)
    total_tokens     = models.PositiveIntegerField(default=0)
    avg_response_ms  = models.FloatField(default=0)
    unique_users     = models.PositiveIntegerField(default=0)
    positive_reactions = models.PositiveIntegerField(default=0)
    negative_reactions = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ['date', 'persona']
        ordering = ['-date']
        verbose_name = 'Usage Analytics'
        verbose_name_plural = 'Usage Analytics'

    def __str__(self):
        return f"{self.date} · {self.persona} · {self.total_messages} msgs"


class Feedback(models.Model):
    """User-submitted feedback for a session."""

    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session    = models.OneToOneField(ChatSession, on_delete=models.CASCADE, related_name='feedback')
    rating     = models.PositiveSmallIntegerField(choices=RATING_CHOICES)
    comment    = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Feedback'

    def __str__(self):
        return f"Feedback {self.rating}★ for session {self.session_id}"


class KnowledgeBase(models.Model):
    """Optional knowledge snippets injected into system prompt per persona."""

    persona    = models.CharField(max_length=50)
    title      = models.CharField(max_length=255)
    content    = models.TextField()
    is_active  = models.BooleanField(default=True)
    priority   = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-priority', '-created_at']
        verbose_name = 'Knowledge Base Entry'
        verbose_name_plural = 'Knowledge Base'

    def __str__(self):
        return f"[{self.persona}] {self.title}"


class SystemPromptTemplate(models.Model):
    """Editable system prompt overrides per persona (admin-managed)."""

    persona    = models.CharField(max_length=50, unique=True)
    prompt     = models.TextField()
    is_active  = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        verbose_name = 'System Prompt Template'

    def __str__(self):
        return f"Prompt override: {self.persona}"
