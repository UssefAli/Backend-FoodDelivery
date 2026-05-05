from flask import Blueprint, g, request, jsonify

from database.database import SessionLocal
from database.models import User
from core.user_manager import hash_password, token_required, verify_password, create_access_token
from core.helper import UserRole
from sqlalchemy import select

auth_bp = Blueprint('auth_bp', __name__)






@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    db = SessionLocal()
    role = data.get('role' , "customer")
    if role not in [UserRole.CUSTOMER.value , UserRole.DELIVERY.value , UserRole.OWNER.value]:
        return jsonify({"error": "Invalid Role"}), 400
    try:
        stmt = select(User).where(User.email == data.get('email'))
        existing_user = db.execute(stmt).scalar_one_or_none()

        if existing_user:
            return jsonify({"error": "User with this email already exists"}), 400

        new_user = User(
            name=data.get('name'),
            email=data.get('email'), 
            password_hash=hash_password(data.get('password')),
            role=role,
            phone_number=data.get('phone_number')
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return jsonify({
            "message": "User registered successfully",
            "user_id": str(new_user.id) 
        }), 200

    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()







@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    db = SessionLocal()
    
    try:
        stmt = select(User).where(User.email == data.get('email'))
        user = db.execute(stmt).scalar_one_or_none()

        if not user or not verify_password(data.get('password'), user.password_hash):
            return jsonify({"error": "Invalid email or password"}), 401

        data = {
            "user_id": str(user.id),
            "role": user.role
        }
        token = create_access_token(data=data)

        return jsonify({
            "access_token": token,
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()





@auth_bp.route('/profile', methods=['PUT'])
@token_required
def update_profile():
    current_user = g.current_user
    data = request.get_json()
    db = SessionLocal()
    try: 
            
        stmnt = select(User).where(User.id == current_user.id)
        user = db.execute(stmnt).scalar_one_or_none()
        
        if not user:
            return jsonify({"error": "User not found"}), 404
        
        user.name = data.get('name', user.name)
        user.email = data.get('email', user.email)
        user.phone_number = data.get('phone_number', user.phone_number)
        password = data.get('password') 
        if password:
            user.password_hash = hash_password(password)
        db.commit()
        return jsonify({"message": "Profile updated successfully"}), 200     
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()