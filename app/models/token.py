import time

from ..database import get_db


def revoke(jti, expires_at):
    db = get_db()
    with db:
        # Expired tokens are rejected anyway, so old rows can be cleaned up.
        db.execute("DELETE FROM revoked_tokens WHERE expires_at < ?", (int(time.time()),))
        db.execute(
            "INSERT OR IGNORE INTO revoked_tokens (jti, expires_at) VALUES (?, ?)",
            (jti, expires_at),
        )


def is_revoked(jti):
    row = get_db().execute("SELECT 1 FROM revoked_tokens WHERE jti = ?", (jti,)).fetchone()
    return row is not None
