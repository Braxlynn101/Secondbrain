"""CLI entry point — `brain` command."""
from __future__ import annotations

import subprocess
import tempfile
import os
from pathlib import Path
from typing import Optional

import typer
from rich import print as rprint
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt

from . import config, storage, search
from .models import Note, Task, Project

app = typer.Typer(
    name="brain",
    help="Your CLI second brain — knowledge management + tasks + AI.",
    no_args_is_help=True,
)
task_app = typer.Typer(help="Manage tasks.", no_args_is_help=True)
project_app = typer.Typer(help="Manage projects.", no_args_is_help=True)
ai_app = typer.Typer(help="AI-powered features.", no_args_is_help=True)
config_app = typer.Typer(help="Configure brain.", no_args_is_help=True)

app.add_typer(task_app, name="task")
app.add_typer(project_app, name="project")
app.add_typer(ai_app, name="ai")
app.add_typer(config_app, name="config")

console = Console()


# ── helpers ───────────────────────────────────────────────────────────────────

def _open_editor(initial: str = "") -> str:
    cfg = config.load()
    editor = cfg.get("editor", os.environ.get("EDITOR", "nano"))
    with tempfile.NamedTemporaryFile(suffix=".md", mode="w", delete=False) as f:
        f.write(initial)
        tmp = f.name
    subprocess.call([editor, tmp])
    text = Path(tmp).read_text()
    os.unlink(tmp)
    return text


def _note_table(notes: list[Note], title: str = "Notes") -> Table:
    t = Table(title=title, show_lines=False)
    t.add_column("ID", style="dim", width=10)
    t.add_column("Title", style="bold")
    t.add_column("Tags", style="cyan")
    t.add_column("Updated", style="dim", width=12)
    for n in notes:
        t.add_row(
            n.id,
            n.title,
            ", ".join(n.tags),
            n.updated[:10] if n.updated else "",
        )
    return t


def _task_table(tasks: list[Task], title: str = "Tasks") -> Table:
    STATUS_STYLE = {
        "todo": "yellow",
        "in-progress": "blue",
        "done": "green",
        "cancelled": "dim",
    }
    PRIORITY_STYLE = {"high": "red", "medium": "yellow", "low": "dim"}
    t = Table(title=title, show_lines=False)
    t.add_column("ID", style="dim", width=10)
    t.add_column("Title", style="bold")
    t.add_column("Status", width=12)
    t.add_column("Priority", width=10)
    t.add_column("Project", style="cyan")
    t.add_column("Due", style="dim", width=12)
    for task in tasks:
        st = task.status
        pr = task.priority
        t.add_row(
            task.id,
            task.title,
            f"[{STATUS_STYLE.get(st, '')}]{st}[/]",
            f"[{PRIORITY_STYLE.get(pr, '')}]{pr}[/]",
            task.project,
            task.due,
        )
    return t


# ── init ──────────────────────────────────────────────────────────────────────

@app.command()
def init(
    vault: Optional[str] = typer.Option(None, help="Path for the vault directory"),
):
    """Initialize or re-configure your brain vault."""
    cfg = config.load()
    if vault:
        cfg["vault"] = vault
    else:
        cfg["vault"] = Prompt.ask("Vault path", default=cfg["vault"])
    api_key = Prompt.ask("Anthropic API key (leave blank to use env var)", default="", password=True)
    if api_key:
        cfg["anthropic_api_key"] = api_key
    config.save(cfg)
    Path(cfg["vault"]).mkdir(parents=True, exist_ok=True)
    rprint(f"[green]Brain initialized.[/green] Vault at [bold]{cfg['vault']}[/bold]")


# ── notes ─────────────────────────────────────────────────────────────────────

@app.command()
def new(
    title: Optional[str] = typer.Argument(None, help="Note title"),
    tag: Optional[list[str]] = typer.Option(None, "--tag", "-t", help="Tag(s)"),
    resource: bool = typer.Option(False, "--resource", "-r", help="Mark as resource/reference"),
):
    """Create a new note (opens $EDITOR)."""
    if not title:
        title = Prompt.ask("Title")
    note_type = "resource" if resource else "note"
    template = f"# {title}\n\n"
    body = _open_editor(template)
    body = body.lstrip(f"# {title}\n").strip()
    note = Note(
        id=Note.new_id(),
        title=title,
        body=body,
        type=note_type,
        tags=list(tag) if tag else [],
    )
    path = storage.save_note(note)
    rprint(f"[green]Saved[/green] [{note.id}] [bold]{note.title}[/bold] → {path}")


@app.command()
def add(
    title: str = typer.Argument(..., help="Note title"),
    body: str = typer.Option("", "--body", "-b", help="Note body"),
    tag: Optional[list[str]] = typer.Option(None, "--tag", "-t"),
    resource: bool = typer.Option(False, "--resource", "-r"),
):
    """Quick-add a note without opening an editor."""
    note = Note(
        id=Note.new_id(),
        title=title,
        body=body,
        type="resource" if resource else "note",
        tags=list(tag) if tag else [],
    )
    path = storage.save_note(note)
    rprint(f"[green]Saved[/green] [{note.id}] [bold]{note.title}[/bold] → {path}")


@app.command("list")
def list_notes(
    tag: Optional[str] = typer.Option(None, "--tag", "-t", help="Filter by tag"),
    query: Optional[str] = typer.Argument(None, help="Search query"),
):
    """List notes, optionally filtered by tag or search query."""
    notes = search.search_notes(query or "", tag or "")
    if not notes:
        rprint("[dim]No notes found.[/dim]")
        raise typer.Exit()
    console.print(_note_table(notes))


@app.command()
def show(
    query: str = typer.Argument(..., help="Note id or title substring"),
):
    """Show a note's full content."""
    note = storage.find_note(query)
    if not note:
        rprint(f"[red]Note not found:[/red] {query}")
        raise typer.Exit(1)
    console.print(Panel(
        Markdown(f"# {note.title}\n\n{note.body}"),
        title=f"[bold]{note.id}[/bold]  {note.type}",
        subtitle=f"tags: {', '.join(note.tags) or 'none'}  |  updated: {note.updated[:10]}",
    ))


@app.command()
def edit(
    query: str = typer.Argument(..., help="Note id or title substring"),
):
    """Edit a note in $EDITOR."""
    note = storage.find_note(query)
    if not note:
        rprint(f"[red]Note not found:[/red] {query}")
        raise typer.Exit(1)
    new_body = _open_editor(f"# {note.title}\n\n{note.body}")
    new_body = new_body.lstrip(f"# {note.title}\n").strip()
    note.body = new_body
    storage.save_note(note)
    rprint(f"[green]Updated[/green] [{note.id}] [bold]{note.title}[/bold]")


@app.command("delete")
def delete_note(
    query: str = typer.Argument(..., help="Note id or title substring"),
    yes: bool = typer.Option(False, "--yes", "-y"),
):
    """Delete a note."""
    note = storage.find_note(query)
    if not note:
        rprint(f"[red]Note not found:[/red] {query}")
        raise typer.Exit(1)
    if not yes:
        typer.confirm(f"Delete '{note.title}'?", abort=True)
    storage.delete_file(note.path)
    rprint(f"[red]Deleted[/red] [{note.id}] {note.title}")


@app.command(name="search")
def search_cmd(
    query: str = typer.Argument(..., help="Search query"),
    tag: Optional[str] = typer.Option(None, "--tag", "-t"),
):
    """Search notes by keyword."""
    notes = search.search_notes(query, tag or "")
    if not notes:
        rprint(f"[dim]No results for '{query}'[/dim]")
        raise typer.Exit()
    console.print(_note_table(notes, title=f"Results for '{query}'"))


# ── tasks ─────────────────────────────────────────────────────────────────────

@task_app.command("add")
def task_add(
    title: str = typer.Argument(...),
    body: str = typer.Option("", "--body", "-b"),
    priority: str = typer.Option("medium", "--priority", "-p", help="low|medium|high"),
    project: str = typer.Option("", "--project"),
    due: str = typer.Option("", "--due", help="YYYY-MM-DD"),
    tag: Optional[list[str]] = typer.Option(None, "--tag", "-t"),
):
    """Add a new task."""
    task = Task(
        id=Task.new_id(),
        title=title,
        body=body,
        priority=priority,
        project=project,
        due=due,
        tags=list(tag) if tag else [],
    )
    path = storage.save_task(task)
    rprint(f"[green]Task added[/green] [{task.id}] [bold]{task.title}[/bold]")


@task_app.command("list")
def task_list(
    status: Optional[str] = typer.Option(None, "--status", "-s", help="todo|in-progress|done"),
    project: Optional[str] = typer.Option(None, "--project"),
    query: Optional[str] = typer.Argument(None),
):
    """List tasks."""
    tasks = search.search_tasks(query or "", status or "", project or "")
    if not tasks:
        rprint("[dim]No tasks found.[/dim]")
        raise typer.Exit()
    console.print(_task_table(tasks))


@task_app.command("done")
def task_done(
    query: str = typer.Argument(..., help="Task id or title"),
):
    """Mark a task as done."""
    task = storage.find_task(query)
    if not task:
        rprint(f"[red]Task not found:[/red] {query}")
        raise typer.Exit(1)
    task.status = "done"
    storage.save_task(task)
    rprint(f"[green]Done[/green] [{task.id}] {task.title}")


@task_app.command("start")
def task_start(
    query: str = typer.Argument(..., help="Task id or title"),
):
    """Mark a task as in-progress."""
    task = storage.find_task(query)
    if not task:
        rprint(f"[red]Task not found:[/red] {query}")
        raise typer.Exit(1)
    task.status = "in-progress"
    storage.save_task(task)
    rprint(f"[blue]In progress[/blue] [{task.id}] {task.title}")


@task_app.command("delete")
def task_delete(
    query: str = typer.Argument(...),
    yes: bool = typer.Option(False, "--yes", "-y"),
):
    """Delete a task."""
    task = storage.find_task(query)
    if not task:
        rprint(f"[red]Task not found:[/red] {query}")
        raise typer.Exit(1)
    if not yes:
        typer.confirm(f"Delete task '{task.title}'?", abort=True)
    storage.delete_file(task.path)
    rprint(f"[red]Deleted[/red] [{task.id}] {task.title}")


# ── projects ──────────────────────────────────────────────────────────────────

@project_app.command("new")
def project_new(
    title: str = typer.Argument(...),
    tag: Optional[list[str]] = typer.Option(None, "--tag", "-t"),
):
    """Create a new project."""
    body = _open_editor(f"# {title}\n\n## Goal\n\n## Tasks\n\n")
    project = Project(
        id=Project.new_id(),
        title=title,
        body=body,
        tags=list(tag) if tag else [],
    )
    path = storage.save_project(project)
    rprint(f"[green]Project created[/green] [{project.id}] [bold]{project.title}[/bold] → {path}")


@project_app.command("list")
def project_list(
    status: Optional[str] = typer.Option(None, "--status", "-s"),
):
    """List projects."""
    projects = search.search_projects(status=status or "")
    if not projects:
        rprint("[dim]No projects found.[/dim]")
        raise typer.Exit()
    t = Table(title="Projects")
    t.add_column("ID", style="dim", width=10)
    t.add_column("Title", style="bold")
    t.add_column("Status", width=14)
    t.add_column("Tags", style="cyan")
    for p in projects:
        t.add_row(p.id, p.title, p.status, ", ".join(p.tags))
    console.print(t)


@project_app.command("show")
def project_show(query: str = typer.Argument(...)):
    """Show a project and its tasks."""
    projects = search.search_projects(query)
    if not projects:
        rprint(f"[red]Project not found:[/red] {query}")
        raise typer.Exit(1)
    p = projects[0]
    tasks = search.search_tasks(project=p.title)
    console.print(Panel(
        Markdown(f"# {p.title}\n\n{p.body}"),
        title=f"[bold]{p.id}[/bold]  project",
        subtitle=f"status: {p.status}  |  tags: {', '.join(p.tags) or 'none'}",
    ))
    if tasks:
        console.print(_task_table(tasks, title=f"Tasks for {p.title}"))


# ── AI ────────────────────────────────────────────────────────────────────────

@ai_app.command("tag")
def ai_tag(
    query: str = typer.Argument(..., help="Note id or title"),
    apply: bool = typer.Option(False, "--apply", "-a", help="Save tags to note"),
):
    """Auto-tag a note using AI."""
    from . import ai
    note = storage.find_note(query)
    if not note:
        rprint(f"[red]Note not found:[/red] {query}")
        raise typer.Exit(1)
    with console.status("Thinking..."):
        existing = search.all_tags()
        tags = ai.suggest_tags(note, existing)
    rprint(f"Suggested tags: [cyan]{', '.join(tags)}[/cyan]")
    if apply or typer.confirm("Apply these tags?"):
        note.tags = tags
        storage.save_note(note)
        rprint("[green]Tags saved.[/green]")


@ai_app.command("summarize")
def ai_summarize(
    query: str = typer.Argument(..., help="Note id or title"),
):
    """Summarize a note using AI."""
    from . import ai
    note = storage.find_note(query)
    if not note:
        rprint(f"[red]Note not found:[/red] {query}")
        raise typer.Exit(1)
    with console.status("Summarizing..."):
        summary = ai.summarize(note)
    console.print(Panel(Markdown(summary), title=f"Summary — {note.title}"))


@ai_app.command("link")
def ai_link(
    query: str = typer.Argument(..., help="Note id or title"),
    top: int = typer.Option(5, "--top", "-n", help="Number of related notes"),
    apply: bool = typer.Option(False, "--apply", "-a", help="Save links to note"),
):
    """Find related notes using AI."""
    from . import ai
    note = storage.find_note(query)
    if not note:
        rprint(f"[red]Note not found:[/red] {query}")
        raise typer.Exit(1)
    candidates = [n for n in storage.all_notes() if n.id != note.id]
    if not candidates:
        rprint("[dim]No other notes to compare.[/dim]")
        raise typer.Exit()
    with console.status("Finding related notes..."):
        related = ai.find_related(note, candidates, top_k=top)
    rprint(f"\nTop {len(related)} related notes for [bold]{note.title}[/bold]:\n")
    for r in related:
        rprint(f"  • [{r.id}] [bold]{r.title}[/bold]  [dim]{', '.join(r.tags)}[/dim]")
    if apply and related:
        note.links = [r.id for r in related]
        storage.save_note(note)
        rprint("[green]Links saved.[/green]")


@ai_app.command("chat")
def ai_chat():
    """Chat with your entire note vault using AI."""
    from . import ai
    notes = storage.all_notes()
    rprint(f"[dim]Loaded {len(notes)} notes into context.[/dim]")
    rprint("[bold]Chat with your second brain[/bold] — type [dim]exit[/dim] or [dim]quit[/dim] to stop.\n")
    session = ai.ChatSession(notes)
    while True:
        try:
            user_input = Prompt.ask("[bold cyan]You[/bold cyan]")
        except (EOFError, KeyboardInterrupt):
            break
        if user_input.lower() in ("exit", "quit", "q"):
            break
        with console.status("Thinking..."):
            reply = session.send(user_input)
        console.print(Panel(Markdown(reply), title="[bold green]Brain[/bold green]", border_style="green"))


# ── config ────────────────────────────────────────────────────────────────────

@config_app.command("show")
def config_show():
    """Show current configuration."""
    cfg = config.load()
    t = Table(title="Configuration")
    t.add_column("Key", style="bold")
    t.add_column("Value")
    for k, v in cfg.items():
        display = "***" if k == "anthropic_api_key" and v else (v or "[dim]not set[/dim]")
        t.add_row(k, str(display))
    console.print(t)


@config_app.command("set")
def config_set(
    key: str = typer.Argument(...),
    value: str = typer.Argument(...),
):
    """Set a config value."""
    cfg = config.load()
    cfg[key] = value
    config.save(cfg)
    rprint(f"[green]Set[/green] {key} = {value if key != 'anthropic_api_key' else '***'}")


if __name__ == "__main__":
    app()
