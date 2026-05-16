"""
views.py — Industry-grade chatbot views
- Session management (create/archive/delete/pin)
- Streaming SSE endpoint
- Non-streaming JSON endpoint
- Analytics dashboard
- Reaction system (like/dislike)
- Export chat history
- Persona switching
"""

import json
import logging
import time
from datetime import timedelta, date

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import (
    JsonResponse, StreamingHttpResponse, HttpResponse
)
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Count, Avg, Sum

from .models import ChatSession, Message, UsageAnalytics, Feedback, KnowledgeBase
from .phi3_service import Phi3Service

logger = logging.getLogger('chatbot')


# ─── Helpers ──────────────────────────────────────────────────────────────────

def get_or_create_session_key(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def get_user_sessions(request):
    """Get sessions for current user (authenticated or anonymous)."""
    qs = ChatSession.objects.filter(status='active')
    if request.user.is_authenticated:
        qs = qs.filter(user=request.user)
    else:
        qs = qs.filter(session_key=get_or_create_session_key(request), user=None)
    return qs.order_by('-is_pinned', '-updated_at')


# ─── Main Chat View ───────────────────────────────────────────────────────────

def index(request):
    """Landing / persona selection page."""
    phi3 = Phi3Service()
    personas  = settings.CHATBOT_PERSONAS
    connected = phi3.is_available()
    models    = phi3.list_models()

    # Recent sessions for sidebar
    sessions = get_user_sessions(request)[:20]

    return render(request, 'chatbot/index.html', {
        'personas':   personas,
        'connected':  connected,
        'models':     models,
        'sessions':   sessions,
        'ollama_url': settings.OLLAMA_BASE_URL,
        'model_name': settings.OLLAMA_MODEL,
    })


def chat_view(request, session_id=None, persona='general'):
    """Main chat interface for a session."""
    phi3    = Phi3Service()
    personas = settings.CHATBOT_PERSONAS

    if persona not in personas:
        persona = 'general'

    # Load existing session or signal to create on first message
    session = None
    if session_id:
        try:
            session = ChatSession.objects.get(id=session_id, status='active')
            persona = session.persona
        except ChatSession.DoesNotExist:
            return redirect('index')

    history = []
    if session:
        history = session.messages.filter(is_deleted=False).order_by('created_at')

    sessions = get_user_sessions(request)[:20]

    return render(request, 'chatbot/chat.html', {
        'session':       session,
        'session_id':    str(session.id) if session else '',
        'persona':       persona,
        'persona_cfg':   personas.get(persona, personas['general']),
        'personas':      personas,
        'history':       history,
        'sessions':      sessions,
        'connected':     phi3.is_available(),
        'model_name':    settings.OLLAMA_MODEL,
        'max_msg_len':   settings.CHATBOT_MAX_MESSAGE_LENGTH,
    })


# ─── API: Send Message (non-streaming) ────────────────────────────────────────

@require_http_methods(["POST"])
def send_message(request):
    """Handle message, return full JSON response."""
    try:
        body    = json.loads(request.body)
        content = body.get('message', '').strip()
        persona = body.get('persona', 'general')
        sid     = body.get('session_id', '')

        if not content:
            return JsonResponse({'error': 'Message cannot be empty.'}, status=400)
        if len(content) > settings.CHATBOT_MAX_MESSAGE_LENGTH:
            return JsonResponse({'error': f'Message too long (max {settings.CHATBOT_MAX_MESSAGE_LENGTH} chars).'}, status=400)
        if persona not in settings.CHATBOT_PERSONAS:
            persona = 'general'

        # Get or create session
        session = None
        if sid:
            try:
                session = ChatSession.objects.get(id=sid, status='active')
            except (ChatSession.DoesNotExist, ValueError):
                pass

        if not session:
            session = ChatSession.objects.create(
                user=request.user if request.user.is_authenticated else None,
                session_key=get_or_create_session_key(request),
                persona=persona,
                title='New Conversation',
            )

        # Save user message
        user_msg = Message.objects.create(
            session=session,
            role='user',
            content=content,
        )

        # Call phi3
        phi3 = Phi3Service()
        result = phi3.chat(session, content, persona)

        # Save assistant message
        assistant_msg = Message.objects.create(
            session=session,
            role='assistant',
            content=result['content'],
            model_used=result['model'],
            response_time_ms=result['response_time_ms'],
            prompt_tokens=result.get('prompt_tokens'),
            completion_tokens=result.get('completion_tokens'),
        )

        # Update session stats
        session.message_count += 2
        session.token_count   += (result.get('prompt_tokens', 0) + result.get('completion_tokens', 0))

        # Auto-generate title after first exchange
        if session.message_count == 2:
            session.title = phi3.generate_session_title(content)

        session.save()

        return JsonResponse({
            'success':      True,
            'session_id':   str(session.id),
            'session_title': session.title,
            'message_id':   str(assistant_msg.id),
            'content':      result['content'],
            'response_ms':  result['response_time_ms'],
            'model':        result['model'],
        })

    except Exception as e:
        logger.error(f"send_message error: {e}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


# ─── API: Streaming Message (SSE) ─────────────────────────────────────────────

def stream_message(request):
    """Server-Sent Events streaming endpoint for phi3."""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)

    try:
        body    = json.loads(request.body)
        content = body.get('message', '').strip()
        persona = body.get('persona', 'general')
        sid     = body.get('session_id', '')

        if not content:
            return JsonResponse({'error': 'Empty message'}, status=400)

        if persona not in settings.CHATBOT_PERSONAS:
            persona = 'general'

        # Session management
        session = None
        if sid:
            try:
                session = ChatSession.objects.get(id=sid, status='active')
            except (ChatSession.DoesNotExist, ValueError):
                pass

        if not session:
            session = ChatSession.objects.create(
                user=request.user if request.user.is_authenticated else None,
                session_key=get_or_create_session_key(request),
                persona=persona,
                title='New Conversation',
            )

        # Save user message
        Message.objects.create(session=session, role='user', content=content)

        phi3 = Phi3Service()
        full_response = []

        def event_stream():
            # Send session metadata first
            meta = json.dumps({'type': 'meta', 'session_id': str(session.id), 'persona': persona})
            yield f"data: {meta}\n\n"

            start = time.time()
            for token in phi3.chat_stream(session, content, persona):
                full_response.append(token)
                chunk = json.dumps({'type': 'token', 'content': token})
                yield f"data: {chunk}\n\n"

            elapsed_ms = int((time.time() - start) * 1000)

            # Save complete response
            complete_text = ''.join(full_response)
            msg = Message.objects.create(
                session=session,
                role='assistant',
                content=complete_text,
                model_used=phi3.model,
                response_time_ms=elapsed_ms,
            )

            # Update session
            is_first = session.message_count == 0
            session.message_count += 2
            if is_first:
                session.title = phi3.generate_session_title(content)
            session.save()

            # Send done event
            done = json.dumps({
                'type': 'done',
                'message_id':    str(msg.id),
                'session_id':    str(session.id),
                'session_title': session.title,
                'response_ms':   elapsed_ms,
            })
            yield f"data: {done}\n\n"

        return StreamingHttpResponse(
            event_stream(),
            content_type='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no',
            }
        )

    except Exception as e:
        logger.error(f"stream_message error: {e}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)


# ─── Session Management APIs ──────────────────────────────────────────────────

@require_http_methods(["POST"])
def new_session(request):
    """Create a new chat session and redirect to it."""
    try:
        body    = json.loads(request.body)
        persona = body.get('persona', 'general')
        if persona not in settings.CHATBOT_PERSONAS:
            persona = 'general'

        session = ChatSession.objects.create(
            user=request.user if request.user.is_authenticated else None,
            session_key=get_or_create_session_key(request),
            persona=persona,
            title='New Conversation',
        )
        return JsonResponse({'session_id': str(session.id), 'persona': persona})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
def archive_session(request, session_id):
    """Archive (soft-delete) a session."""
    try:
        session = get_object_or_404(ChatSession, id=session_id)
        session.status = 'archived'
        session.save()
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
def pin_session(request, session_id):
    """Toggle pin on a session."""
    try:
        session = get_object_or_404(ChatSession, id=session_id)
        session.is_pinned = not session.is_pinned
        session.save()
        return JsonResponse({'pinned': session.is_pinned})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
def rename_session(request, session_id):
    """Rename a session."""
    try:
        body    = json.loads(request.body)
        title   = body.get('title', '').strip()[:100]
        session = get_object_or_404(ChatSession, id=session_id)
        if title:
            session.title = title
            session.save()
        return JsonResponse({'title': session.title})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def get_sessions_list(request):
    """Return sessions list as JSON for sidebar refresh."""
    sessions = get_user_sessions(request)[:20]
    data = [
        {
            'id':       str(s.id),
            'title':    s.title,
            'persona':  s.persona,
            'pinned':   s.is_pinned,
            'count':    s.message_count,
            'updated':  s.updated_at.isoformat(),
        }
        for s in sessions
    ]
    return JsonResponse({'sessions': data})


# ─── Message Reaction ─────────────────────────────────────────────────────────

@require_http_methods(["POST"])
def react_message(request, message_id):
    """Like or dislike a message."""
    try:
        body     = json.loads(request.body)
        reaction = body.get('reaction', 'none')
        if reaction not in ('like', 'dislike', 'none'):
            return JsonResponse({'error': 'Invalid reaction'}, status=400)

        msg = get_object_or_404(Message, id=message_id, role='assistant')
        # Toggle off if same reaction
        if msg.reaction == reaction:
            msg.reaction = 'none'
        else:
            msg.reaction = reaction
        msg.save()
        return JsonResponse({'reaction': msg.reaction})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# ─── Export Chat ─────────────────────────────────────────────────────────────

def export_session(request, session_id):
    """Export chat history as plain text."""
    session  = get_object_or_404(ChatSession, id=session_id)
    msgs     = session.messages.filter(is_deleted=False).order_by('created_at')
    lines    = [f"# {session.title}", f"Persona: {session.persona}", f"Date: {session.created_at:%Y-%m-%d %H:%M}", ""]

    for msg in msgs:
        prefix = "You" if msg.role == 'user' else session.get_persona_display_name()
        lines.append(f"[{prefix}]")
        lines.append(msg.content)
        lines.append("")

    content = "\n".join(lines)
    resp = HttpResponse(content, content_type='text/plain; charset=utf-8')
    resp['Content-Disposition'] = f'attachment; filename="chat_{session_id[:8]}.txt"'
    return resp


# ─── Ollama Status ────────────────────────────────────────────────────────────

def ollama_status(request):
    """Health-check endpoint for Ollama / phi3."""
    phi3  = Phi3Service()
    ok    = phi3.is_available()
    return JsonResponse({
        'connected':  ok,
        'model':      phi3.model,
        'base_url':   phi3.base_url,
        'models':     phi3.list_models(),
    })


# ─── Analytics Dashboard ─────────────────────────────────────────────────────

def analytics(request):
    """Admin analytics dashboard."""
    today  = date.today()
    week   = today - timedelta(days=7)
    month  = today - timedelta(days=30)

    total_sessions = ChatSession.objects.count()
    total_messages = Message.objects.count()
    total_users    = ChatSession.objects.values('session_key').distinct().count()

    # Per-persona breakdown
    persona_stats = (
        ChatSession.objects
        .values('persona')
        .annotate(
            sessions=Count('id'),
            messages=Sum('message_count'),
            tokens=Sum('token_count'),
        )
        .order_by('-sessions')
    )

    # Reaction stats
    likes    = Message.objects.filter(reaction='like').count()
    dislikes = Message.objects.filter(reaction='dislike').count()

    # Recent sessions
    recent_sessions = ChatSession.objects.select_related('user').order_by('-created_at')[:20]

    # Avg response time
    avg_ms = Message.objects.filter(
        role='assistant',
        response_time_ms__isnull=False
    ).aggregate(avg=Avg('response_time_ms'))['avg'] or 0

    personas = settings.CHATBOT_PERSONAS

    return render(request, 'chatbot/analytics.html', {
        'total_sessions':  total_sessions,
        'total_messages':  total_messages,
        'total_users':     total_users,
        'persona_stats':   list(persona_stats),
        'likes':           likes,
        'dislikes':        dislikes,
        'avg_ms':          round(avg_ms),
        'recent_sessions': recent_sessions,
        'personas':        personas,
    })


# ─── Feedback ─────────────────────────────────────────────────────────────────

@require_http_methods(["POST"])
def submit_feedback(request, session_id):
    """Submit star rating + comment for a session."""
    try:
        body    = json.loads(request.body)
        rating  = int(body.get('rating', 0))
        comment = body.get('comment', '').strip()[:1000]

        if not 1 <= rating <= 5:
            return JsonResponse({'error': 'Rating must be 1–5'}, status=400)

        session = get_object_or_404(ChatSession, id=session_id)
        fb, _   = Feedback.objects.update_or_create(
            session=session,
            defaults={'rating': rating, 'comment': comment},
        )
        return JsonResponse({'success': True, 'rating': fb.rating})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
