from flask import current_app as app, render_template
#Define all routes here 

@app.route("/login/")
def signin():
    return render_template("login.html")