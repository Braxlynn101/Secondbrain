"""AI features powered by Claude — auto-tagging, summarization, chat, linking."""
from __future__ import annotations

import json

import anthropic

from . import config
from .models import Note


def _client() -> anthropic.Anthropic:
    cfg = config.load()
    key = cfg.get("anthropic_api_key", "")
    if not key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY not set. Run: brain config set anthropic_api_key <key>"
        )
    return anthropic.Anthropic(api_key=key)


def _model() -> str:
    return config.load().get("ai_model", "claude-sonnet-4-6")


# ── auto-tag ──────────────────────────────────────────────────────────────────

def suggest_tags(note: Note, existing_tags: list[str] | None = None) -> list[str]:
    prompt = f"""You are a knowledge management assistant. Suggest 3-7 concise, lowercase tags for this note.
Return only a JSON array of strings. No explanation.

Existing tags in the vault (prefer reusing these when relevant): {json.dumps(existing_tags or [])}

Note title: {note.title}

Note content:
{note.body[:3000]}"""

    msg = _client().messages.create(
        model=_model(),
        max_tokens=256,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = msg.content[0].text.strip()
    # strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(raw)


# ── summarize ────────────────────────────────────────────────────────────────

def summarize(note: Note) -> str:
    prompt = f"""Summarize this note in 2-4 bullet points. Be concise and capture the key ideas.

Title: {note.title}

{note.body[:6000]}"""

    msg = _client().messages.create(
        model=_model(),
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text.strip()


# ── find related ─────────────────────────────────────────────────────────────

def find_related(note: Note, candidates: list[Note], top_k: int = 5) -> list[Note]:
    if not candidates:
        return []

    catalog = "\n".join(
        f"[{i}] {c.title}: {c.body[:200]}" for i, c in enumerate(candidates)
    )
    prompt = f"""You are a knowledge graph assistant. Given a source note and a list of candidate notes,
return the indices of the top {top_k} most conceptually related candidates.
Return only a JSON array of integers (indices). No explanation.

Source note:
Title: {note.title}
{note.body[:1000]}

Candidates:
{catalog}"""

    msg = _client().messages.create(
        model=_model(),
        max_tokens=128,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = msg.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
    indices = json.loads(raw)
    return [candidates[i] for i in indices if i < len(candidates)]


# ── chat ─────────────────────────────────────────────────────────────────────

class ChatSession:
    """Stateful chat session with the full note vault as context."""

    def __init__(self, notes: list[Note]) -> None:
        self._client = _client()
        self._model = _model()
        self._history: list[dict] = []
        self._system = self._build_system(notes)

    @staticmethod
    def _build_system(notes: list[Note]) -> str:
        if not notes:
            return "You are a helpful assistant. The user's second brain vault is currently empty."
        vault = "\n\n---\n\n".join(
            f"# {n.title}\nTags: {', '.join(n.tags)}\n\n{n.body[:2000]}"
            for n in notes
        )
        return f"""You are the user's second brain assistant. Answer questions and help them think
using ONLY the notes below as your knowledge base. When you reference a note, cite its title.
If the answer isn't in the notes, say so clearly.

=== VAULT ===
{vault}
=== END VAULT ==="""

    def send(self, message: str) -> str:
        self._history.append({"role": "user", "content": message})
        resp = self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            system=self._system,
            messages=self._history,
        )
        reply = resp.content[0].text.strip()
        self._history.append({"role": "assistant", "content": reply})
        return reply
