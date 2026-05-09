from flask import Flask
from routes.owner import owner_bp
from database.database import init_db
from routes.internal import internal_bp
from routes.cutomer import customer_bp
from flask_cors import CORS

app = Flask(__name__)
CORS(app)


with app.app_context():
    init_db()


app.register_blueprint(owner_bp, url_prefix='/restaurant/owner')
app.register_blueprint(customer_bp, url_prefix='/restaurant/customer')
app.register_blueprint(internal_bp, url_prefix='/restaurant/internal')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002, debug=True)