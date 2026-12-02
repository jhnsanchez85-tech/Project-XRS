"""Read approved research wording; never invent localized SUS questions."""
import json
from pathlib import Path
from .config import settings


def instruments():
    try:
        data = json.loads(Path(settings().instrument_file).read_text(encoding='utf-8'))
        if not data['version'] or not data['approved_by'] or not data['source']:
            return None
        for language in ('en',):
            items = data['sus'][language]
            if len(items) != 10 or not all(isinstance(q, str) and 5 <= len(q) <= 1000 for q in items):
                return None
        return {'version': data['version'], 'sus': {'en': data['sus']['en']}, 'source': data['source']}
    except (OSError, ValueError, KeyError, TypeError):
        return None
