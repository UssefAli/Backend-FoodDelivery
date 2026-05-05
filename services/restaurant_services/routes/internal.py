from database.models import  Restaurant, MenuItem 
from sqlalchemy import select
from flask import Blueprint, request, jsonify
from database.database import SessionLocal
import os


internal_bp = Blueprint('internal', __name__)


@internal_bp.route('/menu-items/<int:item_id>', methods=['GET'])
def get_specific_item(item_id):
    db = SessionLocal()
    try:
        # print("1")
        if request.headers.get("Internal-Secret") != f"{os.getenv('INTERNAL_SERVICE_SECRET')}":
            return jsonify({"error": ""}), 403
        # print("2")
        stmt = select(MenuItem).where(MenuItem.id == item_id)
        menu_item = db.execute(stmt).scalar_one_or_none()
        
        if not menu_item:
            return jsonify({"error": ""}), 404
        # print("3")
        item = {
            "id" : menu_item.id,
            "resturant_id" : menu_item.restaurant_id,
            "name" : menu_item.name,
            "price" : menu_item.price 
        }
        return jsonify(item) , 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()


@internal_bp.route('/restaurant/<int:res_id>', methods=['GET'])
def get_specific_resturant(res_id):
    db = SessionLocal()
    try:

        if request.headers.get("Internal-Secret") != f"{os.getenv('INTERNAL_SERVICE_SECRET')}":
            return jsonify({"error": "Forbidden"}), 403

        stmt = select(Restaurant).where(Restaurant.id == res_id)
        result = db.execute(stmt).scalar_one_or_none()
        
        if not result:
            return jsonify({"error": "Resturant not found"}), 404
        
        resturant = {
            "id" : result.id,
            "name" : result.name,
            "address" : result.address
        }
        return jsonify(resturant) , 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()

@internal_bp.route('/owner/<uuid:owner_id>/restaurant', methods=['GET'])
def get_resturant_id(owner_id):
    db = SessionLocal()
    try:

        if request.headers.get("Internal-Secret") != f"{os.getenv('INTERNAL_SERVICE_SECRET')}":
            return jsonify({"error": "Forbidden"}), 403


        stmt = select(Restaurant).where(Restaurant.owner_id == owner_id)
        result = db.execute(stmt).scalar_one_or_none()
        
        if not result:
            return jsonify({"error": "Resturant not found"}), 404
        
        resturant = {
            "id" : result.id
        }
        return jsonify(resturant) , 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()


