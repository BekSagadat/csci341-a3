import os
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote_plus

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

# Normalize DATABASE_URL for both local Postgres and cloud hosts (Neon/Render/Railway)
RAW_DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/csci341_a3",
)
if RAW_DB_URL.startswith("postgres://"):
    RAW_DB_URL = RAW_DB_URL.replace("postgres://", "postgresql+psycopg2://", 1)
elif RAW_DB_URL.startswith("postgresql://") and "+psycopg2" not in RAW_DB_URL:
    RAW_DB_URL = RAW_DB_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

engine = create_engine(RAW_DB_URL, future=True, pool_pre_ping=True)
BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="CSCI 341 - Conference Management System")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def redirect_with_feedback(path: str, msg: str | None = None, err: str | None = None) -> RedirectResponse:
    if err:
        return RedirectResponse(url=f"{path}?err={quote_plus(err)}", status_code=303)
    return RedirectResponse(url=f"{path}?msg={quote_plus(msg or 'Operation completed.')}", status_code=303)


def format_db_error(exc: Exception) -> str:
    if isinstance(exc, IntegrityError) and getattr(exc, "orig", None):
        first_line = str(exc.orig).splitlines()[0]
        return f"Database constraint rejected operation: {first_line}"
    return str(exc)


def parse_csv_unique(raw: str | None) -> list[str]:
    if not raw:
        return []
    return list(dict.fromkeys(item.strip() for item in raw.split(",") if item.strip()))


def validate_paper_session(conn, track_id: int, status: str, session_id: int | None) -> None:
    """Application Check 2: Scheduled paper must be 'accepted' and match the session's conference."""
    if session_id is None:
        return
    if status != "accepted":
        raise ValueError(
            f"Session assignment rejected: Paper status is '{status}', but only 'accepted' papers can be assigned to a session."
        )
    track_conf = conn.execute(
        text("SELECT conference_id FROM track WHERE track_id = :tid"),
        {"tid": track_id},
    ).scalar_one_or_none()
    sess_conf = conn.execute(
        text("SELECT conference_id FROM conference_session WHERE session_id = :sid"),
        {"sid": session_id},
    ).scalar_one_or_none()
    if track_conf is None or sess_conf is None or track_conf != sess_conf:
        raise ValueError(
            f"Session assignment rejected: Paper's track belongs to conference #{track_conf}, "
            f"whereas session #{session_id} belongs to conference #{sess_conf}."
        )


def parse_and_validate_authors(
    conn,
    author_ids_raw: str,
    corresponding_author_id: int,
    paper_id: int | None = None,
) -> list[int]:
    """Validate ordered paper authors, corresponding author, and Application Check 1 (no self-reviews)."""
    tokens = [t.strip() for t in (author_ids_raw or "").split(",") if t.strip()]
    if not tokens:
        raise ValueError("A paper must have at least one author.")
    try:
        author_ids = [int(t) for t in tokens]
    except ValueError as exc:
        raise ValueError("Author IDs must be comma-separated integers (e.g., 2, 3, 9).") from exc

    if len(author_ids) != len(set(author_ids)):
        raise ValueError("Duplicate author IDs are not allowed on the same paper.")

    if corresponding_author_id not in author_ids:
        raise ValueError("The corresponding author must be included in the paper's ordered author list.")

    registered = set(
        conn.execute(
            text("SELECT author_id FROM author WHERE author_id = ANY(:ids)"),
            {"ids": author_ids},
        ).scalars().all()
    )
    missing = [aid for aid in author_ids if aid not in registered]
    if missing:
        raise ValueError(f"User ID(s) {missing} do not have an Author profile.")

    if paper_id is not None:
        conflicting_reviewers = conn.execute(
            text("SELECT reviewer_id FROM review WHERE paper_id = :pid AND reviewer_id = ANY(:ids)"),
            {"pid": paper_id, "ids": author_ids},
        ).scalars().all()
        if conflicting_reviewers:
            raise ValueError(
                f"Self-review rule violated: User ID(s) {conflicting_reviewers} already submitted a review for paper #{paper_id}."
            )

    return author_ids


# ==============================================================================
# DASHBOARD (Read-Only Reference Data, Schedule View & Seed Reset)
# ==============================================================================
@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, msg: str | None = None, err: str | None = None):
    try:
        with engine.connect() as conn:
            conferences = conn.execute(
                text("""
                    SELECT
                        c.*,
                        COALESCE(STRING_AGG(DISTINCT ch.host_name, ', '), 'None') AS hosts,
                        COALESCE(
                            STRING_AGG(DISTINCT u.user_id || ': ' || u.given_name || ' ' || u.surname, ', '),
                            'None'
                        ) AS reviewer_pool
                    FROM conference c
                    LEFT JOIN conference_host ch ON ch.conference_id = c.conference_id
                    LEFT JOIN conference_reviewer cr ON cr.conference_id = c.conference_id
                    LEFT JOIN app_user u ON u.user_id = cr.reviewer_id
                    GROUP BY c.conference_id
                    ORDER BY c.conference_id;
                """)
            ).mappings().all()

            tracks = conn.execute(
                text("""
                    SELECT
                        t.*,
                        c.acronym AS conference_acronym,
                        u.given_name || ' ' || u.surname AS coordinator_name
                    FROM track t
                    JOIN conference c ON c.conference_id = t.conference_id
                    JOIN app_user u ON u.user_id = t.coordinator_id
                    ORDER BY t.track_id;
                """)
            ).mappings().all()

            schedule = conn.execute(
                text("""
                    SELECT *
                    FROM accepted_paper_schedule
                    ORDER BY conference_id, session_date, start_time, session_id, paper_id;
                """)
            ).mappings().all()
    except Exception:
        conferences, tracks, schedule = [], [], []
        err = err or "Remote database is empty. Click 'Reset Database to Seed Data' to create tables and load seed data."

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "active_tab": "dashboard",
            "conferences": conferences,
            "tracks": tracks,
            "schedule": schedule,
            "msg": msg,
            "err": err,
        },
    )
@app.post("/reset-seed")
def reset_seed():
    try:
        schema_sql = (BASE_DIR / "schema.sql").read_text(encoding="utf-8")
        seed_sql = (BASE_DIR / "seed.sql").read_text(encoding="utf-8")
        view_sql = """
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
        raw_conn = engine.raw_connection()
        try:
            with raw_conn.cursor() as cur:
                cur.execute(schema_sql)
                cur.execute(seed_sql)
                cur.execute(view_sql)
            raw_conn.commit()
        except Exception:
            raw_conn.rollback()
            raise
        finally:
            raw_conn.close()
        return redirect_with_feedback("/", msg="Database reset to initial seed state.")
    except Exception as exc:
        return redirect_with_feedback("/", err=format_db_error(exc))


# ==============================================================================
# USERS WORKFLOW (APP_USER + AUTHOR + REVIEWER CRUD)
# ==============================================================================
@app.get("/users", response_class=HTMLResponse)
def list_users(request: Request, edit_id: int | None = None, msg: str | None = None, err: str | None = None):
    with engine.connect() as conn:
        users = conn.execute(
            text("""
                SELECT
                    u.*,
                    (a.author_id IS NOT NULL) AS is_author,
                    a.orcid,
                    COALESCE(
                        (SELECT STRING_AGG(area_label, ', ' ORDER BY area_label)
                         FROM author_research_area WHERE author_id = u.user_id),
                        ''
                    ) AS research_areas,
                    (r.reviewer_id IS NOT NULL) AS is_reviewer,
                    r.years_experience,
                    COALESCE(
                        (SELECT STRING_AGG(area_label, ', ' ORDER BY area_label)
                         FROM reviewer_expertise WHERE reviewer_id = u.user_id),
                        ''
                    ) AS expertise_areas
                FROM app_user u
                LEFT JOIN author a ON a.author_id = u.user_id
                LEFT JOIN reviewer r ON r.reviewer_id = u.user_id
                ORDER BY u.user_id;
            """)
        ).mappings().all()

    edit_user = next((u for u in users if u["user_id"] == edit_id), None)
    return templates.TemplateResponse(
        request=request,
        name="users.html",
        context={
            "active_tab": "users",
            "users": users,
            "edit_user": edit_user,
            "msg": msg,
            "err": err,
        },
    )


@app.post("/users/save")
def save_user(
    user_id: str = Form(""),
    given_name: str = Form(...),
    surname: str = Form(...),
    email: str = Form(...),
    affiliation: str = Form(...),
    country: str = Form(...),
    phone_number: str = Form(...),
    is_author: str | None = Form(None),
    orcid: str = Form(""),
    research_areas: str = Form(""),
    is_reviewer: str | None = Form(None),
    years_experience: str = Form("0"),
    expertise_areas: str = Form(""),
):
    author_flag = is_author == "on"
    reviewer_flag = is_reviewer == "on"
    r_areas = parse_csv_unique(research_areas)
    e_areas = parse_csv_unique(expertise_areas)

    try:
        if not author_flag and not reviewer_flag:
            raise ValueError("Every user must be an Author, a Reviewer, or both.")
        if author_flag and not r_areas:
            raise ValueError("Authors must have at least one research area.")
        if reviewer_flag and not e_areas:
            raise ValueError("Reviewers must have at least one expertise area.")

        exp_val = int(years_experience or 0)
        orcid_val = orcid.strip() or None

        with engine.begin() as conn:
            if user_id.strip():
                uid = int(user_id)
                conn.execute(
                    text("""
                        UPDATE app_user
                        SET given_name = :gn, surname = :sn, email = :em,
                            affiliation = :af, country = :co, phone_number = :ph
                        WHERE user_id = :uid;
                    """),
                    {
                        "uid": uid,
                        "gn": given_name.strip(),
                        "sn": surname.strip(),
                        "em": email.strip(),
                        "af": affiliation.strip(),
                        "co": country.strip(),
                        "ph": phone_number.strip(),
                    },
                )
            else:
                uid = conn.execute(
                    text("""
                        INSERT INTO app_user (given_name, surname, email, affiliation, country, phone_number)
                        VALUES (:gn, :sn, :em, :af, :co, :ph)
                        RETURNING user_id;
                    """),
                    {
                        "gn": given_name.strip(),
                        "sn": surname.strip(),
                        "em": email.strip(),
                        "af": affiliation.strip(),
                        "co": country.strip(),
                        "ph": phone_number.strip(),
                    },
                ).scalar_one()

            if author_flag:
                conn.execute(
                    text("""
                        INSERT INTO author (author_id, orcid)
                        VALUES (:uid, :orcid)
                        ON CONFLICT (author_id) DO UPDATE SET orcid = EXCLUDED.orcid;
                    """),
                    {"uid": uid, "orcid": orcid_val},
                )
                conn.execute(text("DELETE FROM author_research_area WHERE author_id = :uid"), {"uid": uid})
                for area in r_areas:
                    conn.execute(
                        text("INSERT INTO author_research_area (author_id, area_label) VALUES (:uid, :area)"),
                        {"uid": uid, "area": area},
                    )
            else:
                conn.execute(text("DELETE FROM author WHERE author_id = :uid"), {"uid": uid})

            if reviewer_flag:
                conn.execute(
                    text("""
                        INSERT INTO reviewer (reviewer_id, years_experience)
                        VALUES (:uid, :exp)
                        ON CONFLICT (reviewer_id) DO UPDATE SET years_experience = EXCLUDED.years_experience;
                    """),
                    {"uid": uid, "exp": exp_val},
                )
                conn.execute(text("DELETE FROM reviewer_expertise WHERE reviewer_id = :uid"), {"uid": uid})
                for area in e_areas:
                    conn.execute(
                        text("INSERT INTO reviewer_expertise (reviewer_id, area_label) VALUES (:uid, :area)"),
                        {"uid": uid, "area": area},
                    )
            else:
                conn.execute(text("DELETE FROM reviewer WHERE reviewer_id = :uid"), {"uid": uid})

        action = "updated" if user_id.strip() else "created"
        return redirect_with_feedback("/users", msg=f"User #{uid} ({given_name} {surname}) {action} successfully.")
    except Exception as exc:
        return redirect_with_feedback("/users", err=format_db_error(exc))


@app.post("/users/{user_id}/delete")
def delete_user(user_id: int):
    try:
        with engine.begin() as conn:
            res = conn.execute(text("DELETE FROM app_user WHERE user_id = :uid"), {"uid": user_id})
            if res.rowcount == 0:
                raise ValueError(f"User #{user_id} not found.")
        return redirect_with_feedback("/users", msg=f"User #{user_id} deleted.")
    except Exception as exc:
        return redirect_with_feedback("/users", err=format_db_error(exc))


# ==============================================================================
# PAPERS WORKFLOW (PAPER + AUTHORS + KEYWORDS + VERSIONS CRUD)
# ==============================================================================
@app.get("/papers", response_class=HTMLResponse)
def list_papers(request: Request, edit_id: int | None = None, msg: str | None = None, err: str | None = None):
    with engine.connect() as conn:
        papers = conn.execute(
            text("""
                SELECT
                    p.*,
                    t.name AS track_name,
                    c.conference_id,
                    c.acronym AS conference_acronym,
                    cs.title AS session_title,
                    COALESCE(
                        (SELECT STRING_AGG(keyword, ', ' ORDER BY keyword)
                         FROM paper_keyword WHERE paper_id = p.paper_id),
                        ''
                    ) AS keywords_csv,
                    COALESCE(
                        (SELECT STRING_AGG(pa.author_id::text, ', ' ORDER BY pa.author_position)
                         FROM paper_author pa WHERE pa.paper_id = p.paper_id),
                        ''
                    ) AS author_ids_csv,
                    (SELECT pa.author_id FROM paper_author pa
                     WHERE pa.paper_id = p.paper_id AND pa.is_corresponding = TRUE
                     LIMIT 1) AS corresponding_author_id,
                    COALESCE(
                        (SELECT STRING_AGG(
                            '#' || pa.author_position || ' [' || u.user_id || '] ' || u.given_name || ' ' || u.surname ||
                            CASE WHEN pa.is_corresponding THEN ' (Corresponding)' ELSE '' END,
                            '; ' ORDER BY pa.author_position
                         )
                         FROM paper_author pa
                         JOIN app_user u ON u.user_id = pa.author_id
                         WHERE pa.paper_id = p.paper_id),
                        'None'
                    ) AS authors_display
                FROM paper p
                JOIN track t ON t.track_id = p.track_id
                JOIN conference c ON c.conference_id = t.conference_id
                LEFT JOIN conference_session cs ON cs.session_id = p.session_id
                ORDER BY p.paper_id;
            """)
        ).mappings().all()

        version_rows = conn.execute(
            text("SELECT * FROM paper_version ORDER BY paper_id, version_no DESC;")
        ).mappings().all()

        tracks = conn.execute(
            text("""
                SELECT t.track_id, t.name, c.conference_id, c.acronym
                FROM track t
                JOIN conference c ON c.conference_id = t.conference_id
                ORDER BY c.conference_id, t.track_id;
            """)
        ).mappings().all()

        sessions = conn.execute(
            text("""
                SELECT cs.session_id, cs.title, c.conference_id, c.acronym
                FROM conference_session cs
                JOIN conference c ON c.conference_id = cs.conference_id
                ORDER BY c.conference_id, cs.session_id;
            """)
        ).mappings().all()

        authors = conn.execute(
            text("""
                SELECT a.author_id, u.given_name || ' ' || u.surname AS full_name, u.email
                FROM author a
                JOIN app_user u ON u.user_id = a.author_id
                ORDER BY a.author_id;
            """)
        ).mappings().all()

    versions_by_paper: dict[int, list] = {}
    for v in version_rows:
        versions_by_paper.setdefault(v["paper_id"], []).append(v)

    edit_paper = next((p for p in papers if p["paper_id"] == edit_id), None)

    return templates.TemplateResponse(
        request=request,
        name="papers.html",
        context={
            "active_tab": "papers",
            "papers": papers,
            "versions_by_paper": versions_by_paper,
            "tracks": tracks,
            "sessions": sessions,
            "authors": authors,
            "edit_paper": edit_paper,
            "today_str": date.today().isoformat(),
            "msg": msg,
            "err": err,
        },
    )


@app.post("/papers/save")
def save_paper(
    paper_id: str = Form(""),
    track_id: int = Form(...),
    title: str = Form(...),
    abstract: str = Form(...),
    submission_date: str = Form(...),
    status: str = Form(...),
    session_id: str = Form(""),
    keywords: str = Form(""),
    author_ids: str = Form(...),
    corresponding_author_id: int = Form(...),
    initial_version_no: str = Form("1"),
    initial_file_location: str = Form("/storage/papers/new/v1.pdf"),
    initial_change_note: str = Form("Initial submission"),
):
    sess_id_val = int(session_id) if session_id.strip() else None
    kw_list = parse_csv_unique(keywords)
    is_update = bool(paper_id.strip())
    pid = int(paper_id) if is_update else None

    try:
        if not kw_list:
            raise ValueError("A paper must have at least one keyword.")

        with engine.begin() as conn:
            # Application Check 2: Validate session assignment (status == 'accepted' and matching conference)
            validate_paper_session(conn, track_id, status, sess_id_val)

            # Application Check 1 & Author validation (no self-reviewers among authors)
            ordered_authors = parse_and_validate_authors(
                conn, author_ids, corresponding_author_id, paper_id=pid
            )

            if is_update:
                conn.execute(
                    text("""
                        UPDATE paper
                        SET track_id = :tid, title = :title, abstract = :abs,
                            submission_date = :sdate, status = :status, session_id = :sid
                        WHERE paper_id = :pid;
                    """),
                    {
                        "pid": pid,
                        "tid": track_id,
                        "title": title.strip(),
                        "abs": abstract.strip(),
                        "sdate": submission_date,
                        "status": status,
                        "sid": sess_id_val,
                    },
                )
            else:
                pid = conn.execute(
                    text("""
                        INSERT INTO paper (track_id, title, abstract, submission_date, status, session_id)
                        VALUES (:tid, :title, :abs, :sdate, :status, :sid)
                        RETURNING paper_id;
                    """),
                    {
                        "tid": track_id,
                        "title": title.strip(),
                        "abs": abstract.strip(),
                        "sdate": submission_date,
                        "status": status,
                        "sid": sess_id_val,
                    },
                ).scalar_one()

                v_no = int(initial_version_no or 1)
                f_loc = initial_file_location.strip()
                if not f_loc:
                    raise ValueError("Initial version file location is required.")
                conn.execute(
                    text("""
                        INSERT INTO paper_version (paper_id, version_no, file_location, uploaded_at, change_note)
                        VALUES (:pid, :vno, :floc, :upat, :note);
                    """),
                    {
                        "pid": pid,
                        "vno": v_no,
                        "floc": f_loc,
                        "upat": datetime.now().replace(microsecond=0),
                        "note": initial_change_note.strip() or None,
                    },
                )

            # Sync keywords
            conn.execute(text("DELETE FROM paper_keyword WHERE paper_id = :pid"), {"pid": pid})
            for kw in kw_list:
                conn.execute(
                    text("INSERT INTO paper_keyword (paper_id, keyword) VALUES (:pid, :kw)"),
                    {"pid": pid, "kw": kw},
                )

            # Sync ordered authors
            conn.execute(text("DELETE FROM paper_author WHERE paper_id = :pid"), {"pid": pid})
            for pos, aid in enumerate(ordered_authors, start=1):
                conn.execute(
                    text("""
                        INSERT INTO paper_author (paper_id, author_id, author_position, is_corresponding)
                        VALUES (:pid, :aid, :pos, :corr);
                    """),
                    {
                        "pid": pid,
                        "aid": aid,
                        "pos": pos,
                        "corr": aid == corresponding_author_id,
                    },
                )

        action = "updated" if is_update else "created"
        return redirect_with_feedback("/papers", msg=f"Paper #{pid} {action} successfully.")
    except Exception as exc:
        return redirect_with_feedback("/papers", err=format_db_error(exc))


@app.post("/papers/{paper_id}/versions/add")
def add_paper_version(
    paper_id: int,
    version_no: int = Form(...),
    file_location: str = Form(...),
    change_note: str = Form(""),
):
    try:
        if not file_location.strip():
            raise ValueError("File location is required.")
        with engine.begin() as conn:
            conn.execute(
                text("""
                    INSERT INTO paper_version (paper_id, version_no, file_location, uploaded_at, change_note)
                    VALUES (:pid, :vno, :floc, :upat, :note);
                """),
                {
                    "pid": paper_id,
                    "vno": version_no,
                    "floc": file_location.strip(),
                    "upat": datetime.now().replace(microsecond=0),
                    "note": change_note.strip() or None,
                },
            )
        return redirect_with_feedback("/papers", msg=f"Added version v{version_no} to Paper #{paper_id}.")
    except Exception as exc:
        return redirect_with_feedback("/papers", err=format_db_error(exc))


@app.post("/papers/{paper_id}/versions/{version_no}/delete")
def delete_paper_version(paper_id: int, version_no: int):
    try:
        with engine.begin() as conn:
            count = conn.execute(
                text("SELECT COUNT(*) FROM paper_version WHERE paper_id = :pid"),
                {"pid": paper_id},
            ).scalar_one()
            if count <= 1:
                raise ValueError("Cannot delete the only version of a paper (every paper requires at least 1 version).")
            conn.execute(
                text("DELETE FROM paper_version WHERE paper_id = :pid AND version_no = :vno"),
                {"pid": paper_id, "vno": version_no},
            )
        return redirect_with_feedback("/papers", msg=f"Deleted version v{version_no} from Paper #{paper_id}.")
    except Exception as exc:
        return redirect_with_feedback("/papers", err=format_db_error(exc))


@app.post("/papers/{paper_id}/delete")
def delete_paper(paper_id: int):
    try:
        with engine.begin() as conn:
            res = conn.execute(text("DELETE FROM paper WHERE paper_id = :pid"), {"pid": paper_id})
            if res.rowcount == 0:
                raise ValueError(f"Paper #{paper_id} not found.")
        return redirect_with_feedback("/papers", msg=f"Paper #{paper_id} and its dependent records deleted.")
    except Exception as exc:
        return redirect_with_feedback("/papers", err=format_db_error(exc))


# ==============================================================================
# REVIEWS WORKFLOW (REVIEW CRUD + NO SELF-REVIEW CHECK)
# ==============================================================================
@app.get("/reviews", response_class=HTMLResponse)
def list_reviews(request: Request, edit_id: int | None = None, msg: str | None = None, err: str | None = None):
    with engine.connect() as conn:
        reviews = conn.execute(
            text("""
                SELECT
                    rev.*,
                    p.title AS paper_title,
                    u.given_name || ' ' || u.surname AS reviewer_name
                FROM review rev
                JOIN paper p ON p.paper_id = rev.paper_id
                JOIN app_user u ON u.user_id = rev.reviewer_id
                ORDER BY rev.review_id;
            """)
        ).mappings().all()

        papers = conn.execute(
            text("SELECT paper_id, title, status FROM paper ORDER BY paper_id;")
        ).mappings().all()

        reviewers = conn.execute(
            text("""
                SELECT r.reviewer_id, u.given_name || ' ' || u.surname AS full_name, r.years_experience
                FROM reviewer r
                JOIN app_user u ON u.user_id = r.reviewer_id
                ORDER BY r.reviewer_id;
            """)
        ).mappings().all()

    edit_review = next((r for r in reviews if r["review_id"] == edit_id), None)

    return templates.TemplateResponse(
        request=request,
        name="reviews.html",
        context={
            "active_tab": "reviews",
            "reviews": reviews,
            "papers": papers,
            "reviewers": reviewers,
            "edit_review": edit_review,
            "today_str": date.today().isoformat(),
            "msg": msg,
            "err": err,
        },
    )


@app.post("/reviews/save")
def save_review(
    review_id: str = Form(""),
    paper_id: int = Form(...),
    reviewer_id: int = Form(...),
    overall_score: int = Form(...),
    recommendation: str = Form(...),
    comments_for_authors: str = Form(...),
    confidential_comments: str = Form(""),
    review_submission_date: str = Form(...),
):
    is_update = bool(review_id.strip())
    try:
        with engine.begin() as conn:
            # Application Check 1: Prevent self-reviews
            is_author = conn.execute(
                text("SELECT 1 FROM paper_author WHERE paper_id = :pid AND author_id = :rid"),
                {"pid": paper_id, "rid": reviewer_id},
            ).scalar_one_or_none()
            if is_author:
                raise ValueError(
                    f"Self-review rejected: Reviewer #{reviewer_id} is an author of Paper #{paper_id}."
                )

            if is_update:
                rid = int(review_id)
                conn.execute(
                    text("""
                        UPDATE review
                        SET paper_id = :pid, reviewer_id = :revid, overall_score = :score,
                            recommendation = :rec, comments_for_authors = :c_auth,
                            confidential_comments = :c_conf, review_submission_date = :rdate
                        WHERE review_id = :rid;
                    """),
                    {
                        "rid": rid,
                        "pid": paper_id,
                        "revid": reviewer_id,
                        "score": overall_score,
                        "rec": recommendation,
                        "c_auth": comments_for_authors.strip(),
                        "c_conf": confidential_comments.strip() or None,
                        "rdate": review_submission_date,
                    },
                )
            else:
                rid = conn.execute(
                    text("""
                        INSERT INTO review (
                            paper_id, reviewer_id, overall_score, recommendation,
                            comments_for_authors, confidential_comments, review_submission_date
                        )
                        VALUES (:pid, :revid, :score, :rec, :c_auth, :c_conf, :rdate)
                        RETURNING review_id;
                    """),
                    {
                        "pid": paper_id,
                        "revid": reviewer_id,
                        "score": overall_score,
                        "rec": recommendation,
                        "c_auth": comments_for_authors.strip(),
                        "c_conf": confidential_comments.strip() or None,
                        "rdate": review_submission_date,
                    },
                ).scalar_one()

        action = "updated" if is_update else "created"
        return redirect_with_feedback("/reviews", msg=f"Review #{rid} {action} successfully.")
    except Exception as exc:
        return redirect_with_feedback("/reviews", err=format_db_error(exc))


@app.post("/reviews/{review_id}/delete")
def delete_review(review_id: int):
    try:
        with engine.begin() as conn:
            res = conn.execute(text("DELETE FROM review WHERE review_id = :rid"), {"rid": review_id})
            if res.rowcount == 0:
                raise ValueError(f"Review #{review_id} not found.")
        return redirect_with_feedback("/reviews", msg=f"Review #{review_id} deleted.")
    except Exception as exc:
        return redirect_with_feedback("/reviews", err=format_db_error(exc))


# ==============================================================================
# SESSIONS WORKFLOW (CONFERENCE_SESSION CRUD)
# ==============================================================================
@app.get("/sessions", response_class=HTMLResponse)
def list_sessions(request: Request, edit_id: int | None = None, msg: str | None = None, err: str | None = None):
    with engine.connect() as conn:
        sessions = conn.execute(
            text("""
                SELECT
                    cs.*,
                    c.acronym AS conference_acronym,
                    c.city AS conference_city,
                    u.given_name || ' ' || u.surname AS chair_name,
                    COALESCE(
                        STRING_AGG('#' || p.paper_id || ' ' || p.title, '; ' ORDER BY p.paper_id),
                        'None'
                    ) AS assigned_papers
                FROM conference_session cs
                JOIN conference c ON c.conference_id = cs.conference_id
                JOIN app_user u ON u.user_id = cs.chair_id
                LEFT JOIN paper p ON p.session_id = cs.session_id
                GROUP BY cs.session_id, c.acronym, c.city, u.given_name, u.surname
                ORDER BY cs.session_id;
            """)
        ).mappings().all()

        conferences = conn.execute(
            text("SELECT conference_id, acronym, city FROM conference ORDER BY conference_id;")
        ).mappings().all()

        reviewers = conn.execute(
            text("""
                SELECT r.reviewer_id, u.given_name || ' ' || u.surname AS full_name
                FROM reviewer r
                JOIN app_user u ON u.user_id = r.reviewer_id
                ORDER BY r.reviewer_id;
            """)
        ).mappings().all()

    edit_session = next((s for s in sessions if s["session_id"] == edit_id), None)

    return templates.TemplateResponse(
        request=request,
        name="sessions.html",
        context={
            "active_tab": "sessions",
            "sessions": sessions,
            "conferences": conferences,
            "reviewers": reviewers,
            "edit_session": edit_session,
            "msg": msg,
            "err": err,
        },
    )


@app.post("/sessions/save")
def save_session(
    session_id: str = Form(""),
    conference_id: int = Form(...),
    title: str = Form(...),
    session_date: str = Form(...),
    start_time: str = Form(...),
    end_time: str = Form(...),
    room_label: str = Form(...),
    chair_id: int = Form(...),
):
    is_update = bool(session_id.strip())
    try:
        with engine.begin() as conn:
            # Optional business rule enforced: Chair must belong to the conference's reviewer pool
            in_pool = conn.execute(
                text("SELECT 1 FROM conference_reviewer WHERE conference_id = :cid AND reviewer_id = :chid"),
                {"cid": conference_id, "chid": chair_id},
            ).scalar_one_or_none()
            if not in_pool:
                raise ValueError(
                    f"Chair validation failed: Reviewer #{chair_id} does not belong to Conference #{conference_id}'s reviewer pool."
                )

            if is_update:
                sid = int(session_id)
                # Application Check 2: Reject changing session conference if assigned papers belong to another conference
                mismatched_papers = conn.execute(
                    text("""
                        SELECT p.paper_id
                        FROM paper p
                        JOIN track t ON t.track_id = p.track_id
                        WHERE p.session_id = :sid
                          AND t.conference_id <> :new_cid;
                    """),
                    {"sid": sid, "new_cid": conference_id},
                ).scalars().all()
                if mismatched_papers:
                    raise ValueError(
                        f"Session conference update rejected: Assigned paper(s) {mismatched_papers} belong to a different conference."
                    )

                conn.execute(
                    text("""
                        UPDATE conference_session
                        SET conference_id = :cid, title = :title, session_date = :sdate,
                            start_time = :stime, end_time = :etime, room_label = :room, chair_id = :chid
                        WHERE session_id = :sid;
                    """),
                    {
                        "sid": sid,
                        "cid": conference_id,
                        "title": title.strip(),
                        "sdate": session_date,
                        "stime": start_time,
                        "etime": end_time,
                        "room": room_label.strip(),
                        "chid": chair_id,
                    },
                )
            else:
                sid = conn.execute(
                    text("""
                        INSERT INTO conference_session (
                            conference_id, title, session_date, start_time, end_time, room_label, chair_id
                        )
                        VALUES (:cid, :title, :sdate, :stime, :etime, :room, :chid)
                        RETURNING session_id;
                    """),
                    {
                        "cid": conference_id,
                        "title": title.strip(),
                        "sdate": session_date,
                        "stime": start_time,
                        "etime": end_time,
                        "room": room_label.strip(),
                        "chid": chair_id,
                    },
                ).scalar_one()

        action = "updated" if is_update else "created"
        return redirect_with_feedback("/sessions", msg=f"Session #{sid} {action} successfully.")
    except Exception as exc:
        return redirect_with_feedback("/sessions", err=format_db_error(exc))


@app.post("/sessions/{session_id}/delete")
def delete_session(session_id: int):
    try:
        with engine.begin() as conn:
            res = conn.execute(
                text("DELETE FROM conference_session WHERE session_id = :sid"),
                {"sid": session_id},
            )
            if res.rowcount == 0:
                raise ValueError(f"Session #{session_id} not found.")
        return redirect_with_feedback("/sessions", msg=f"Session #{session_id} deleted (any assigned papers were unassigned).")
    except Exception as exc:
        return redirect_with_feedback("/sessions", err=format_db_error(exc))
