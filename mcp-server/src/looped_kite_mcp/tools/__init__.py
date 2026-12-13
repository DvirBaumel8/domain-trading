"""Service layer: one module per tool (NAME, TITLE, DESCRIPTION, INPUT_SCHEMA, run)."""
from __future__ import annotations

from . import ai_visibility, email_auth, links

ALL = (email_auth, links, ai_visibility)
ANNOTATIONS = {'readOnlyHint': True, 'destructiveHint': False, 'idempotentHint': True, 'openWorldHint': True}


def registered(ai_enabled: bool) -> tuple:
    """The default v1 list is the two $0 deterministic tools; the AI tool only when explicitly enabled."""
    return tuple(t for t in ALL if t is not ai_visibility or ai_enabled)


def declare(tool) -> dict:
    return {'name': tool.NAME, 'title': tool.TITLE, 'description': tool.DESCRIPTION,
            'inputSchema': tool.INPUT_SCHEMA, 'annotations': dict(ANNOTATIONS, title=tool.TITLE)}
