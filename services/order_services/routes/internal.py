from core.helper import OrderStatus, UserRole
from database.models import  Order , OrderItem
from sqlalchemy import select
from flask import Blueprint, request, jsonify , g
from database.database import SessionLocal
import requests
import os


internal_bp = Blueprint('internal', __name__)


@internal_bp.route('/orders/<int:res_id>', methods=['GET'])
def get_specific_orders(res_id):
    db = SessionLocal()
    try:
        
        if request.headers.get("Internal-Secret") != f"{os.getenv('INTERNAL_SERVICE_SECRET')}":
            return jsonify({"error": "Forbidden"}), 403
        
        status = request.args.get('status')
        if status == "pending":
            stmt = select(Order).where(Order.restaurant_id == res_id).where(Order.status == OrderStatus.PENDING.value)
        else:
            stmt = select(Order).where(Order.restaurant_id == res_id)
        result = db.execute(stmt).scalars().all()

        items_list = []
        orders = []
        for order in result:
            for item in order.items:
                
                items_list.append({
                    "item_id" : item.menu_item_id,
                    "quantity" : item.quantity
                })
            orders.append({
                "order_id" : order.id,
                "status" : order.status,
                "address" : order.delivery_address,
                "total_price" : order.total_price,
                "items" : items_list
            })

        return jsonify(orders) , 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()



@internal_bp.route('/orders/<int:order_id>', methods=['PATCH'])
def update_specific_order(order_id):
    db = SessionLocal()
    try:
        
        if request.headers.get("Internal-Secret") != f"{os.getenv('INTERNAL_SERVICE_SECRET')}":
            return jsonify({"error": "Forbidden"}), 403
        
        stmt = select(Order).where(Order.id == order_id)
        order = db.execute(stmt).scalar_one_or_none()

        if not order:
            return jsonify({"error": "Order not found"}), 404
        
        data = request.get_json()
        new_status = data.get("status")
        res_id = data.get("resturant_id")

        if order.restaurant_id != res_id:
            return jsonify({"error": "Unauthorized access"}), 403

        order.status = new_status

        db.commit()

        return jsonify({"message" : "order updated!!"}) , 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()




