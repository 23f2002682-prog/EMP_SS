from flask import Flask
from model import db

app = None
def setup_app():
    global app
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = 'sqlite:///hms.sqlite3'
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app) #linking db with flask
    app.app_context().push()
    print("EMS app setup done")


setup_app() #calling
from controller import*    
# executable to flask
if __name__ == "__main__" :
    app.run(debug = True)
