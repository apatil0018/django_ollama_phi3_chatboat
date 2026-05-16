from django.urls import path
from . import views

urlpatterns = [
    # Pages
    path('',                              views.index,          name='index'),
    path('chat/',                         views.chat_view,      name='chat'),
    path('chat/<uuid:session_id>/',       views.chat_view,      name='chat_session'),
    path('chat/new/<str:persona>/',       views.chat_view,      name='chat_persona'),
    path('analytics/',                    views.analytics,      name='analytics'),

    # Message APIs
    path('api/send/',                     views.send_message,   name='send_message'),
    path('api/stream/',                   views.stream_message, name='stream_message'),

    # Session management
    path('api/sessions/new/',             views.new_session,    name='new_session'),
    path('api/sessions/list/',            views.get_sessions_list, name='sessions_list'),
    path('api/sessions/<uuid:session_id>/archive/', views.archive_session, name='archive_session'),
    path('api/sessions/<uuid:session_id>/pin/',     views.pin_session,     name='pin_session'),
    path('api/sessions/<uuid:session_id>/rename/',  views.rename_session,  name='rename_session'),
    path('api/sessions/<uuid:session_id>/export/',  views.export_session,  name='export_session'),
    path('api/sessions/<uuid:session_id>/feedback/', views.submit_feedback, name='submit_feedback'),

    # Message reactions
    path('api/messages/<uuid:message_id>/react/', views.react_message, name='react_message'),

    # System
    path('api/status/',                   views.ollama_status,  name='ollama_status'),
]
