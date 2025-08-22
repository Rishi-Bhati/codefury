import psycopg2
from psycopg2.extras import RealDictCursor
import bcrypt
import jwt
import datetime
from typing import Optional, Dict, Any, List
import json
import urllib.parse
import re

class UserManager:
    def __init__(self, database_url: str, secret_key: str = "your-secret-key-here"):
        """Initialize User Manager with PostgreSQL connection"""
        self.database_url = self._encode_db_url(database_url)
        self.secret_key = secret_key
        self.init_database()
    
    def _encode_db_url(self, db_url: str) -> str:
        """URL-encode the password part of the database URL."""
        if db_url.startswith("postgresql://"):
            match = re.match(r"postgresql://([^:]+):([^@]+)@(.+)", db_url)
            if match:
                user, password, rest = match.groups()
                encoded_password = urllib.parse.quote(password, safe='')
                return f"postgresql://{user}:{encoded_password}@{rest}"
        return db_url

    def get_connection(self):
        """Get database connection"""
        print(f"Connecting with URL: {self.database_url}")
        return psycopg2.connect(self.database_url, cursor_factory=RealDictCursor)
    
    def init_database(self):
        """Initialize database tables"""
        conn = self.get_connection()
        cur = conn.cursor()
        
        try:
            # Create users table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(100) UNIQUE NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    full_name VARCHAR(255),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE
                )
            """)
            
            # Create analysis history table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS analysis_history (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    analysis_type VARCHAR(50) NOT NULL,
                    content_preview TEXT,
                    authenticity_score FLOAT,
                    risk_level VARCHAR(50),
                    risk_indicators JSONB,
                    recommendations JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create training progress table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS training_progress (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    persona VARCHAR(50) NOT NULL,
                    scenario_id VARCHAR(100) NOT NULL,
                    score INTEGER,
                    total_possible INTEGER,
                    completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, scenario_id)
                )
            """)
            
            # Create user sessions table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS user_sessions (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    token VARCHAR(500) UNIQUE NOT NULL,
                    expires_at TIMESTAMP NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            print("Database tables initialized successfully")
            
        except Exception as e:
            print(f"Error initializing database: {e}")
            conn.rollback()
        finally:
            cur.close()
            conn.close()
    
    def register_user(self, username: str, email: str, password: str, full_name: str = None) -> Dict[str, Any]:
        """Register a new user"""
        conn = self.get_connection()
        cur = conn.cursor()
        
        try:
            # Hash the password
            password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            
            # Insert user
            cur.execute("""
                INSERT INTO users (username, email, password_hash, full_name)
                VALUES (%s, %s, %s, %s)
                RETURNING id, username, email, full_name, created_at
            """, (username, email, password_hash, full_name))
            
            user = cur.fetchone()
            conn.commit()
            
            # Generate token
            token = self.generate_token(user['id'])
            
            return {
                'success': True,
                'user': {
                    'id': user['id'],
                    'username': user['username'],
                    'email': user['email'],
                    'full_name': user['full_name']
                },
                'token': token
            }
            
        except psycopg2.IntegrityError as e:
            conn.rollback()
            if 'username' in str(e):
                return {'success': False, 'error': 'Username already exists'}
            elif 'email' in str(e):
                return {'success': False, 'error': 'Email already registered'}
            else:
                return {'success': False, 'error': 'Registration failed'}
        except Exception as e:
            conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            cur.close()
            conn.close()
    
    def login_user(self, username_or_email: str, password: str) -> Dict[str, Any]:
        """Login user with username or email"""
        conn = self.get_connection()
        cur = conn.cursor()
        
        try:
            # Find user by username or email
            cur.execute("""
                SELECT id, username, email, password_hash, full_name, is_active
                FROM users
                WHERE username = %s OR email = %s
            """, (username_or_email, username_or_email))
            
            user = cur.fetchone()
            
            if not user:
                return {'success': False, 'error': 'Invalid credentials'}
            
            if not user['is_active']:
                return {'success': False, 'error': 'Account is deactivated'}
            
            # Verify password
            if not bcrypt.checkpw(password.encode('utf-8'), user['password_hash'].encode('utf-8')):
                return {'success': False, 'error': 'Invalid credentials'}
            
            # Update last login
            cur.execute("""
                UPDATE users SET last_login = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (user['id'],))
            
            conn.commit()
            
            # Generate token
            token = self.generate_token(user['id'])
            
            # Store session
            self.store_session(user['id'], token)
            
            return {
                'success': True,
                'user': {
                    'id': user['id'],
                    'username': user['username'],
                    'email': user['email'],
                    'full_name': user['full_name']
                },
                'token': token
            }
            
        except Exception as e:
            conn.rollback()
            return {'success': False, 'error': str(e)}
        finally:
            cur.close()
            conn.close()
    
    def generate_token(self, user_id: int) -> str:
        """Generate JWT token for user"""
        payload = {
            'user_id': user_id,
            'exp': datetime.datetime.utcnow() + datetime.timedelta(days=7),
            'iat': datetime.datetime.utcnow()
        }
        return jwt.encode(payload, self.secret_key, algorithm='HS256')
    
    def verify_token(self, token: str) -> Optional[int]:
        """Verify JWT token and return user_id"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return payload.get('user_id')
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def store_session(self, user_id: int, token: str):
        """Store user session"""
        conn = self.get_connection()
        cur = conn.cursor()
        
        try:
            expires_at = datetime.datetime.utcnow() + datetime.timedelta(days=7)
            cur.execute("""
                INSERT INTO user_sessions (user_id, token, expires_at)
                VALUES (%s, %s, %s)
                ON CONFLICT (token) DO NOTHING
            """, (user_id, token, expires_at))
            conn.commit()
        except Exception as e:
            print(f"Error storing session: {e}")
            conn.rollback()
        finally:
            cur.close()
            conn.close()
    
    def logout_user(self, token: str) -> bool:
        """Logout user by invalidating token"""
        conn = self.get_connection()
        cur = conn.cursor()
        
        try:
            cur.execute("DELETE FROM user_sessions WHERE token = %s", (token,))
            conn.commit()
            return cur.rowcount > 0
        except Exception as e:
            print(f"Error logging out: {e}")
            conn.rollback()
            return False
        finally:
            cur.close()
            conn.close()
    
    def save_analysis_history(self, user_id: int, analysis_type: str, 
                            content_preview: str, result: Dict[str, Any]):
        """Save analysis to user's history"""
        conn = self.get_connection()
        cur = conn.cursor()
        
        try:
            cur.execute("""
                INSERT INTO analysis_history 
                (user_id, analysis_type, content_preview, authenticity_score, 
                 risk_level, risk_indicators, recommendations)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                user_id,
                analysis_type,
                content_preview[:500] if content_preview else None,
                result.get('authenticity_score', 0),
                result.get('risk_level', 'Unknown'),
                json.dumps(result.get('risk_indicators', [])),
                json.dumps(result.get('recommendations', []))
            ))
            conn.commit()
            return True
        except Exception as e:
            print(f"Error saving analysis history: {e}")
            conn.rollback()
            return False
        finally:
            cur.close()
            conn.close()
    
    def get_user_history(self, user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """Get user's analysis history"""
        conn = self.get_connection()
        cur = conn.cursor()
        
        try:
            cur.execute("""
                SELECT id, analysis_type, content_preview, authenticity_score,
                       risk_level, risk_indicators, recommendations, created_at
                FROM analysis_history
                WHERE user_id = %s
                ORDER BY created_at DESC
                LIMIT %s
            """, (user_id, limit))
            
            history = cur.fetchall()
            
            return history
            
        except Exception as e:
            print(f"Error getting user history: {e}")
            return []
        finally:
            cur.close()
            conn.close()
    
    def save_training_progress(self, user_id: int, persona: str, scenario_id: str,
                              score: int, total_possible: int):
        """Save user's training progress"""
        conn = self.get_connection()
        cur = conn.cursor()
        
        try:
            cur.execute("""
                INSERT INTO training_progress 
                (user_id, persona, scenario_id, score, total_possible)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (user_id, scenario_id) 
                DO UPDATE SET score = %s, total_possible = %s, completed_at = CURRENT_TIMESTAMP
            """, (user_id, persona, scenario_id, score, total_possible, score, total_possible))
            
            conn.commit()
            return True
        except Exception as e:
            print(f"Error saving training progress: {e}")
            conn.rollback()
            return False
        finally:
            cur.close()
            conn.close()
    
    def get_training_stats(self, user_id: int) -> Dict[str, Any]:
        """Get user's training statistics"""
        conn = self.get_connection()
        cur = conn.cursor()
        
        try:
            # Get overall stats
            cur.execute("""
                SELECT 
                    COUNT(*) as scenarios_completed,
                    SUM(score) as total_score,
                    SUM(total_possible) as max_possible_score,
                    AVG(CAST(score AS FLOAT) / NULLIF(total_possible, 0) * 100) as average_percentage
                FROM training_progress
                WHERE user_id = %s
            """, (user_id,))
            
            overall = cur.fetchone()
            
            # Get stats by persona
            cur.execute("""
                SELECT 
                    persona,
                    COUNT(*) as scenarios_completed,
                    AVG(CAST(score AS FLOAT) / NULLIF(total_possible, 0) * 100) as average_percentage
                FROM training_progress
                WHERE user_id = %s
                GROUP BY persona
            """, (user_id,))
            
            by_persona = cur.fetchall()
            
            return {
                'overall': overall,
                'by_persona': by_persona
            }
            
        except Exception as e:
            print(f"Error getting training stats: {e}")
            return {'overall': {}, 'by_persona': []}
        finally:
            cur.close()
            conn.close()
    
    def get_user_profile(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user profile information"""
        conn = self.get_connection()
        cur = conn.cursor()
        
        try:
            cur.execute("""
                SELECT id, username, email, full_name, created_at, last_login
                FROM users
                WHERE id = %s AND is_active = TRUE
            """, (user_id,))
            
            return cur.fetchone()
            
        except Exception as e:
            print(f"Error getting user profile: {e}")
            return None
        finally:
            cur.close()
            conn.close()
    
    def update_user_profile(self, user_id: int, updates: Dict[str, Any]) -> bool:
        """Update user profile"""
        conn = self.get_connection()
        cur = conn.cursor()
        
        try:
            allowed_fields = ['full_name', 'email']
            update_parts = []
            values = []
            
            for field in allowed_fields:
                if field in updates:
                    update_parts.append(f"{field} = %s")
                    values.append(updates[field])
            
            if not update_parts:
                return False
            
            values.append(user_id)
            query = f"UPDATE users SET {', '.join(update_parts)} WHERE id = %s"
            
            cur.execute(query, values)
            conn.commit()
            return cur.rowcount > 0
            
        except Exception as e:
            print(f"Error updating profile: {e}")
            conn.rollback()
            return False
        finally:
            cur.close()
            conn.close()
