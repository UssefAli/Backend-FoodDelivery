from flask import Blueprint, request, jsonify, g
from database.database import SessionLocal
from core.auth_manager import token_required
from database.models import Order
from sqlalchemy import select
from core.helper import UserRole, OrderStatus
import requests
import os


USER_SERVICE_URL = os.getenv('USER_SERVICE_URL')
PAYMENT_SERVICE_URL = os.getenv('PAYMENT_SERVICE_URL')
RESTAURANT_SERVICE_URL = os.getenv('RESTAURANT_SERVICE_URL')
INTERNAL_SERVICE_SECRET = os.getenv('INTERNAL_SERVICE_SECRET')


delivery_bp = Blueprint('delivery', __name__)



@delivery_bp.route('/available', methods=['GET'])
@token_required
def view_available_orders():
    current_user = g.current_user
    db = SessionLocal()
    try:

        stmnt = (
            select(Order)
            .where(Order.status == OrderStatus.READY.value)
        )
    
        if current_user["role"] not in (UserRole.DELIVERY.value):
            return jsonify({"error" : "unauthorized access"}) , 401
        
        results = db.execute(stmnt).scalars().all()
        available = []
        for order in results:


            response = requests.get(f"{os.getenv('RESTAURANT_SERVICE_URL')}/restaurant/{order.restaurant_id}" , headers={"Internal-Secret" :f"{os.getenv('INTERNAL_SERVICE_SECRET')}" })
            if response.status_code != 200:
                return jsonify({"error": "internal error"}), response.status_code     
                  
            resturant = response.json()


            available.append({
                "order_id": order.id,
                "restaurant_name": resturant["name"],
                "pickup_address": resturant["address"],
                "delivery_address": order.delivery_address,
                "total_price": float(order.total_price),
                "ready_since": order.updated_at.strftime("%H:%M")
            })
            
        return jsonify(available), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()





@delivery_bp.route('/<int:order_id>/accept', methods=['PATCH'])
@token_required
def accept_order(order_id):
    current_user = g.current_user
    db = SessionLocal()
    try:
        if current_user["role"] not in (UserRole.DELIVERY.value):
            return jsonify({"error" : "unauthorized access"}) , 401
        
        stmnt = select(Order).where(Order.id == order_id, Order.status == OrderStatus.READY.value)
        order = db.execute(stmnt).scalar_one_or_none()

        if not order:
            return jsonify({"error": "Order no longer available"}), 404

        order.delivery_id = current_user["user_id"]
        order.status = OrderStatus.OUT_FOR_DELIVERY.value
        
        db.commit()
        db.refresh(order)
        return jsonify({"message": "Order accepted successfully"}), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()







@delivery_bp.route('/<int:order_id>/status', methods=['PATCH'])
@token_required
def update_delivery_status(order_id):
    current_user = g.current_user
    data = request.get_json()
    new_status = data.get("status")
    if new_status not in (OrderStatus.DELIVERED.value):
        return jsonify({"error": "invalid status"}), 400
    db = SessionLocal()

    try:
        if current_user["role"] not in (UserRole.DELIVERY.value):
            return jsonify({"error" : "unauthorized access"}) , 401
        
        stmnt = select(Order).where(Order.id == order_id)
        order = db.execute(stmnt).scalar_one_or_none()

        if not order:
            return jsonify({"error": "No Order Assigned Found"}), 404

        order.status = new_status
        response = requests.patch(f"{PAYMENT_SERVICE_URL}/transactions/{order.id}" , headers={"Internal-Secret" :f"{INTERNAL_SERVICE_SECRET}"})
        if response.status_code != 200:
            return jsonify({"error": "Internal Error"}), response.status_code
        
        db.commit()
        return jsonify({"message": f"Order marked as {new_status}"}), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()






@delivery_bp.route('/orders/current', methods=['GET'])
@token_required
def current_delivery():
    current_user = g.current_user
    db = SessionLocal()
    try:

        if current_user["role"] not in (UserRole.DELIVERY.value):
            return jsonify({"error" : "unauthorized access"}) , 401

        stmnt = (
            select(Order)
            .where(Order.delivery_id == current_user["user_id"], Order.status == OrderStatus.OUT_FOR_DELIVERY.value)
        )
        
        orders = db.execute(stmnt).scalars().all()
        
        if len(orders) == 0 :
            return jsonify({"error": "No Order Assigned Found"}), 404
        
        current_orders = []
        for order in orders:
            response = requests.get(f"{RESTAURANT_SERVICE_URL}/restaurant/{order.restaurant_id}" , headers={"Internal-Secret" :f"{INTERNAL_SERVICE_SECRET}" })
            if response.status_code != 200:
                return jsonify({"error": "Internal Error"}), response.status_code


            resturant = response.json()

            
            response = requests.get(f"{USER_SERVICE_URL}/{order.customer_id}" , headers={"Internal-Secret" :f"{INTERNAL_SERVICE_SECRET}" })
            if response.status_code != 200:
                return jsonify({"error": "Internal Error"}), response.status_code

            customer = response.json()

            
            current_orders.append({
                "order_id": order.id,
                "restaurant": resturant["name"],
                "customer_name" : customer["name"],
                "customer_number" : customer["phone_number"],
                "pickup": resturant["address"],
                "delivery": order.delivery_address,
                "payment_method": order.payment_method,
                "total_price": float(order.total_price)
            })
        return jsonify(current_orders), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()