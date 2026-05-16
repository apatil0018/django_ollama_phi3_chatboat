from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """Get item from dict by key in templates."""
    if isinstance(dictionary, dict):
        cfg = dictionary.get(key, {})
        if isinstance(cfg, dict):
            return cfg.get('icon', '🤖')
    return '🤖'


@register.filter
def divide(value, arg):
    """Divide value by arg."""
    try:
        return float(value) / float(arg)
    except (ValueError, ZeroDivisionError):
        return 0
