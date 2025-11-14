"""Database module for storing predictions."""
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import logging

from app.config import settings

logger = logging.getLogger(__name__)

# Database path
DB_PATH = settings.DB_PATH


def init_database():
    """Initialize the SQLite database and create predictions table if it doesn't exist."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Create predictions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                age INTEGER,
                job TEXT,
                marital TEXT,
                education TEXT,
                default_status TEXT,
                balance REAL,
                housing TEXT,
                loan TEXT,
                contact TEXT,
                day INTEGER,
                month TEXT,
                duration INTEGER,
                campaign INTEGER,
                pdays INTEGER,
                previous INTEGER,
                poutcome TEXT,
                prediction INTEGER,
                probability REAL,
                confidence TEXT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info(f"Database initialized at {DB_PATH}")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise


def save_prediction(input_data: Dict[str, Any], prediction: int, 
                   probability: float, confidence: str) -> Optional[int]:
    """
    Save a prediction to the database.
    
    Args:
        input_data: Dictionary containing all input fields
        prediction: Prediction result (0 or 1)
        probability: Prediction probability
        confidence: Confidence level (low/medium/high)
        
    Returns:
        ID of the inserted record, or None if failed
    """
    try:
        # Ensure database exists
        init_database()
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO predictions (
                age, job, marital, education, default_status, balance,
                housing, loan, contact, day, month, duration, campaign,
                pdays, previous, poutcome, prediction, probability, confidence
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            input_data.get('age'),
            input_data.get('job'),
            input_data.get('marital'),
            input_data.get('education'),
            input_data.get('default', 'no'),
            input_data.get('balance', 0),
            input_data.get('housing', 'no'),
            input_data.get('loan', 'no'),
            input_data.get('contact'),
            input_data.get('day', 1),
            input_data.get('month'),
            input_data.get('duration'),
            input_data.get('campaign'),
            input_data.get('pdays', -1),
            input_data.get('previous', 0),
            input_data.get('poutcome', 'unknown'),
            prediction,
            probability,
            confidence
        ))
        
        prediction_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"Prediction saved with ID: {prediction_id}")
        return prediction_id
    except Exception as e:
        logger.error(f"Error saving prediction: {e}")
        return None


def get_recent_predictions(limit: int = 10) -> list:
    """
    Get recent predictions from the database.
    
    Args:
        limit: Number of recent predictions to retrieve
        
    Returns:
        List of prediction records
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM predictions 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        # Convert rows to dictionaries
        return [dict(row) for row in rows]
    except Exception as e:
        logger.error(f"Error retrieving predictions: {e}")
        return []


def get_prediction_stats() -> Dict[str, Any]:
    """
    Get statistics about predictions.
    
    Returns:
        Dictionary with prediction statistics
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Total predictions
        cursor.execute('SELECT COUNT(*) FROM predictions')
        total = cursor.fetchone()[0]
        
        # Predictions by result
        cursor.execute('SELECT prediction, COUNT(*) FROM predictions GROUP BY prediction')
        by_prediction = dict(cursor.fetchall())
        
        # Average probability
        cursor.execute('SELECT AVG(probability) FROM predictions')
        avg_prob = cursor.fetchone()[0] or 0
        
        conn.close()
        
        return {
            'total_predictions': total,
            'predictions_by_result': by_prediction,
            'average_probability': float(avg_prob)
        }
    except Exception as e:
        logger.error(f"Error getting prediction stats: {e}")
        return {
            'total_predictions': 0,
            'predictions_by_result': {},
            'average_probability': 0.0
        }

