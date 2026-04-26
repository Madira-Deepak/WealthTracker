from flask import Flask
from flask_cors import CORS
from routes.auth import auth_bp
from routes.transactions import transactions_bp
from routes.assistant import assistant_bp
from config.db import init_db

app = Flask(__name__)

# ✅ FIX: allow all methods/headers properly (for OPTIONS issue)
CORS(app, origins=["http://localhost:5500", "http://127.0.0.1:5500"], supports_credentials=True)

# Initialize DB
init_db(app)

# Register blueprints
app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(transactions_bp, url_prefix="/api/transactions")
app.register_blueprint(assistant_bp, url_prefix="/api/assistant")

if __name__ == "__main__":
    app.run(port=5000, debug=True)