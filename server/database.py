"""
Database module for the RAG chatbot application.
Handles message history and user feedback storage.
"""

import sqlite3
from datetime import datetime
from typing import List, Dict, Optional, Any
import json


class Database:
    """Database handler for chatbot messages and feedback."""
    
    def __init__(self, db_path: str = "chatbot.db"):
        """Initialize database connection and create tables if they don't exist."""
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self) -> sqlite3.Connection:
        """
        Get a database connection.
        
        Note: For simple applications, creating a connection per operation is acceptable.
        For high-traffic production use, consider implementing connection pooling.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """Create necessary tables if they don't exist."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Create messages table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                session_id TEXT
            )
        """)
        
        # Create feedback table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_id INTEGER NOT NULL,
                rating TEXT NOT NULL,
                user_feedback TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (message_id) REFERENCES messages (id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def add_message(self, role: str, content: str, session_id: Optional[str] = None) -> int:
        """
        Add a new message to the database.
        
        Args:
            role: Message role (user/assistant)
            content: Message content
            session_id: Optional session identifier
            
        Returns:
            The ID of the inserted message
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO messages (role, content, session_id) VALUES (?, ?, ?)",
            (role, content, session_id)
        )
        
        message_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return message_id
    
    def get_messages(self, session_id: Optional[str] = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Retrieve messages from the database.
        
        Args:
            session_id: Filter by session ID
            limit: Limit number of messages returned
            
        Returns:
            List of message dictionaries
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM messages"
        params = []
        
        if session_id:
            query += " WHERE session_id = ?"
            params.append(session_id)
        
        query += " ORDER BY timestamp ASC"
        
        if limit:
            query += " LIMIT ?"
            params.append(limit)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def get_message_by_id(self, message_id: int) -> Optional[Dict[str, Any]]:
        """
        Get a specific message by ID.
        
        Args:
            message_id: The message ID
            
        Returns:
            Message dictionary or None if not found
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM messages WHERE id = ?", (message_id,))
        row = cursor.fetchone()
        conn.close()
        
        return dict(row) if row else None
    
    def add_feedback(self, message_id: int, rating: str, user_feedback: Optional[str] = None) -> int:
        """
        Add feedback for a message.
        
        Args:
            message_id: The message being rated
            rating: Rating value (thumbs_up/thumbs_down)
            user_feedback: Optional detailed feedback text
            
        Returns:
            The ID of the inserted feedback record
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO feedback (message_id, rating, user_feedback) VALUES (?, ?, ?)",
            (message_id, rating, user_feedback)
        )
        
        feedback_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return feedback_id
    
    def get_feedback(self, message_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Retrieve feedback records.
        
        Args:
            message_id: Filter by message ID
            
        Returns:
            List of feedback dictionaries
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM feedback"
        params = []
        
        if message_id:
            query += " WHERE message_id = ?"
            params.append(message_id)
        
        query += " ORDER BY timestamp DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
