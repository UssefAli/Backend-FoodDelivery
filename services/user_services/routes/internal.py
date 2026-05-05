from core.helper import OrderStatus, UserRole
from database.models import  User
from sqlalchemy import select
from flask import Blueprint, request, jsonify , g
from database.database import SessionLocal
import requests
import os


internal_bp = Blueprint('internal', __name__)


@internal_bp.route('/<uuid:user_id>', methods=['GET'])
def get_specific_user(user_id):
    db = SessionLocal()
    try:

        if request.headers.get("Internal-Secret") != f"{os.getenv('INTERNAL_SERVICE_SECRET')}":
            return jsonify({"error": "Forbidden"}), 403

        stmt = select(User).where(User.id == user_id)
        result = db.execute(stmt).scalar_one_or_none()
        
        if not result:
            return jsonify({"error": "User not found"}), 404
        
        user = {
            "id" : result.id,
            "name" : result.name,
            "phone_number" : result.phone_number 
        }
        return jsonify(user) , 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()




