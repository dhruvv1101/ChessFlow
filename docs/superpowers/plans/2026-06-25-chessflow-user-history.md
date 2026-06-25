# ChessFlow User History Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist successful analyses per user with screenshot retention, history review in Streamlit, and user-scoped deletion controls.

**Architecture:** Extend the SQLite layer with a `game_history` table and helper functions, then persist history from the successful `fen_gen.py` path using the active logged-in username from the automation process environment. Update the authenticated Streamlit dashboard to render latest analysis plus saved history and offer per-entry or full-history deletion.

**Tech Stack:** Python, SQLite, Streamlit, JSON, pathlib, pytest, Werkzeug

---

## File Map

- Modify: `database.py`
- Modify: `fen_gen.py`
- Modify: `app.py`
- Modify: `mouse.py`
- Modify: `launcher.py`
- Modify: `tests/test_database.py`
- Modify: `readme.md`

## Task 1: Add History Persistence Tests

**Files:**
- Modify: `tests/test_database.py`

- [ ] Add schema, create/list, and delete tests for `game_history`
- [ ] Run targeted pytest for database helpers
- [ ] Implement only the minimal DB code to satisfy tests
- [ ] Re-run tests until green

## Task 2: Persist Successful Analysis History

**Files:**
- Modify: `fen_gen.py`
- Modify: `mouse.py`
- Modify: `launcher.py`

- [ ] Pass the active username from the logged-in UI flow into the automation subprocess chain
- [ ] On successful analysis, copy the source screenshot into user-owned history storage
- [ ] Persist the payload into SQLite without breaking the live `chess_analysis.json` flow
- [ ] Keep history-save failures non-fatal to current analysis

## Task 3: Add Streamlit History UI

**Files:**
- Modify: `app.py`

- [ ] Render the latest live analysis separately from saved history
- [ ] Add reverse-chronological history list for the logged-in user
- [ ] Add per-entry delete actions
- [ ] Add delete-all-history action with confirmation
- [ ] Render screenshot previews and move tables cleanly

## Task 4: Documentation and Verification

**Files:**
- Modify: `readme.md`

- [ ] Document that successful analyses are now saved per user
- [ ] Document where history screenshots live and how deletion works
- [ ] Run focused pytest and compileall verification
- [ ] Manually inspect DB/file cleanup behavior
