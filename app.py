import os
from flask import Flask, render_template, request, redirect, url_for
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)


def get_connection():
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return psycopg2.connect(database_url)
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "feedback_db"),
        user=os.getenv("DB_USER", "appuser"),
        password=os.getenv("DB_PASSWORD", "secret"),
    )


@app.route("/health")
def health():
    return {"status": "ok"}, 200


@app.route("/", methods=["GET", "POST"])
def index():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    if request.method == "POST":
        course_name = request.form.get("course_name", "").strip()
        student_note = request.form.get("student_note", "").strip() or None
        rating_raw = request.form.get("rating", "5")
        comment = request.form.get("comment", "").strip()

        try:
            rating = int(rating_raw)
        except ValueError:
            rating = 0

        if course_name and comment and 1 <= rating <= 5:
            cur.execute(
                """
                INSERT INTO feedbacks (course_name, student_note, rating, comment)
                VALUES (%s, %s, %s, %s)
                """,
                (course_name, student_note, rating, comment),
            )
            conn.commit()
        cur.close()
        conn.close()
        return redirect(url_for("index"))

    cur.execute(
        """
        SELECT id, course_name, student_note, rating, comment, created_at
        FROM feedbacks
        ORDER BY created_at DESC, id DESC
        """
    )
    items = cur.fetchall()

    cur.execute(
        """
        SELECT
            COUNT(*)::int AS total_count,
            COALESCE(ROUND(AVG(rating)::numeric, 2), 0) AS avg_rating
        FROM feedbacks
        """
    )
    summary = cur.fetchone()

    cur.close()
    conn.close()

    return render_template("index.html", items=items, summary=summary)


if __name__ == "__main__":
    port = int(os.getenv("APP_PORT", "5000"))
    app.run(host="0.0.0.0", port=port)