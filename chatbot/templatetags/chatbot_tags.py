from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """Get item from dict by key in templates: {{ mydict|get_item:key }}"""
    if isinstance(dictionary, dict):
        cfg = dictionary.get(key, {})
        if isinstance(cfg, dict):
            return cfg.get('icon', '🤖')
    return '🤖'


@register.filter
def divide(value, arg):
    """Integer division: {{ total|divide:count }}"""
    try:
        return round(float(value) / float(arg), 1)
    except (ValueError, ZeroDivisionError, TypeError):
        return 0


@register.filter
def persona_name(dictionary, key):
    """Get persona display name from dict."""
    if isinstance(dictionary, dict):
        cfg = dictionary.get(key, {})
        if isinstance(cfg, dict):
            return cfg.get('name', key.title())
    return key.title()


@register.filter
def persona_color(dictionary, key):
    """Get persona color from dict."""
    if isinstance(dictionary, dict):
        cfg = dictionary.get(key, {})
        if isinstance(cfg, dict):
            return cfg.get('color', '#e8b84b')
    return '#e8b84b'
