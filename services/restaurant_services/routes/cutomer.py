from core.helper import UserRole
from database.models import  Restaurant, MenuItem 
from sqlalchemy import select
from flask import Blueprint, jsonify , g
from database.database import SessionLocal
from core.auth_manager import token_required



customer_bp = Blueprint('customer_bp', __name__)


@customer_bp.route('/<int:restaurant_id>/menu', methods=['GET'])
@token_required
def show_menu(restaurant_id):
    db = SessionLocal()
    current_user = g.current_user

    try:
        if current_user["role"] not in (UserRole.CUSTOMER.value):
            return jsonify({"error": "unauthorized access"}), 401  

        stmnt = select(MenuItem).where(MenuItem.restaurant_id == restaurant_id , MenuItem.is_available == True)
        result = db.execute(stmnt).scalars().all()
        
        menu = [{ "item_id" : m.id ,"item_name": m.name, "description" : m.description,"price": m.price} for m in result]
        return jsonify(menu), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()




@customer_bp.route('/list/active', methods=['GET'])
@token_required
def show_restaurants():
    current_user = g.current_user
    db = SessionLocal()
    try:

        if current_user["role"] not in (UserRole.CUSTOMER.value):
            return jsonify({"error": "unauthorized access"}), 401    

        stmnt = select(Restaurant).where(Restaurant.is_active == True)
        result = db.execute(stmnt).scalars().all()
        
        restaurants = [{ "restaurant id" : r.id, "name": r.name , "address" : r.address} for r in result]
        return jsonify(restaurants), 200
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()