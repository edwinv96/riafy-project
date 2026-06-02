"""ExpenseIQ — Personal Expense Tracker Backend"""

import json
import os
import uuid
from datetime import date, datetime

from flask import Flask, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "expenses.json")
VALID_CATEGORIES = {"Food", "Transport", "Shopping", "Bills", "Entertainment", "Other"}


# ── JSON helpers ──────────────────────────────────────────────────────────────

def _read_expenses():
    """Read expenses from JSON file. Auto-creates the file if missing."""
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def _write_expenses(expenses):
    """Write the full expense list to JSON file."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(expenses, f, indent=2, ensure_ascii=False)


# ── Validation ────────────────────────────────────────────────────────────────

def _validate_expense(data):
    """Validate expense fields. Returns (cleaned_data, error_message)."""
    errors = []

    # Title
    title = (data.get("title") or "").strip()
    if not title:
        errors.append("Title is required")
    elif len(title) > 100:
        errors.append("Title must be 100 characters or fewer")

    # Amount
    try:
        amount = float(data.get("amount", 0))
        if amount <= 0:
            errors.append("Amount must be greater than zero")
    except (TypeError, ValueError):
        errors.append("Amount must be a valid number")
        amount = 0

    # Category
    category = data.get("category", "")
    if category not in VALID_CATEGORIES:
        errors.append(f"Category must be one of: {', '.join(sorted(VALID_CATEGORIES))}")

    # Date
    date_str = data.get("date", "")
    if date_str:
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            errors.append("Date must be in YYYY-MM-DD format")
            date_str = date.today().isoformat()
    else:
        date_str = date.today().isoformat()

    # Note
    note = (data.get("note") or "").strip()
    if len(note) > 500:
        errors.append("Note must be 500 characters or fewer")

    if errors:
        return None, "; ".join(errors)

    return {
        "title": title,
        "amount": round(amount, 2),
        "category": category,
        "date": date_str,
        "note": note,
    }, None


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def root():
    return redirect(url_for("home"))


@app.route("/home")
def home():
    return render_template("expenseiq_homepage.html")


@app.route("/app")
def tracker():
    return render_template("index.html")


@app.route("/api/expenses", methods=["GET"])
def get_expenses():
    expenses = _read_expenses()

    # ── Year/month filtering ──
    year_param = request.args.get("year")
    month_param = request.args.get("month")
    if year_param and month_param:
        try:
            y, m = int(year_param), int(month_param)
            expenses = [
                e for e in expenses
                if _expense_in_month(e, y, m)
            ]
        except (ValueError, TypeError):
            pass

    # ── Other filters ──
    cat_filter = request.args.get("category")
    from_date = request.args.get("from")
    to_date = request.args.get("to")
    search = request.args.get("search", "").strip().lower()

    if cat_filter:
        expenses = [e for e in expenses if e["category"] == cat_filter]
    if from_date:
        expenses = [e for e in expenses if e["date"] >= from_date]
    if to_date:
        expenses = [e for e in expenses if e["date"] <= to_date]
    if search:
        expenses = [e for e in expenses if search in e["title"].lower()]

    # Sort by date descending
    expenses.sort(key=lambda e: e["date"], reverse=True)
    return jsonify(expenses)


def _expense_in_month(exp, year, month):
    """Check if an expense falls within a given year/month."""
    try:
        d = datetime.strptime(exp["date"], "%Y-%m-%d").date()
        return d.year == year and d.month == month
    except (ValueError, KeyError):
        return False


@app.route("/api/expenses", methods=["POST"])
def add_expense():
    data = request.get_json(force=True, silent=True) or {}
    cleaned, error = _validate_expense(data)
    if error:
        return jsonify({"error": error}), 400

    # Accept optional id for undo-restore (re-POST with original ID)
    provided_id = data.get("id", "")
    try:
        uuid.UUID(provided_id)
        expense_id = provided_id
    except (ValueError, AttributeError):
        expense_id = str(uuid.uuid4())

    expense = {"id": expense_id, **cleaned}
    expenses = _read_expenses()
    expenses.append(expense)
    _write_expenses(expenses)
    return jsonify(expense), 201


@app.route("/api/expenses/<expense_id>", methods=["PUT"])
def update_expense(expense_id):
    data = request.get_json(force=True, silent=True) or {}
    cleaned, error = _validate_expense(data)
    if error:
        return jsonify({"error": error}), 400

    expenses = _read_expenses()
    for i, exp in enumerate(expenses):
        if exp["id"] == expense_id:
            expenses[i] = {"id": expense_id, **cleaned}
            _write_expenses(expenses)
            return jsonify(expenses[i])
    return jsonify({"error": "Expense not found"}), 404


@app.route("/api/expenses/<expense_id>", methods=["DELETE"])
def delete_expense(expense_id):
    expenses = _read_expenses()
    new_list = [e for e in expenses if e["id"] != expense_id]
    if len(new_list) == len(expenses):
        return jsonify({"error": "Expense not found"}), 404
    _write_expenses(new_list)
    return jsonify({"deleted": True})


@app.route("/api/summary", methods=["GET"])
def summary():
    today = date.today()

    # Accept optional year/month params, default to current month
    year_param = request.args.get("year")
    month_param = request.args.get("month")
    try:
        year = int(year_param) if year_param else today.year
        month = int(month_param) if month_param else today.month
    except (ValueError, TypeError):
        year, month = today.year, today.month

    month_str = date(year, month, 1).strftime("%B %Y")  # e.g. "June 2026"

    expenses = _read_expenses()
    breakdown = {cat: 0.0 for cat in sorted(VALID_CATEGORIES)}
    total = 0.0

    for exp in expenses:
        try:
            d = datetime.strptime(exp["date"], "%Y-%m-%d").date()
        except (ValueError, KeyError):
            continue
        if d.year == year and d.month == month:
            amt = float(exp.get("amount", 0))
            total += amt
            cat = exp.get("category", "Other")
            if cat in breakdown:
                breakdown[cat] += amt

    # Round values
    total = round(total, 2)
    breakdown = {k: round(v, 2) for k, v in breakdown.items()}

    return jsonify({"month": month_str, "total": total, "breakdown": breakdown})


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True, port=5000)
