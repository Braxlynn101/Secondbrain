# Second Brain CLI

A fast, file-based second brain for the terminal — with AI superpowers.

Everything is stored as plain Markdown files with YAML frontmatter. Git-friendly, portable, no lock-in.

## Install

```bash
pip install -e .
```

## Setup

```bash
brain init          # set vault path + Anthropic API key
# or set env var:
export ANTHROPIC_API_KEY=sk-ant-...
```

## Usage

### Notes

```bash
brain new                        # create note in $EDITOR
brain add "My idea" --body "..." # quick capture
brain add "Article" --resource   # mark as reference/resource
brain list                       # list all notes
brain list --tag python          # filter by tag
brain show <id or title>         # view a note
brain edit <id or title>         # edit in $EDITOR
brain delete <id or title>       # delete a note
brain search "machine learning"  # keyword search
```

### Tasks

```bash
brain task add "Write blog post" --priority high --due 2025-06-01 --project Blog
brain task list                  # all tasks
brain task list --status todo    # filter
brain task list --project Blog   # by project
brain task start <id>            # mark in-progress
brain task done <id>             # mark done
brain task delete <id>
```

### Projects

```bash
brain project new "Q3 Planning"
brain project list
brain project show "Q3 Planning" # shows project + its tasks
```

### AI Features (requires ANTHROPIC_API_KEY)

```bash
brain ai tag <note>              # suggest tags, optionally save with --apply
brain ai summarize <note>        # bullet-point summary
brain ai link <note>             # find related notes, save with --apply
brain ai chat                    # interactive chat grounded in your vault
```

### Config

```bash
brain config show
brain config set editor vim
brain config set ai_model claude-opus-4-7
```

## File format

Notes are Markdown files with YAML frontmatter:

```markdown
---
id: a1b2c3d4
title: How I learned to love Git
type: note
tags: [git, productivity, tools]
links: [b2c3d4e5]
created: 2025-05-21T10:00:00
updated: 2025-05-21T10:05:00
---

The first thing I noticed was...
```

Tasks and projects follow the same pattern with additional fields (`status`, `priority`, `due`, `project`).

## Vault structure

```
~/secondbrain/          ← default vault (configurable)
├── notes/
├── tasks/
└── projects/
```
