from flask import Flask
from routes.customer import customer_bp
from routes.delivery import delivery_bp
from routes.internal import internal_bp
from database.database import init_db


from flask_cors import CORS

app = Flask(__name__)
CORS(app)



with app.app_context():
    init_db()

app.register_blueprint(customer_bp, url_prefix='/order/customer')
app.register_blueprint(delivery_bp, url_prefix='/order/delivery')
app.register_blueprint(internal_bp, url_prefix='/order/internal')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5003, debug=True)