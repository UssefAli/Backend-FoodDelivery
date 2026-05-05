from core.helper import PaymentStatus
from database.models import  Payment
from sqlalchemy import select
from flask import Blueprint, request, jsonify , g
from database.database import SessionLocal
import requests
import os


internal_bp = Blueprint('internal', __name__)


@internal_bp.route('/transactions', methods=['POST'])
def set_transaction():
    db = SessionLocal()
    try:
        
        if request.headers.get("Internal-Secret") != f"{os.getenv('INTERNAL_SERVICE_SECRET')}":
            return jsonify({"error": "Forbidden"}), 403
        
            
        data = request.get_json()
        new_transaction = Payment(
            order_id = data["order_id"],
            amount = float(data["total_price"]),
            method = data["payment_method"],
        )
        db.add(new_transaction)
        db.commit()
        return jsonify({"message": ""}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()

@internal_bp.route('/transactions/<int:order_id>', methods=['PATCH'])
def update_transaction(order_id):
    db = SessionLocal()
    try:
        
        if request.headers.get("Internal-Secret") != f"{os.getenv('INTERNAL_SERVICE_SECRET')}":
            return jsonify({"error": "Forbidden"}), 403
        
            
        stmnt = select(Payment).where(Payment.order_id == order_id)
        transaction = db.execute(stmnt).scalar_one_or_none()

        if not transaction:
            return jsonify({"error" : ""}) , 404

        transaction.status = PaymentStatus.COMPLETED.value
        db.commit()
        return jsonify({"message": ""}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        db.close()





# @internal_bp.route('/verify/transaction', methods=['GET'])
# def verify_transaction():
    # db = SessionLocal()
    # try:
        
    #     if request.headers.get("Internal-Secret") != f"{os.getenv('INTERNAL_SERVICE_SECRET')}":
    #         return jsonify({"error": "Forbidden"}), 403
        
            
    #     data = request.get_json()
        
    #     new_transaction = Payment(
    #         order_id = data["order_id"],
    #         amount = data["total_price"],
    #         method = data["payment_method"],
    #     )
    #     db.add(new_transaction)
    #     db.commit()
  
    # except Exception as e:
    #     return jsonify({"error": str(e)}), 500
    # finally:
    #     db.close()
