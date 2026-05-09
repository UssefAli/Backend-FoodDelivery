from core.helper import UserRole
from sqlalchemy import select
from flask import Blueprint, request, jsonify , g
from database.database import SessionLocal 
from database.models import Payment 
from core.auth_manager import token_required
import requests
import os

ORDER_SERVICE_URL = os.getenv('ORDER_SERVICE_URL')
RESTAURANT_SERVICE_URL = os.getenv('RESTAURANT_SERVICE_URL')
INTERNAL_SERVICE_SECRET = os.getenv('INTERNAL_SERVICE_SECRET')

owner_bp = Blueprint('owner_bp', __name__)


@owner_bp.route('/transactions', methods=['GET'])
@token_required
def view_all_transactions():
    current_user = g.current_user
    db = SessionLocal()
    try:
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error" : "unauthorized access"}) , 401
        
        response = requests.get(f"{RESTAURANT_SERVICE_URL}/owner/{current_user['user_id']}/restaurant" , headers={"Internal-Secret" :f"{INTERNAL_SERVICE_SECRET}" })
        if response.status_code != 200: 
            return jsonify({"error": "Unknown internal error"}), response.status_code
        
        data = response.json()
        restaurant_id = data["id"]

        response = requests.get(f"{ORDER_SERVICE_URL}/orders/{restaurant_id}" , headers={"Internal-Secret" :f"{INTERNAL_SERVICE_SECRET}" })
        if response.status_code != 200: 
            return jsonify({"error": "Unknown internal error"}), response.status_code
        
        dt = response.json()
        all_transactions = []
        for order in dt:
            stmnt = select(Payment).where(Payment.order_id == order["order_id"])
            result = db.execute(stmnt).scalar_one_or_none()
            if not result:
                continue
            
            all_transactions.append({
                "id" : result.id,
                "method" : result.method,
                "amount" : result.amount,
                "status" : result.status,
                "created at" : result.created_at.strftime("%Y-%m-%d %H:%M")
            })
        
        return jsonify(all_transactions) , 200
        

        
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()