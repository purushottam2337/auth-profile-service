from ..database import get_db

# Column names are fixed here, so user input can never become part of the SQL text.
FIELDS = ("full_name", "bio", "phone", "location", "date_of_birth", "website")


def find_by_user_id(user_id):
    row = get_db().execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def create(user_id, data):
    columns = ", ".join(("user_id", *FIELDS))
    placeholders = ", ".join("?" * (len(FIELDS) + 1))
    db = get_db()
    with db:
        db.execute(
            f"INSERT INTO profiles ({columns}) VALUES ({placeholders})",
            (user_id, *(data.get(field) for field in FIELDS)),
        )
    return find_by_user_id(user_id)


def update(user_id, changes):
    names = [field for field in FIELDS if field in changes]
    assignments = ", ".join(f"{name} = ?" for name in names)
    db = get_db()
    with db:
        db.execute(
            f"UPDATE profiles SET {assignments}, "
            "updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE user_id = ?",
            (*(changes[name] for name in names), user_id),
        )
    return find_by_user_id(user_id)
