from flask import Flask,render_template

app = Flask(__name__)

@app.route("/login/")
def signin():
    return render_template("login.html")

# executable to flask
if __name__ == "__main__" :
    print(app.url_map)
    app.run(debug = True)
