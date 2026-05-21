"""Core data models — thin wrappers around frontmatter dicts."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Literal


NoteType = Literal["note", "resource", "task", "project"]
TaskStatus = Literal["todo", "in-progress", "done", "cancelled"]
Priority = Literal["low", "medium", "high"]


@dataclass
class Note:
    id: str
    title: str
    body: str
    type: NoteType = "note"
    tags: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    created: str = field(default_factory=lambda: datetime.now().isoformat())
    updated: str = field(default_factory=lambda: datetime.now().isoformat())
    path: Path | None = None

    @staticmethod
    def new_id() -> str:
        return uuid.uuid4().hex[:8]

    def to_frontmatter(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "type": self.type,
            "tags": self.tags,
            "links": self.links,
            "created": self.created,
            "updated": self.updated,
        }


@dataclass
class Task:
    id: str
    title: str
    body: str = ""
    status: TaskStatus = "todo"
    priority: Priority = "medium"
    project: str = ""
    due: str = ""
    tags: list[str] = field(default_factory=list)
    created: str = field(default_factory=lambda: datetime.now().isoformat())
    updated: str = field(default_factory=lambda: datetime.now().isoformat())
    path: Path | None = None

    @staticmethod
    def new_id() -> str:
        return uuid.uuid4().hex[:8]

    def to_frontmatter(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "type": "task",
            "status": self.status,
            "priority": self.priority,
            "project": self.project,
            "due": self.due,
            "tags": self.tags,
            "created": self.created,
            "updated": self.updated,
        }


@dataclass
class Project:
    id: str
    title: str
    body: str = ""
    status: TaskStatus = "in-progress"
    tags: list[str] = field(default_factory=list)
    created: str = field(default_factory=lambda: datetime.now().isoformat())
    updated: str = field(default_factory=lambda: datetime.now().isoformat())
    path: Path | None = None

    @staticmethod
    def new_id() -> str:
        return uuid.uuid4().hex[:8]

    def to_frontmatter(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "type": "project",
            "status": self.status,
            "tags": self.tags,
            "created": self.created,
            "updated": self.updated,
        }
