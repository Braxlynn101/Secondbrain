"""Keyword search across notes, tasks, and projects."""
from __future__ import annotations

from . import storage
from .models import Note, Task, Project


def search_notes(query: str, tag: str = "") -> list[Note]:
    q = query.lower()
    results = []
    for n in storage.all_notes():
        tag_match = not tag or tag.lower() in [t.lower() for t in n.tags]
        text_match = not q or q in n.title.lower() or q in n.body.lower()
        if tag_match and text_match:
            results.append(n)
    return results


def search_tasks(query: str = "", status: str = "", project: str = "") -> list[Task]:
    q = query.lower()
    results = []
    for t in storage.all_tasks():
        status_match = not status or t.status == status
        project_match = not project or project.lower() in t.project.lower()
        text_match = not q or q in t.title.lower() or q in t.body.lower()
        if status_match and project_match and text_match:
            results.append(t)
    return results


def search_projects(query: str = "", status: str = "") -> list[Project]:
    q = query.lower()
    results = []
    for p in storage.all_projects():
        status_match = not status or p.status == status
        text_match = not q or q in p.title.lower() or q in p.body.lower()
        if status_match and text_match:
            results.append(p)
    return results


def all_tags() -> list[str]:
    tags: set[str] = set()
    for n in storage.all_notes():
        tags.update(n.tags)
    for t in storage.all_tasks():
        tags.update(t.tags)
    return sorted(tags)
