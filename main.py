import os
import jwt
from threading import Lock
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, HttpUrl
from psycopg.errors import UniqueViolation

from database import get_connection
from auth import hash_password, verify_password, create_token, decode_token
from base62 import encode
from lru import LRUCache


app = FastAPI()
BASE_URL = os.getenv("BASE_URL", "http://localhost:8080")
security = HTTPBearer(auto_error=False)
cache = LRUCache(100)
cache_lock = Lock()


class UserData(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=128)


class URLData(BaseModel):
    url: HttpUrl


@app.get("/")
def home():
    return {"message": "Server is working"}


@app.post("/api/register", status_code=201)
def register(data: UserData):
    password_hash = hash_password(data.password)

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO users (username, password_hash)
                    VALUES (%s, %s)
                    RETURNING id
                """, (data.username, password_hash))

                user_id = cur.fetchone()[0]

    except UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Username already exists"
        )

    return {
        "id": user_id,
        "message": "User registered successfully"
    }


@app.post("/api/login")
def login(data: UserData):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, password_hash
                FROM users
                WHERE username = %s
            """, (data.username,))

            user = cur.fetchone()

    if not user or not verify_password(data.password, user[1]):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    return {
        "access_token": create_token(user[0]),
        "token_type": "bearer"
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authorization required"
        )

    try:
        return decode_token(credentials.credentials)

    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )


@app.post("/api/shorten", status_code=201)
def shorten(
    data: URLData,
    user_id: int = Depends(get_current_user)
):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT nextval(
                    pg_get_serial_sequence('links', 'id')
                )
            """)

            link_id = cur.fetchone()[0]
            code = encode(link_id)

            cur.execute("""
                INSERT INTO links
                    (id, user_id, original_url, code)
                VALUES (%s, %s, %s, %s)
            """, (link_id, user_id, str(data.url), code))

    return {
        "code": code,
        "short_url": f"{BASE_URL}/{code}"
    }


@app.get("/api/links")
def get_links(user_id: int = Depends(get_current_user)):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT code, original_url, created_at
            FROM links
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (user_id,)).fetchall()

    return [
        {
            "code": row[0],
            "original_url": row[1],
            "short_url": f"{BASE_URL}/{row[0]}",
            "created_at": row[2]
        }
        for row in rows
    ]


@app.get("/api/links/{code}/stats")
def get_stats(
    code: str,
    user_id: int = Depends(get_current_user)
):
    with get_connection() as conn:
        link = conn.execute("""
            SELECT id FROM links
            WHERE code = %s AND user_id = %s
        """, (code, user_id)).fetchone()

        if link is None:
            raise HTTPException(
                status_code=404,
                detail="Link not found"
            )

        total = conn.execute("""
            SELECT COUNT(*) FROM clicks
            WHERE link_id = %s
        """, (link[0],)).fetchone()[0]

        clicks = conn.execute("""
            SELECT clicked_at, user_agent
            FROM clicks
            WHERE link_id = %s
            ORDER BY clicked_at DESC
            LIMIT 10
        """, (link[0],)).fetchall()

    return {
        "code": code,
        "total_clicks": total,
        "recent_clicks": [
            {
                "clicked_at": row[0],
                "user_agent": row[1]
            }
            for row in clicks
        ]
    }


@app.delete("/api/links/{code}")
def delete_link(
    code: str,
    user_id: int = Depends(get_current_user)
):
    with cache_lock:
        with get_connection() as conn:
            deleted = conn.execute("""
                DELETE FROM links
                WHERE code = %s AND user_id = %s
                RETURNING id
            """, (code, user_id)).fetchone()

            if deleted is None:
                raise HTTPException(
                    status_code=404,
                    detail="Link not found"
                )

        cache.delete(code)

    return {"message": "Link deleted successfully"}


@app.get("/{code}")
def redirect_link(code: str, request: Request):
    with cache_lock:
        link = cache.get(code)

        with get_connection() as conn:
            with conn.cursor() as cur:
                if link is None:
                    cur.execute("""
                        SELECT id, original_url
                        FROM links
                        WHERE code = %s
                    """, (code,))

                    link = cur.fetchone()

                    if link is None:
                        raise HTTPException(
                            status_code=404,
                            detail="Link not found"
                        )

                    cache.put(code, link)

                link_id, original_url = link

                ip_address = (
                    request.client.host
                    if request.client else None
                )

                user_agent = request.headers.get(
                    "user-agent", ""
                )

                cur.execute("""
                    INSERT INTO clicks
                        (link_id, ip_address, user_agent)
                    VALUES (%s, %s, %s)
                """, (link_id, ip_address, user_agent))

    return RedirectResponse(
        url=original_url,
        status_code=302
    )