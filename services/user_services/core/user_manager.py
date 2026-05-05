import os
import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import select
from database.database import SessionLocal
from database.models import User

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

def hash_password(password: str):
    return generate_password_hash(password)

def verify_password(plain_password: str, hashed_password: str):
    return check_password_hash(hashed_password, plain_password)

def create_access_token(data: dict):
    expire = datetime.utcnow() + timedelta(minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60)))
    data.update({"exp": expire})
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').split(" ")[1] if " " in request.headers.get('Authorization', '') else None
        if not token:
            return jsonify({"error": "Token is missing!"}), 401
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            db = SessionLocal()
            user = db.execute(select(User).where(User.id == payload['user_id'])).scalar_one_or_none()
            
            if not user:
                return jsonify({"error": "User not found!"}), 401
            g.current_user = user 
            return f(*args, **kwargs)
        except Exception as e:
            return jsonify({"error": str(e)}), 401
        finally:
            db.close()
    return decorated