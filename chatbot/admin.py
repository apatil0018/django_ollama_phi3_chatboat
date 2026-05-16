from django.contrib import admin
from django.utils.html import format_html
from .models import ChatSession, Message, UsageAnalytics, Feedback, KnowledgeBase, SystemPromptTemplate


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display  = ['title', 'persona', 'user', 'message_count', 'token_count', 'status', 'is_pinned', 'updated_at']
    list_filter   = ['persona', 'status', 'is_pinned', 'created_at']
    search_fields = ['title', 'user__username', 'session_key']
    readonly_fields = ['id', 'created_at', 'updated_at']
    list_editable = ['status', 'is_pinned']
    date_hierarchy = 'created_at'
    ordering      = ['-updated_at']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display  = ['short_content', 'role', 'session_link', 'reaction', 'response_time_ms', 'model_used', 'created_at']
    list_filter   = ['role', 'reaction', 'model_used', 'created_at']
    search_fields = ['content', 'session__title']
    readonly_fields = ['id', 'created_at', 'session']
    date_hierarchy  = 'created_at'

    def short_content(self, obj):
        return obj.content[:80] + '...' if len(obj.content) > 80 else obj.content
    short_content.short_description = 'Content'

    def session_link(self, obj):
        return format_html('<a href="/admin/chatbot/chatsession/{}/change/">{}</a>', obj.session_id, obj.session.title[:40])
    session_link.short_description = 'Session'


@admin.register(KnowledgeBase)
class KnowledgeBaseAdmin(admin.ModelAdmin):
    list_display  = ['title', 'persona', 'priority', 'is_active', 'updated_at']
    list_filter   = ['persona', 'is_active']
    search_fields = ['title', 'content']
    list_editable = ['is_active', 'priority']
    ordering      = ['-priority', 'persona']


@admin.register(SystemPromptTemplate)
class SystemPromptAdmin(admin.ModelAdmin):
    list_display = ['persona', 'is_active', 'updated_by', 'updated_at']
    list_filter  = ['is_active', 'persona']
    list_editable = ['is_active']

    def save_model(self, request, obj, form, change):
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ['session', 'rating', 'short_comment', 'created_at']
    list_filter  = ['rating', 'created_at']
    readonly_fields = ['id', 'session', 'created_at']

    def short_comment(self, obj):
        return obj.comment[:60] if obj.comment else '—'
    short_comment.short_description = 'Comment'


@admin.register(UsageAnalytics)
class UsageAnalyticsAdmin(admin.ModelAdmin):
    list_display = ['date', 'persona', 'total_sessions', 'total_messages', 'avg_response_ms', 'unique_users']
    list_filter  = ['persona', 'date']
    date_hierarchy = 'date'
    readonly_fields = ['date', 'persona']
