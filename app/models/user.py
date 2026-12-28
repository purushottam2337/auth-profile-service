from ..database import get_db


def create(email, password_hash):
    db = get_db()
    with db:
        cursor = db.execute(
            "INSERT INTO users (email, password_hash) VALUES (?, ?)", (email, password_hash)
        )
    return find_by_id(cursor.lastrowid)


def find_by_email(email):
    return get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def find_by_id(user_id):
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def to_public(row):
    """Only these fields are ever sent to clients (never password_hash)."""
    return {"id": row["id"], "email": row["email"], "created_at": row["created_at"]}
