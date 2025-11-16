import time
import random
import threading
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO

app = Flask(__name__)
CORS(app)  # Enable CORS for all HTTP routes
socketio = SocketIO(app, cors_allowed_origins="*")  # Socket.IO CORS

# shared state
state = {
    "balance": 1000,
    "profit": 0,
    "running": False,
    "in_cycle": False,
    "rounds_completed": 0,
    "interval_sec": 10,
    "stop_requested": False,
    "rounds_target": None,
}

def rand_even(min_val=2, max_inclusive=18, step=2):
    count = ((max_inclusive - min_val) // step) + 1
    idx = random.randrange(count)
    return min_val + idx * step

def broadcast(payload):
    socketio.emit("message", payload, broadcast=True)

def trading_loop():
    while state["running"]:
        if state["rounds_target"] is not None and state["rounds_completed"] >= state["rounds_target"]:
            state["running"] = False
            broadcast({"type":"log","msg":"Reached rounds target — stopping."})
            broadcast({"type":"state", **state})
            break

        state["in_cycle"] = True
        broadcast({"type":"log","msg":f"Cycle start (#{state['rounds_completed']+1}) — waiting {state['interval_sec']}s before BUY"})
        broadcast({"type":"state", **state})

        time.sleep(state["interval_sec"])
        price_buy = rand_even()
        state["balance"] -= price_buy
        broadcast({"type":"log","msg":f"BUY @ {price_buy} | balance -{price_buy}"})
        broadcast({"type":"state", **state})

        time.sleep(state["interval_sec"])
        price_sell = rand_even()
        state["balance"] += price_sell
        trade_profit = price_sell - price_buy
        state["profit"] += trade_profit
        state["rounds_completed"] += 1

        broadcast({"type":"log","msg":f"SELL @ {price_sell} | trade PnL: {trade_profit:+d}"})
        broadcast({"type":"summary",
                   "cycle": state["rounds_completed"],
                   "balance": state["balance"],
                   "total_profit": state["profit"],
                   "trade_profit": trade_profit,
                   "price_buy": price_buy,
                   "price_sell": price_sell})
        broadcast({"type":"state", **state})

        state["in_cycle"] = False
        if state["stop_requested"]:
            state["running"] = False
            state["stop_requested"] = False
            broadcast({"type":"log","msg":"Stop requested — trading will not continue."})
            broadcast({"type":"state", **state})
            break

@app.route("/start", methods=["POST"])
def start():
    if state["running"]:
        return jsonify({"ok": False, "message": "Already running"}), 400
    body = request.get_json(force=True)  # <- ensures valid JSON
    state["interval_sec"] = max(1, int(body.get("interval_sec", 10)))
    state["rounds_target"] = body.get("rounds")
    state["stop_requested"] = False
    state["running"] = True
    thread = threading.Thread(target=trading_loop, daemon=True)
    thread.start()
    broadcast({"type":"log","msg":"Start command received — trading starting."})
    broadcast({"type":"state", **state})
    return jsonify({"ok": True})

@app.route("/stop", methods=["POST"])
def stop():
    if not state["running"]:
        return jsonify({"ok": False, "message": "Not running"}), 400
    if state["in_cycle"]:
        state["stop_requested"] = True
        broadcast({"type":"log","msg":"Stop requested — will stop after current cycle finishes."})
    else:
        state["running"] = False
        state["stop_requested"] = False
        broadcast({"type":"log","msg":"Stopped immediately (was idle)."})
    broadcast({"type":"state", **state})
    return jsonify({"ok": True})

@app.route("/status", methods=["GET"])
def status():
    return jsonify(state)

@socketio.on("connect")
def on_connect():
    socketio.emit("message", {"type":"log","msg":"Connected to server."})
    socketio.emit("message", {"type":"state", **state})

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=8000, debug=True, use_reloader=False)



