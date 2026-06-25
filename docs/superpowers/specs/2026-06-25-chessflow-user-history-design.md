# ChessFlow User History Design

## Goal

Add per-user analysis history so each ChessFlow user can review prior successful captures, including:

- the screenshot used for OCR
- the detected analysis payload
- timestamps and a compact summary
- user-controlled deletion of one entry or all of their saved data

The feature should be implemented in a way that keeps user-owned data separate from transient runtime files and raises the code quality of persistence and auth handling.

## Scope

This design covers:

- SQLite-backed history storage per user
- screenshot retention for successful analyses
- user-scoped listing and deletion in Streamlit
- cleanup of stored screenshots when history is deleted
- modest hardening of auth/database code while preserving existing local login behavior

This design does not cover:

- cloud sync
- multi-device accounts
- advanced analytics dashboards
- storing failed OCR or failed engine attempts

## Product Behavior

History is written only for successful analyses.

Each saved entry contains:

- user identity
- created timestamp
- screenshot path
- current-side FEN and flipped-side FEN
- best-move payloads
- future-move payloads

The Streamlit UI should let a logged-in user:

- see the latest analysis as today
- review prior saved analyses in reverse chronological order
- expand an entry for detailed moves and screenshot preview
- delete a single entry
- delete all saved history for their account

If a screenshot file is missing, the history entry should still render its move data and show a clear note that the image is unavailable.

## Persistence Model

Extend the SQLite database with a `game_history` table.

Suggested columns:

- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `user_id INTEGER NOT NULL`
- `created_at TEXT NOT NULL`
- `screenshot_path TEXT NOT NULL`
- `current_fen TEXT NOT NULL`
- `flipped_fen TEXT NOT NULL`
- `current_best_moves TEXT NOT NULL`
- `current_future_moves TEXT NOT NULL`
- `flipped_best_moves TEXT NOT NULL`
- `flipped_future_moves TEXT NOT NULL`
- `summary TEXT NOT NULL`

JSON-like move lists are stored as serialized JSON strings because SQLite is already used and the current app is local-first.

## File Ownership Model

Separate runtime scratch files from saved history.

Runtime scratch files remain:

- `data/chess_analysis.json`
- `data/latest_screen.json`
- `data/ready.flag`
- `assets/moves/<n>.png`

Saved per-user history screenshots move into:

- `data/history/<username>/...`

This keeps user-owned assets scoped and makes delete flows predictable.

## Save Flow

1. `screen_shot.py` captures the board screenshot into the transient moves folder.
2. `fen_gen.py` runs OCR and Stockfish analysis.
3. On success, `fen_gen.py` checks the active logged-in user from process environment.
4. If an active user is present, the analysis payload and a copy of the screenshot are persisted into SQLite and `data/history/<username>/`.
5. `data/chess_analysis.json` remains the latest-session payload for the live UI.

If no active user is present, the live analysis still works, but no history row is written.

## Streamlit UI

The current single-page dashboard can support this without a full redesign.

Add a new authenticated section:

- `Latest Analysis`
- `Past Analyses`

For past analyses:

- each entry shows timestamp and summary
- an expander reveals screenshot preview, FEN values, best moves, and future lines
- each entry has a delete button
- the section also includes a delete-all-history action guarded by an explicit confirmation checkbox/button pair

## Reliability and Security Improvements

While implementing history, tighten the persistence layer:

- centralize SQLite connection creation
- use explicit transactions for create/delete operations
- keep password hashing in one place
- avoid showing raw config paths or secrets in UI messages
- ensure file deletion is best-effort but does not corrupt DB state

The project already uses Werkzeug hashes; keep that but standardize the helper boundaries so auth and history queries are not spread across the UI.

## Error Handling

History persistence must not break live analysis.

Rules:

- if history save fails, still write `data/chess_analysis.json`
- surface a non-fatal warning in the analysis payload when possible
- if DB delete succeeds but file delete fails, report partial cleanup clearly and continue
- if file delete succeeds but DB delete fails, roll back the transaction where possible

## Testing Strategy

Automated tests:

- schema init creates `game_history`
- save history record persists JSON payload and screenshot copy
- list history returns newest-first rows for one user only
- delete one history row removes both DB row and screenshot file
- delete all history removes only the current user's rows/files

Manual verification:

- log in as user A and create two successful analyses
- confirm both show in history
- log in as user B and confirm user A history is not visible
- delete one entry and confirm the screenshot file disappears
- delete all history and confirm the section is empty

## Success Criteria

- successful analyses are saved per user
- history includes both moves and screenshot
- users can delete one entry or all saved entries from the Streamlit UI
- saved data is isolated by user
- persistence code is more structured and reliable than the previous scattered ad hoc flow
