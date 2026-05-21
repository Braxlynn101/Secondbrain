"""Read/write notes as Markdown files with YAML frontmatter."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import frontmatter

from . import config
from .models import Note, Task, Project


# ── helpers ──────────────────────────────────────────────────────────────────

def _vault() -> Path:
    v = config.vault_path()
    v.mkdir(parents=True, exist_ok=True)
    return v


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]


# ── notes ─────────────────────────────────────────────────────────────────────

def notes_dir() -> Path:
    d = _vault() / "notes"
    d.mkdir(exist_ok=True)
    return d


def tasks_dir() -> Path:
    d = _vault() / "tasks"
    d.mkdir(exist_ok=True)
    return d


def projects_dir() -> Path:
    d = _vault() / "projects"
    d.mkdir(exist_ok=True)
    return d


def save_note(note: Note) -> Path:
    path = notes_dir() / f"{_slug(note.title)}-{note.id}.md"
    note.path = path
    note.updated = datetime.now().isoformat()
    post = frontmatter.Post(note.body, **note.to_frontmatter())
    path.write_text(frontmatter.dumps(post))
    return path


def save_task(task: Task) -> Path:
    path = tasks_dir() / f"{_slug(task.title)}-{task.id}.md"
    task.path = path
    task.updated = datetime.now().isoformat()
    post = frontmatter.Post(task.body, **task.to_frontmatter())
    path.write_text(frontmatter.dumps(post))
    return path


def save_project(project: Project) -> Path:
    path = projects_dir() / f"{_slug(project.title)}-{project.id}.md"
    project.path = path
    project.updated = datetime.now().isoformat()
    post = frontmatter.Post(project.body, **project.to_frontmatter())
    path.write_text(frontmatter.dumps(post))
    return path


def _load_post(path: Path) -> frontmatter.Post:
    return frontmatter.load(str(path))


def load_note(path: Path) -> Note:
    p = _load_post(path)
    return Note(
        id=p.get("id", ""),
        title=p.get("title", path.stem),
        body=p.content,
        type=p.get("type", "note"),
        tags=p.get("tags") or [],
        links=p.get("links") or [],
        created=p.get("created", ""),
        updated=p.get("updated", ""),
        path=path,
    )


def load_task(path: Path) -> Task:
    p = _load_post(path)
    return Task(
        id=p.get("id", ""),
        title=p.get("title", path.stem),
        body=p.content,
        status=p.get("status", "todo"),
        priority=p.get("priority", "medium"),
        project=p.get("project", ""),
        due=p.get("due", ""),
        tags=p.get("tags") or [],
        created=p.get("created", ""),
        updated=p.get("updated", ""),
        path=path,
    )


def load_project(path: Path) -> Project:
    p = _load_post(path)
    return Project(
        id=p.get("id", ""),
        title=p.get("title", path.stem),
        body=p.content,
        status=p.get("status", "in-progress"),
        tags=p.get("tags") or [],
        created=p.get("created", ""),
        updated=p.get("updated", ""),
        path=path,
    )


def all_notes() -> list[Note]:
    return [load_note(p) for p in sorted(notes_dir().glob("*.md"))]


def all_tasks() -> list[Task]:
    return [load_task(p) for p in sorted(tasks_dir().glob("*.md"))]


def all_projects() -> list[Project]:
    return [load_project(p) for p in sorted(projects_dir().glob("*.md"))]


def find_note(query: str) -> Note | None:
    """Find a note by id prefix or title substring."""
    for n in all_notes():
        if n.id.startswith(query) or query.lower() in n.title.lower():
            return n
    return None


def find_task(query: str) -> Task | None:
    for t in all_tasks():
        if t.id.startswith(query) or query.lower() in t.title.lower():
            return t
    return None


def delete_file(path: Path) -> None:
    if path and path.exists():
        path.unlink()
