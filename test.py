import sqlite3

conn = sqlite3.connect("users.db")
cursor = conn.cursor()

# Rename old table
cursor.execute("ALTER TABLE message_store RENAME TO old_message_store;")

# Recreate with nullable type column
cursor.execute("""
    CREATE TABLE message_store (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        session_id TEXT NOT NULL,
        type TEXT,   -- ✅ NULLs now allowed safely
        message TEXT NOT NULL, 
        additional_kwargs BLOB,
        example BOOLEAN DEFAULT FALSE,
        tool_calls BLOB,
        tool_call_id TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    );
""")

# Copy all old data into the new table
cursor.execute("""
    INSERT INTO message_store (session_id, type, message, additional_kwargs, example, tool_calls, tool_call_id, timestamp)
    SELECT session_id, type, message, additional_kwargs, example, tool_calls, tool_call_id, timestamp
    FROM old_message_store;
""")

# Drop the old backup table
cursor.execute("DROP TABLE old_message_store;")

conn.commit()
conn.close()

print("✅ message_store table updated successfully!")
