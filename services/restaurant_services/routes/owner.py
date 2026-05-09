from core.helper import OrderStatus, UserRole
from database.models import  Restaurant, MenuItem 
from sqlalchemy import select
from flask import Blueprint, request, jsonify , g
from database.database import SessionLocal
from core.auth_manager import token_required
import requests
import os


owner_bp = Blueprint('owner_bp', __name__)


@owner_bp.route('/restaurant', methods=['GET'])
@token_required
def get_my_restaurant():
    current_user = g.current_user
    db = SessionLocal()
    try:
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error": "unauthorized access"}), 401

        stmnt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        restaurant = db.execute(stmnt).scalar_one_or_none()
        if not restaurant:
            return jsonify({"error": "No restaurant found"}), 404

        return jsonify({
            "id": restaurant.id,
            "name": restaurant.name,
            "address": restaurant.address,
            "is_active": restaurant.is_active
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()


@owner_bp.route('/restaurant', methods=['PUT'])
@token_required
def update_my_restaurant():
    current_user = g.current_user
    data = request.get_json()
    db = SessionLocal()
    try:
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error": "unauthorized access"}), 401

        stmnt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        restaurant = db.execute(stmnt).scalar_one_or_none()
        if not restaurant:
            return jsonify({"error": "No restaurant found"}), 404

        restaurant.name = data.get("name", restaurant.name)
        restaurant.address = data.get("address", restaurant.address)
        db.commit()
        db.refresh(restaurant)

        return jsonify({
            "message": "Restaurant updated successfully",
            "restaurant": {
                "id": restaurant.id,
                "name": restaurant.name,
                "address": restaurant.address,
                "is_active": restaurant.is_active
            }
        }), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()



@owner_bp.route('/setup', methods=['POST'])
@token_required
def setup_restaurant():
    
    current_user = g.current_user
    data = request.get_json()
    db = SessionLocal()

    try:
        
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error" : "unauthorized access"}) , 401
        
        stmnt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        result = db.execute(stmnt).scalar_one_or_none()

        if result:
            return jsonify({"error" : "you can only have one resturant"}) , 403
        
        restaurant_name = data.get("name")
        restaurant_address = data.get("address")

        new_restaurant = Restaurant(
            name = restaurant_name,
            address = restaurant_address,
            owner_id = current_user["user_id"],   
        )

        db.add(new_restaurant)
        db.commit()
        db.refresh(new_restaurant)

        return jsonify({
            "message": "Resturant created successfully",
        }), 201

    except Exception as e:
        db.rollback()
        return jsonify({"error" : str(e)}) , 500
    finally:
        db.close()
    




@owner_bp.route('/menu/items', methods=['GET'])
@token_required
def list_items():
    current_user = g.current_user
    db = SessionLocal()
    try:
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error": "unauthorized access"}), 401

        stmnt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        restaurant = db.execute(stmnt).scalar_one_or_none()
        if not restaurant:
            return jsonify({"error": "no Resturant Found"}), 404

        item_stmt = select(MenuItem).where(MenuItem.restaurant_id == restaurant.id)
        items = db.execute(item_stmt).scalars().all()
        return jsonify([
            {
                "id": item.id,
                "name": item.name,
                "description": item.description,
                "price": float(item.price),
                "is_available": item.is_available
            }
            for item in items
        ]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()


@owner_bp.route('/menu/items', methods=['POST'])
@token_required
def create_item():
    current_user = g.current_user
    data = request.get_json()
    db = SessionLocal()

    try:
        
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error" : "unauthorized access"}) , 401
        
        item_name = data.get("name")
        itam_description = data.get("description")
        item_price = data.get("price")
        
        stmnt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        result = db.execute(stmnt).scalar_one_or_none()

        if not result:
            return jsonify({"error" : "no Resturant Found"}) , 404

        new_item = MenuItem(

            name = item_name,
            description = itam_description,
            price = item_price,
            restaurant_id = result.id
        )
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
        return jsonify({
            "message": "item created successfully",
        }), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error" : str(e)}) , 500
    finally:
        db.close()






@owner_bp.route('/menu/items/<int:item_id>', methods=['PUT'])
@token_required
def update_item(item_id):
    current_user = g.current_user
    data = request.get_json()
    db = SessionLocal()
    try:
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error" : "unauthorized access"}) , 401

        stmnt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        resturant = db.execute(stmnt).scalar_one_or_none()

        if not resturant:
             return jsonify({"error": "no restaurant found"}), 404
        
        stmt2 = select(MenuItem).where(
            MenuItem.id == item_id, 
        )
        item = db.execute(stmt2).scalar_one_or_none()

        if not item:
            return jsonify({"error": "Item not found"}), 404

        if item.restaurant_id != resturant.id:
            return jsonify({"error": "Item unauthorized"}), 401

        item.name = data.get("name", item.name)
        item.description = data.get("description", item.description)
        item.price = data.get("price", item.price)

        db.commit()
        return jsonify({"message": "Item updated successfully"}), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error" : str(e)})
    finally:
        db.close()








@owner_bp.route('/menu/items/<int:item_id>', methods=['DELETE'])
@token_required
def delete_item(item_id):
    current_user = g.current_user
    db = SessionLocal()
    try:
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error" : "unauthorized access"}) , 401

        stmnt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        resturant = db.execute(stmnt).scalar_one_or_none()

        if not resturant:
             return jsonify({"error": "no restaurant found"}), 404
        
        stmt2 = select(MenuItem).where(
            MenuItem.id == item_id, 
        )
        item = db.execute(stmt2).scalar_one_or_none()

        if not item:
            return jsonify({"error": "Item not found"}), 404

        if item.restaurant_id != resturant.id:
            return jsonify({"error": "Item unauthorized"}), 401

        db.delete(item)
        db.commit()
        return jsonify({"message": "Item deleted successfully"}), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error" : str(e)})
    finally:
        db.close()






@owner_bp.route('/orders', methods=['GET'])
@token_required
def view_all_orders():
    current_user = g.current_user
    db = SessionLocal()
    try:
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error" : "unauthorized access"}) , 401

        
        res_stmt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        restaurant = db.execute(res_stmt).scalar_one_or_none()

        if not restaurant:
            return jsonify({"error": "No restaurant found"}), 404


        response = requests.get(f"{os.getenv('ORDER_SERVICE_URL')}/orders/{restaurant.id}" , headers={"Internal-Secret" :f"{os.getenv('INTERNAL_SERVICE_SECRET')}" })
        if response.status_code != 200: 
            return jsonify({"error": "Unknown internal error"}), response.status_code
            
        orders = response.json()                    
        items_list = []
        all_orders = []
        for order in orders:
            for item in order['items']:
                itm_stmnt = select(MenuItem).where(MenuItem.id == item["item_id"])
                result = db.execute(itm_stmnt).scalar_one_or_none()

                items_list.append({
                    "item_id" : item["item_id"],
                    "item_name" : result.name,
                    "quantity" : item["quantity"]
                })
            all_orders.append({
                "order_id" : order["order_id"],
                "status" : order["status"],
                "address" : order["address"],
                "total_price" : order["total_price"],
                "items" : items_list
            })
        return jsonify(all_orders) , 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()






@owner_bp.route('/orders/pending', methods=['GET'])
@token_required
def view_pending_orders():
    current_user = g.current_user
    db = SessionLocal()
    try:
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error" : "unauthorized access"}) , 401

        
        res_stmt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        restaurant = db.execute(res_stmt).scalar_one_or_none()

        if not restaurant:
            return jsonify({"error": "No restaurant found"}), 404

        response = requests.get(f"{os.getenv('ORDER_SERVICE_URL')}/orders/{restaurant.id}?status=pending" , headers={"Internal-Secret" :f"{os.getenv('INTERNAL_SERVICE_SECRET')}" })
        if response.status_code != 200: 
            exact_error = response.json().get("error", "Unknown internal error")  
            return jsonify({"error": exact_error}), response.status_code
            
        orders = response.json()                    
        items_list = []
        pending_orders = []
        for order in orders:
            for item in order['items']:
                itm_stmnt = select(MenuItem).where(MenuItem.id == item["item_id"])
                result = db.execute(itm_stmnt).scalar_one_or_none()

                items_list.append({
                    "item_id" : item["item_id"],
                    "item_name" : result.name,
                    "quantity" : item["quantity"]
                })
            pending_orders.append({
                "order_id" : order["order_id"],
                "address" : order["address"],
                "total_price" : order["total_price"],
                "items" : items_list
            })
        return jsonify(pending_orders) , 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()






@owner_bp.route('/order/<int:order_id>/status', methods=['PATCH'])
@token_required
def update_order_status(order_id):
    current_user = g.current_user
    data = request.get_json()
    new_status = data.get("status")
    if new_status not in (OrderStatus.READY.value ):
        return jsonify({"error": "invalid status"}), 400
    db = SessionLocal()

    try:
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error" : "unauthorized access"}) , 401

        stmnt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        resturant = db.execute(stmnt).scalar_one_or_none()

        if not resturant:
             return jsonify({"error": "no restaurant found"}), 404
        
        json = {
            "resturant_id" : resturant.id,
            "status" : new_status
        }
        
        response = requests.patch(f"{os.getenv('ORDER_SERVICE_URL')}/orders/{order_id}" , headers={"Internal-Secret" :f"{os.getenv('INTERNAL_SERVICE_SECRET')}" } , json=json)
        if response.status_code != 200:
                return jsonify({"error" : ""}), response.status_code
            
  
        return jsonify({"message": f"Order status updated to {new_status}"}), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()





@owner_bp.route('/item/<int:item_id>/status', methods=['PATCH'])
@token_required
def update_item_availability(item_id):
    current_user = g.current_user
    data = request.get_json()
    is_available = data.get("is_available") 
    if is_available not in ("true" , "false"):
        return jsonify({"error": "Invalid value"}), 403
    db = SessionLocal()

    try:
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error" : "unauthorized access"}) , 401

        stmnt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        resturant = db.execute(stmnt).scalar_one_or_none()

        if not resturant:
             return jsonify({"error": "no resturant found"}), 404
        
        stmt2 = select(MenuItem).where(
            MenuItem.id == item_id, 
        )
        item = db.execute(stmt2).scalar_one_or_none()

        if not item:
            return jsonify({"error": "Item not found"}), 404

        if item.restaurant_id != resturant.id:
            return jsonify({"error": "Item unauthorized"}), 401


        item.is_available = True if is_available == "true" else False
        db.commit()     
        status_text = "available" if is_available == "true" else "unavailable"
        return jsonify({"message": f"Item is now {status_text}"}), 200

    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()





@owner_bp.route('/status', methods=['PATCH'])
@token_required
def update_restaurant_activity():
    current_user = g.current_user
    data = request.get_json()
    is_active = data.get("is_active") 
    if is_active not in ("true" , "false"):
        return jsonify({"error": "Invalid value"}), 403
    db = SessionLocal()

    try:
        if current_user["role"] not in (UserRole.OWNER.value):
            return jsonify({"error" : "unauthorized access"}) , 401

        stmt = select(Restaurant).where(Restaurant.owner_id == current_user["user_id"])
        restaurant = db.execute(stmt).scalar_one_or_none()

        if not restaurant:
            return jsonify({"error": "No restaurant found"}), 404

        restaurant.is_active = True if is_active == "true" else False
        db.commit()
        # db.refresh(restaurant)
        status_text = "active and open" if is_active == "true" else "inactive and closed"
        return jsonify({"message": f"Restaurant is now {status_text}"}), 200
    
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()


