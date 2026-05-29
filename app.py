"""Servidor Flask que expone el bot a la interfaz web."""

from threading import Thread
from time import sleep

from flask import Flask, jsonify, render_template

from bot import TradingBot


app = Flask(__name__)
bot = TradingBot()


def market_loop():
    """Loop continuo que escanea el mercado cada 5 segundos."""
    while True:
        try:
            bot.scan_market()
        except Exception as err:
            print(f"[market_loop] error: {err}")
        sleep(5)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/snapshot")
def snapshot():
    return jsonify(bot.snapshot())


@app.route("/api/start", methods=["POST"])
def start():
    bot.start()
    return jsonify({"ok": True})


@app.route("/api/pause", methods=["POST"])
def pause():
    bot.pause()
    return jsonify({"ok": True})


if __name__ == "__main__":
    bot.start()
    Thread(target=market_loop, daemon=True).start()
    app.run(debug=False, port=5000)
