
from flask import Blueprint, request, jsonify , g
from database.database import SessionLocal
from core.helper import OrderStatus, UserRole , PaymentMethod
from database.models import Order, OrderItem
from sqlalchemy import  select
from core.auth_manager import token_required
import requests
import os

USER_SERVICE_URL = os.getenv('USER_SERVICE_URL')
PAYMENT_SERVICE_URL = os.getenv('PAYMENT_SERVICE_URL')
RESTAURANT_SERVICE_URL = os.getenv('RESTAURANT_SERVICE_URL')
INTERNAL_SERVICE_SECRET = os.getenv('INTERNAL_SERVICE_SECRET')

customer_bp = Blueprint('customer', __name__)


@customer_bp.route('/orders', methods=['POST'])
@token_required
def order_food():
    user_role = g.current_user['role']
    data = request.get_json()
    db = SessionLocal()
    
    try:   
        if user_role not in (UserRole.CUSTOMER.value):
            return jsonify({"error": "unauthorized access"}), 401

        delivery_address = data['delivery_address']
        payment_method = data["payment_method"]

        items_requested = data["items"]  # Expecting a list: [{"menu_item_id": 1, "quantity": 2}, ...]

        if payment_method not in (PaymentMethod.CASH_ON_DELIVERY.value , PaymentMethod.CREDIT_CARD.value):
            return jsonify({"error": "Invalid value for the payment method"}), 400

        if not items_requested:
            return jsonify({"error": "No items selected"}), 400

        # if payment_method == PaymentMethod.CREDIT_CARD.value:
            # body = {
            #     credit_card_details
            # }
            # # response = requests.get(f"{PAYMENT_SERVICE_URL}/verify/transaction)" , headers={"Internal-Secret" :f"{INTERNAL_SERVICE_SECRET}"} , json=body )
            # if response.status_code != 200:
            #         return jsonify({"error" : "credit_card_error"}), response.status_code

        
        total_price = 0
        order_items = []      
        restaurant_id = -1
        for item in items_requested:
            response = requests.get(f"{RESTAURANT_SERVICE_URL}/menu-items/{item['menu_item_id']}" , headers={"Internal-Secret" :f"{INTERNAL_SERVICE_SECRET}" })
                    

            if response.status_code != 200:
                return jsonify({"error" : "Internal server error"}), response.status_code
            
            menu_item = response.json()                 
            if menu_item["resturant_id"] != restaurant_id and restaurant_id != -1:
                return jsonify({"error": "You Can't Order From Diffrent Restaurants in The Same Order"}), 400
            
            restaurant_id = menu_item["resturant_id"]
            item_price = menu_item["price"]
            quantity = item["quantity"]
            total_price += (float(item_price) * quantity)

            order_items.append({
                "menu_item_id": menu_item["id"],    
                "quantity": quantity
            })

        new_order = Order(
            customer_id=g.current_user["user_id"],
            restaurant_id=restaurant_id,
            delivery_address=delivery_address,
            payment_method=payment_method,
            total_price=total_price,
        )
        
        db.add(new_order)
        db.flush()  

        
        for item in order_items:
            new_item = OrderItem(
                order_id=new_order.id,
                menu_item_id=item['menu_item_id'],
                quantity=item['quantity'],
            )
            db.add(new_item)

        body = {
            "order_id" : new_order.id,
            "total_price" : total_price,
            "payment_method" : payment_method
        }
        response = requests.post(f"{PAYMENT_SERVICE_URL}/transactions" , headers={"Internal-Secret" :f"{INTERNAL_SERVICE_SECRET}"} , json=body)
        if response.status_code != 200:                       
            return jsonify({"error": "Internal Errorr"}), response.status_code
        
        db.commit()
        
        return jsonify({
            "message": "Order placed successfully",
            "order_id": new_order.id,
            "total_price": float(total_price)
        }), 200

    except Exception as e:
        db.rollback()
        print("hi from external")
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()






@customer_bp.route('/orders/current', methods=['GET'])
@token_required
def current_orders():
    
    db = SessionLocal()
    try:
        if g.current_user['role'] not in (UserRole.CUSTOMER.value):
            return jsonify({"error": "unauthorized access"}), 401

        excluded_statuses = [OrderStatus.DELIVERED.value]

        stmnt = select(Order).where(   
                    Order.customer_id == g.current_user['user_id'],
                    Order.status.notin_(excluded_statuses))
        result = db.execute(stmnt).scalars().all()
        
        active_orders = []
        if len(result) == 0:
            return jsonify(active_orders) , 200
        
        for order in result:
            if not order:
                break
            items = []
            for item in order.items:
                response = requests.get(f"{RESTAURANT_SERVICE_URL}/menu-items/{item.menu_item_id}" , headers={"Internal-Secret" :f"{INTERNAL_SERVICE_SECRET}" })
                if response.status_code != 200:                       
                    return jsonify({"error": "Internal Error"}), response.status_code
            
                menu_item = response.json()
                print(menu_item)              
                items.append({
                    "name" : menu_item["name"],
                    "quantity" : item.quantity
                })

            response = requests.get(f"{RESTAURANT_SERVICE_URL}/restaurant/{order.restaurant_id}" , headers={"Internal-Secret" :f"{INTERNAL_SERVICE_SECRET}" })
            if response.status_code != 200:                       
                    return jsonify({"error": "Internal Error"}), response.status_code
                  
            resturant = response.json()

            print(resturant)
            delivery_name = ""
            phone_number = ""
            if order.status in (OrderStatus.OUT_FOR_DELIVERY.value , OrderStatus.CANCELLED.value):
                response = requests.get(f"{USER_SERVICE_URL}/{order.delivery_id}" , headers={"Internal-Secret" :f"{INTERNAL_SERVICE_SECRET}" })

                if response.status_code != 200:                       
                    return jsonify({"error": "Internal Error"}), response.status_code

                user = response.json()
                # print(user)
                delivery_name = user["name"]
                phone_number = user["phone_number"]

            active_orders.append({
                "order_id" : order.id,
                "resturant" : resturant["name"],
                "total_price": float(order.total_price),
                "payment_method": order.payment_method,
                "status": order.status,
                "items" : items,
                "delivery_name" : delivery_name,
                "delivery_number" : phone_number,
                "created_at": order.created_at.strftime("%H:%M"),
                "updated_at": order.updated_at.strftime("%H:%M") if order.updated_at else "" 
            })
        
        return jsonify(active_orders), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()