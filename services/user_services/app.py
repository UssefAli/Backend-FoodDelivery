from flask import Flask
from routes.auth import auth_bp
from routes.internal import internal_bp
from database.database import init_db

from flask_cors import CORS

app = Flask(__name__)
CORS(app)


with app.app_context():
    init_db()

app.register_blueprint(auth_bp, url_prefix='/user/auth')
app.register_blueprint(internal_bp, url_prefix='/user/internal')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)