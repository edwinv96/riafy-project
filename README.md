# ExpenseIQ — Personal Expense Tracker

## How to Run

```bash
pip install flask
python app.py
```

Open http://localhost:5000

## Stack
- Backend: Python 3 + Flask
- Frontend: Vanilla HTML/CSS/JS (no build step, no npm)
- Database: expenses.json (local flat file — auto-created)

## Features Implemented
- Add / Edit / Delete expenses (Title, Amount, Category, Date, Note)
- View all expenses sorted by date (most recent first)
- Filter by category, date range, and title keyword
- Monthly summary: total spent + per-category breakdown with CSS progress bars
- Month/Year navigator: browse any past month with ← → arrows
- Export visible expenses to CSV (browser-side, no backend)
- Keyboard shortcut: press N to open Add form, Esc to cancel
- Monthly budget with 80% warning and over-budget alert (stored in localStorage)
- Undo delete with 5-second countdown toast (re-POSTs original expense)
- Daily spending sparkline (pure SVG, no library)
- Toast notifications for all actions (success/error)
- Fully responsive, dark premium UI

## What's Skipped
- Authentication / multi-user (single user, local only)
- Multi-currency (INR ₹ only)
- Deployment (runs locally)
- Automated test suite
- Pagination (fine for personal use up to ~500 records)

## Known Rough Edges
- JSON file not thread-safe under concurrent writes (not relevant for single user)
- Sparkline tooltip uses positioned div (works well on desktop, basic on mobile)
