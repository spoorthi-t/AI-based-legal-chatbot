import sqlite3
import bcrypt
from typing import Tuple, Optional, List, Any

# The name of your existing chat history and user database
DB_NAME = "users.db"

# ----------------------------------------------------------------------
# --- Utility Functions ---
# ----------------------------------------------------------------------

def hash_password(password: str) -> str:
    """Hashes the password using bcrypt and returns a UTF-8 string."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed_password: str) -> bool:
    """Verifies a plain password against a hashed password (both as strings)."""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception:
        return False

# ----------------------------------------------------------------------
# --- Database Schema Setup ---
# ----------------------------------------------------------------------

def create_user_table():
    """Initializes the user table if it doesn't exist, adding the profile_picture column."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_credentials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL,
            profile_picture BLOB 
        )
    """)
    conn.commit()
    conn.close()

def create_message_store_table():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS message_store (
            id INTEGER PRIMARY KEY AUTOINCREMENT, 
            session_id TEXT NOT NULL,
            type TEXT DEFAULT 'unknown',   -- ✅ allow nulls safely
            message TEXT NOT NULL, 
            additional_kwargs BLOB,
            example BOOLEAN DEFAULT FALSE,
            tool_calls BLOB,
            tool_call_id TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()



# ----------------------------------------------------------------------
# --- User Management Functions ---
# ----------------------------------------------------------------------

def add_new_user(username: str, email: str, password: str, profile_picture_data: Optional[bytes]) -> bool:
    """Adds a new user to the database, including the profile picture BLOB."""
    create_user_table()
    try:
        hashed_password = hash_password(password)
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO user_credentials (username, email, hashed_password, profile_picture) VALUES (?, ?, ?, ?)",
            (username, email, hashed_password, profile_picture_data)
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False
    except Exception:
        return False

def get_user_details(username: str) -> Tuple[Optional[int], Optional[str], Optional[str], Optional[str], Optional[bytes]]:
    """Retrieves user ID, hashed password, username, email, and profile picture BLOB."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, hashed_password, username, email, profile_picture FROM user_credentials WHERE username = ?",
        (username,)
    )
    user_data = cursor.fetchone()
    conn.close()
    if user_data:
        # Returns (user_id, hashed_password, username, email, profile_picture_data)
        return user_data[0], user_data[1], user_data[2], user_data[3], user_data[4]
    
    return None, None, None, None, None

def update_user_password(user_id: str, new_password: str) -> bool:
    """Updates the user's password in the database."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    hashed_pwd = hash_password(new_password)
    
    try:
        cursor.execute(
            "UPDATE user_credentials SET hashed_password = ? WHERE id = ?",
            (hashed_pwd, user_id)
        )
        conn.commit()
        return cursor.rowcount > 0 
    except Exception:
        return False
    finally:
        conn.close()

def update_user_details(user_id: str, new_username: str, new_email: str, new_profile_picture_data: Optional[bytes] = None) -> bool:
    """Updates the user's username, email, and optionally the profile picture."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    if new_profile_picture_data is not None:
        sql = "UPDATE user_credentials SET username = ?, email = ?, profile_picture = ? WHERE id = ?"
        params = (new_username, new_email, new_profile_picture_data, user_id)
    else:
        sql = "UPDATE user_credentials SET username = ?, email = ? WHERE id = ?"
        params = (new_username, new_email, user_id)

    try:
        cursor.execute(sql, params)
        conn.commit()
        return cursor.rowcount > 0 
    except sqlite3.IntegrityError:
        # Username or Email already exists
        return False
    except Exception:
        return False
    finally:
        conn.close()

# ----------------------------------------------------------------------
# --- Chat History Retrieval Function ---
# ----------------------------------------------------------------------

def get_all_user_session_ids(user_db_id: str) -> List[str]:
    """
    Retrieves all unique LangChain session IDs associated with a user,
    assuming the session_id format is '{user_db_id}-{uuid}'.
    """
    create_message_store_table()
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute(
        f"""
        SELECT DISTINCT session_id 
        FROM message_store 
        WHERE session_id LIKE '{user_db_id}-%'
        ORDER BY timestamp DESC
        """
    )
    
    session_ids = [row[0] for row in cursor.fetchall()]
    
    conn.close()
    
    return session_ids