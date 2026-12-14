from database import get_connection

def init_db():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id BIGSERIAL PRIMARY KEY,
                    username VARCHAR(100) UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS links (
                    id BIGSERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL
                        REFERENCES users(id) ON DELETE CASCADE,
                    original_url TEXT NOT NULL,
                    code VARCHAR(20) UNIQUE NOT NULL,
                    created_at TIMESTAMPTZ DEFAULT NOW()
                );

                CREATE TABLE IF NOT EXISTS clicks (
                    id BIGSERIAL PRIMARY KEY,
                    link_id BIGINT NOT NULL
                        REFERENCES links(id) ON DELETE CASCADE,
                    clicked_at TIMESTAMPTZ DEFAULT NOW(),
                    ip_address TEXT,
                    user_agent TEXT
                );
            """)
    print("Tables created successfully!")

if __name__ == "__main__":
    init_db()