from flask import Flask
from werkzeug.security import generate_password_hash
from model import db, User_Credentials

app = Flask(__name__)

app.config["SECRET_KEY"] = "my_secret_key_123"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///emp.sqlite3"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
app.app_context().push()

# Create database tables
db.create_all()

# Create default Admin account if it does not exist
existing_admin = User_Credentials.query.filter_by(role="a").first()
if not existing_admin:
    admin = User_Credentials(
        name="Admin",
        email="admin@gmail.com",
        password=generate_password_hash("admin123"),
        role="a"
    )
    db.session.add(admin)
    db.session.commit()
    print("Admin account created: admin@emp.edu / admin123")

# Import all routes from controller
from controller import *

if __name__ == "__main__":
    print("Starting Exam Management System...")
    app.run(debug=True)