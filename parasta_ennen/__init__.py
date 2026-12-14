from flask import Flask, render_template


def create_app():
    app = Flask(__name__)

    @app.get("/")
    def scanner():
        return render_template("scanner.html")

    return app
