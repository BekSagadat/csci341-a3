import os
from pathlib import Path
from sqlalchemy import create_engine, text

# Update password if needed, or set DATABASE_URL in your environment
DATABASE_URL = os.getenv(
    "postgres",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/csci341_a3",
)

engine = create_engine(DATABASE_URL, future=True)
BASE_DIR = Path(__file__).resolve().parent


def execute_sql_file(filename: str) -> None:
    """Execute a multi-statement .sql file cleanly using the underlying DBAPI connection."""
    sql_script = (BASE_DIR / filename).read_text(encoding="utf-8")
    raw_conn = engine.raw_connection()
    try:
        with raw_conn.cursor() as cur:
            cur.execute(sql_script)
        raw_conn.commit()
    except Exception:
        raw_conn.rollback()
        raise
    finally:
        raw_conn.close()


def restore_seed_data() -> None:
    """Reset schema and re-populate initial seed dataset between independent mutations."""
    execute_sql_file("schema.sql")
    execute_sql_file("seed.sql")


def print_header(task_label: str, description: str) -> None:
    print("\n" + "=" * 80)
    print(f"TASK {task_label}: {description}")
    print("=" * 80)


def run_and_print_select(conn, sql_str: str, params: dict | None = None, subtitle: str | None = None) -> None:
    if subtitle:
        print(f"\n--- {subtitle} ---")
    print("SQL:")
    print(sql_str.strip())
    if params:
        print(f"Parameters: {params}")

    result = conn.execute(text(sql_str), params or {})
    columns = list(result.keys())
    rows = result.fetchall()

    print(f"Rows returned: {len(rows)}")
    if not rows:
        return

    widths = [
        max(len(str(col)), *(len(str(row[i])) for row in rows))
        for i, col in enumerate(columns)
    ]
    header_line = " | ".join(str(col).ljust(widths[i]) for i, col in enumerate(columns))
    sep_line = "-+-".join("-" * widths[i] for i in range(len(columns)))
    print(header_line)
    print(sep_line)
    for row in rows:
        print(" | ".join(str(row[i]).ljust(widths[i]) for i in range(len(columns))))


# ==============================================================================
# TASK 1: Create statements
# ==============================================================================
def task_1_create_tables() -> None:
    print_header("1", "Create all tables and constraints from schema.sql")
    execute_sql_file("schema.sql")
    print("Executed schema.sql successfully.")

    with engine.connect() as conn:
        run_and_print_select(
            conn,
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
            ORDER BY table_name;
            """,
            subtitle="Created Base Tables",
        )


# ==============================================================================
# TASK 2: Insert statements
# ==============================================================================
def task_2_insert_seed_data() -> None:
    print_header("2", "Populate database from seed.sql and display table row counts")
    execute_sql_file("seed.sql")
    print("Executed seed.sql successfully.")

    tables = [
        "app_user",
        "author",
        "author_research_area",
        "reviewer",
        "reviewer_expertise",
        "conference",
        "conference_host",
        "conference_reviewer",
        "track",
        "conference_session",
        "paper",
        "paper_keyword",
        "paper_author",
        "paper_version",
        "review",
    ]
    count_union = "\nUNION ALL\n".join(
        f"SELECT '{t}' AS table_name, COUNT(*) AS row_count FROM {t}" for t in tables
    ) + "\nORDER BY table_name;"

    with engine.connect() as conn:
        run_and_print_select(conn, count_union, subtitle="Seed Dataset Row Counts")


# ==============================================================================
# TASK 3: Update statements
# ==============================================================================
def task_3_1_update_arman_phone() -> None:
    print_header("3.1", "Update Arman Armanov's phone number to +77773414141")
    params = {"email": "arman.armanov@example.com", "new_phone": "+77773414141"}
    select_sql = """
        SELECT user_id, given_name, surname, email, phone_number
        FROM app_user
        WHERE email = :email;
    """
    update_sql = """
        UPDATE app_user
        SET phone_number = :new_phone
        WHERE email = :email;
    """

    with engine.begin() as conn:
        run_and_print_select(conn, select_sql, {"email": params["email"]}, "BEFORE UPDATE")
        print("\nSQL:")
        print(update_sql.strip())
        print(f"Parameters: {params}")
        res = conn.execute(text(update_sql), params)
        print(f"Rows affected: {res.rowcount}")
        run_and_print_select(conn, select_sql, {"email": params["email"]}, "AFTER UPDATE")

    restore_seed_data()
    print("\n[Restored initial seed dataset]")


def task_3_2_extend_review_deadlines() -> None:
    print_header("3.2", "Conditionally extend conference review deadlines (+7 days Astana, +3 days otherwise)")
    params = {"target_city": "Astana"}
    select_sql = """
        SELECT conference_id, acronym, city, review_deadline
        FROM conference
        ORDER BY conference_id;
    """
    update_sql = """
        UPDATE conference
        SET review_deadline = CASE
            WHEN city = :target_city THEN (review_deadline + INTERVAL '7 days')::date
            ELSE (review_deadline + INTERVAL '3 days')::date
        END;
    """

    with engine.begin() as conn:
        run_and_print_select(conn, select_sql, subtitle="BEFORE UPDATE")
        print("\nSQL:")
        print(update_sql.strip())
        print(f"Parameters: {params}")
        res = conn.execute(text(update_sql), params)
        print(f"Rows affected: {res.rowcount}")
        run_and_print_select(conn, select_sql, subtitle="AFTER UPDATE")

    restore_seed_data()
    print("\n[Restored initial seed dataset]")


# ==============================================================================
# TASK 4: Delete statements
# ==============================================================================
def task_4_1_delete_amina_withdrawn_papers() -> None:
    print_header("4.1", "Delete withdrawn papers where Amina Aminova is corresponding author")
    params = {"email": "amina.aminova@example.com", "status": "withdrawn"}

    papers_sql = """
        SELECT p.paper_id, p.title, p.status, u.email AS corresponding_author
        FROM paper p
        JOIN paper_author pa ON pa.paper_id = p.paper_id AND pa.is_corresponding = TRUE
        JOIN app_user u ON u.user_id = pa.author_id
        ORDER BY p.paper_id;
    """
    counts_sql = """
        SELECT
            (SELECT COUNT(*) FROM app_user)      AS users,
            (SELECT COUNT(*) FROM conference)    AS conferences,
            (SELECT COUNT(*) FROM track)         AS tracks,
            (SELECT COUNT(*) FROM paper)         AS papers,
            (SELECT COUNT(*) FROM paper_author)  AS paper_authors,
            (SELECT COUNT(*) FROM paper_keyword) AS paper_keywords,
            (SELECT COUNT(*) FROM paper_version) AS paper_versions,
            (SELECT COUNT(*) FROM review)        AS reviews;
    """
    delete_sql = """
        DELETE FROM paper
        WHERE status = :status
          AND paper_id IN (
              SELECT pa.paper_id
              FROM paper_author pa
              JOIN app_user u ON u.user_id = pa.author_id
              WHERE u.email = :email
                AND pa.is_corresponding = TRUE
          );
    """

    with engine.begin() as conn:
        run_and_print_select(conn, papers_sql, subtitle="BEFORE DELETE (Papers)")
        run_and_print_select(conn, counts_sql, subtitle="BEFORE DELETE (Table Counts)")
        print("\nSQL:")
        print(delete_sql.strip())
        print(f"Parameters: {params}")
        res = conn.execute(text(delete_sql), params)
        print(f"Papers deleted: {res.rowcount} (dependent rows removed via ON DELETE CASCADE)")
        run_and_print_select(conn, papers_sql, subtitle="AFTER DELETE (Papers)")
        run_and_print_select(conn, counts_sql, subtitle="AFTER DELETE (Table Counts)")

    restore_seed_data()
    print("\n[Restored initial seed dataset]")


def task_4_2_delete_empty_astana_sessions() -> None:
    print_header("4.2", "Delete empty sessions belonging to conferences held in Astana")
    params = {"city": "Astana"}

    sessions_sql = """
        SELECT cs.session_id, cs.title, c.acronym, c.city, COUNT(p.paper_id) AS assigned_papers
        FROM conference_session cs
        JOIN conference c ON c.conference_id = cs.conference_id
        LEFT JOIN paper p ON p.session_id = cs.session_id
        GROUP BY cs.session_id, cs.title, c.acronym, c.city
        ORDER BY cs.session_id;
    """
    delete_sql = """
        DELETE FROM conference_session cs
        USING conference c
        WHERE cs.conference_id = c.conference_id
          AND c.city = :city
          AND NOT EXISTS (
              SELECT 1
              FROM paper p
              WHERE p.session_id = cs.session_id
          );
    """

    with engine.begin() as conn:
        run_and_print_select(conn, sessions_sql, subtitle="BEFORE DELETE (Sessions)")
        print("\nSQL:")
        print(delete_sql.strip())
        print(f"Parameters: {params}")
        res = conn.execute(text(delete_sql), params)
        print(f"Sessions deleted: {res.rowcount}")
        run_and_print_select(conn, sessions_sql, subtitle="AFTER DELETE (Sessions)")

    restore_seed_data()
    print("\n[Restored initial seed dataset]")


# ==============================================================================
# TASK 5: Simple queries
# ==============================================================================
def task_5_simple_queries() -> None:
    with engine.connect() as conn:
        print_header("5.1", "Accepted papers with corresponding author, track, and conference")
        run_and_print_select(
            conn,
            """
            SELECT
                p.paper_id,
                p.title,
                u.given_name || ' ' || u.surname AS corresponding_author_name,
                u.email AS corresponding_author_email,
                t.name AS track_name,
                c.conference_id,
                c.acronym AS conference_acronym
            FROM paper p
            JOIN paper_author pa ON pa.paper_id = p.paper_id AND pa.is_corresponding = TRUE
            JOIN app_user u ON u.user_id = pa.author_id
            JOIN track t ON t.track_id = p.track_id
            JOIN conference c ON c.conference_id = t.conference_id
            WHERE p.status = :status
            ORDER BY p.paper_id;
            """,
            {"status": "accepted"},
        )

        print_header("5.2", "Papers whose abstract contains 'machine learning' (case-insensitive)")
        run_and_print_select(
            conn,
            """
            SELECT paper_id, title
            FROM paper
            WHERE abstract ILIKE :pattern
            ORDER BY paper_id;
            """,
            {"pattern": "%machine learning%"},
        )

        print_header("5.3", "Versions for a selected paper ordered highest to lowest")
        run_and_print_select(
            conn,
            """
            SELECT version_no, file_location, uploaded_at
            FROM paper_version
            WHERE paper_id = :paper_id
            ORDER BY version_no DESC;
            """,
            {"paper_id": 1},
        )

        print_header("5.4", "Pool reviewers in a conference with 'Databases' expertise and >= 3 years experience")
        run_and_print_select(
            conn,
            """
            SELECT DISTINCT
                r.reviewer_id,
                u.given_name || ' ' || u.surname AS full_name,
                u.email
            FROM conference_reviewer cr
            JOIN reviewer r ON r.reviewer_id = cr.reviewer_id
            JOIN app_user u ON u.user_id = r.reviewer_id
            JOIN reviewer_expertise re ON re.reviewer_id = r.reviewer_id
            WHERE cr.conference_id = :conference_id
              AND re.area_label = :expertise
              AND r.years_experience >= :min_years
            ORDER BY r.reviewer_id;
            """,
            {"conference_id": 1, "expertise": "Databases", "min_years": 3},
        )


# ==============================================================================
# TASK 6: Complex aggregate queries
# ==============================================================================
def task_6_complex_queries() -> None:
    with engine.connect() as conn:
        print_header("6.1", "Track paper counts and distinct author counts (including empty tracks)")
        run_and_print_select(
            conn,
            """
            SELECT
                t.track_id,
                t.name AS track_name,
                t.conference_id,
                COUNT(DISTINCT p.paper_id) AS distinct_papers,
                COUNT(DISTINCT pa.author_id) AS distinct_authors
            FROM track t
            LEFT JOIN paper p ON p.track_id = t.track_id
            LEFT JOIN paper_author pa ON pa.paper_id = p.paper_id
            GROUP BY t.track_id, t.name, t.conference_id
            ORDER BY t.track_id;
            """,
        )

        print_header("6.2", "Reviewer completed review count and average overall score (including 0 reviews)")
        run_and_print_select(
            conn,
            """
            SELECT
                r.reviewer_id,
                u.given_name || ' ' || u.surname AS full_name,
                COUNT(rev.review_id) AS completed_reviews,
                ROUND(AVG(rev.overall_score), 2) AS avg_overall_score
            FROM reviewer r
            JOIN app_user u ON u.user_id = r.reviewer_id
            LEFT JOIN review rev ON rev.reviewer_id = r.reviewer_id
            GROUP BY r.reviewer_id, u.given_name, u.surname
            ORDER BY r.reviewer_id;
            """,
        )

        print_header("6.3", "Conference total papers, accepted papers, and average review score")
        run_and_print_select(
            conn,
            """
            WITH conf_papers AS (
                SELECT
                    t.conference_id,
                    COUNT(p.paper_id) AS total_papers,
                    COUNT(p.paper_id) FILTER (WHERE p.status = 'accepted') AS accepted_papers
                FROM track t
                JOIN paper p ON p.track_id = t.track_id
                GROUP BY t.conference_id
            ),
            conf_reviews AS (
                SELECT
                    t.conference_id,
                    ROUND(AVG(rev.overall_score), 2) AS avg_review_score
                FROM track t
                JOIN paper p ON p.track_id = t.track_id
                JOIN review rev ON rev.paper_id = p.paper_id
                GROUP BY t.conference_id
            )
            SELECT
                c.conference_id,
                c.acronym,
                COALESCE(cp.total_papers, 0) AS total_papers,
                COALESCE(cp.accepted_papers, 0) AS accepted_papers,
                cr.avg_review_score
            FROM conference c
            LEFT JOIN conf_papers cp ON cp.conference_id = c.conference_id
            LEFT JOIN conf_reviews cr ON cr.conference_id = c.conference_id
            ORDER BY c.conference_id;
            """,
        )

        print_header("6.4", "Reviewers with above-average completed review count")
        run_and_print_select(
            conn,
            """
            WITH reviewer_counts AS (
                SELECT
                    r.reviewer_id,
                    u.given_name || ' ' || u.surname AS full_name,
                    COUNT(rev.review_id) AS review_count
                FROM reviewer r
                JOIN app_user u ON u.user_id = r.reviewer_id
                LEFT JOIN review rev ON rev.reviewer_id = r.reviewer_id
                GROUP BY r.reviewer_id, u.given_name, u.surname
            ),
            overall_avg AS (
                SELECT AVG(review_count) AS avg_reviews_per_reviewer
                FROM reviewer_counts
            )
            SELECT
                rc.reviewer_id,
                rc.full_name,
                rc.review_count,
                ROUND(oa.avg_reviews_per_reviewer, 2) AS overall_avg_reviews
            FROM reviewer_counts rc
            CROSS JOIN overall_avg oa
            WHERE rc.review_count > oa.avg_reviews_per_reviewer
            ORDER BY rc.review_count DESC, rc.reviewer_id;
            """,
        )


# ==============================================================================
# TASK 7: Query with a derived attribute
# ==============================================================================
def task_7_acceptance_rate() -> None:
    print_header("7", "Conference paper acceptance rate percentage")
    with engine.connect() as conn:
        run_and_print_select(
            conn,
            """
            SELECT
                c.conference_id,
                c.acronym,
                COUNT(p.paper_id) FILTER (WHERE p.status = 'accepted') AS accepted_count,
                COUNT(p.paper_id) FILTER (WHERE p.status = 'rejected') AS rejected_count,
                ROUND(
                    100.0 * COUNT(p.paper_id) FILTER (WHERE p.status = 'accepted')
                    / NULLIF(
                        COUNT(p.paper_id) FILTER (WHERE p.status IN ('accepted', 'rejected')),
                        0
                    ),
                    2
                ) AS acceptance_rate_pct
            FROM conference c
            LEFT JOIN track t ON t.conference_id = c.conference_id
            LEFT JOIN paper p ON p.track_id = t.track_id
            GROUP BY c.conference_id, c.acronym
            ORDER BY c.conference_id;
            """,
        )


# ==============================================================================
# TASK 8: View operation
# ==============================================================================
def task_8_view_operation() -> None:
    print_header("8", "Create and query view 'accepted_paper_schedule'")
    create_view_sql = """
        CREATE OR REPLACE VIEW accepted_paper_schedule AS
        SELECT
            p.paper_id,
            p.title AS paper_title,
            c.conference_id,
            c.acronym AS conference_acronym,
            t.name AS track_name,
            cs.session_id,
            cs.title AS session_title,
            cs.session_date,
            cs.start_time,
            cs.end_time,
            cs.room_label,
            chair_u.given_name || ' ' || chair_u.surname AS chair_full_name,
            auth_u.given_name || ' ' || auth_u.surname AS corresponding_author_name,
            auth_u.email AS corresponding_author_email
        FROM paper p
        JOIN conference_session cs ON cs.session_id = p.session_id
        JOIN track t ON t.track_id = p.track_id
        JOIN conference c ON c.conference_id = t.conference_id
        JOIN app_user chair_u ON chair_u.user_id = cs.chair_id
        JOIN paper_author pa ON pa.paper_id = p.paper_id AND pa.is_corresponding = TRUE
        JOIN app_user auth_u ON auth_u.user_id = pa.author_id
        WHERE p.status = 'accepted'
          AND p.session_id IS NOT NULL;
    """
    query_view_sql = """
        SELECT *
        FROM accepted_paper_schedule
        ORDER BY conference_id, session_date, start_time, session_id, paper_id;
    """

    with engine.begin() as conn:
        print("SQL:")
        print(create_view_sql.strip())
        conn.execute(text(create_view_sql))
        print("\nView 'accepted_paper_schedule' created.")
        run_and_print_select(conn, query_view_sql, subtitle="Querying accepted_paper_schedule")


if __name__ == "__main__":
    task_1_create_tables()
    task_2_insert_seed_data()
    task_3_1_update_arman_phone()
    task_3_2_extend_review_deadlines()
    task_4_1_delete_amina_withdrawn_papers()
    task_4_2_delete_empty_astana_sessions()
    task_5_simple_queries()
    task_6_complex_queries()
    task_7_acceptance_rate()
    task_8_view_operation()
    print("\nAll Part 2 tasks completed successfully!")
