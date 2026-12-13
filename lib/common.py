from telegram.helpers import escape_markdown


def clean(s):
    """Escape text for use in a MarkdownV2 message."""
    return escape_markdown(str(s), version=2)


def clean_url(url):
    """Escape a URL for use inside a MarkdownV2 link."""
    return escape_markdown(url, version=2, entity_type="text_link")
