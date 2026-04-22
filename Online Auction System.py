from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from datetime import datetime, timedelta
import json, uuid, hashlib, os

app = Flask(__name__)
app.secret_key = 'auction_secret_key_2024'

# ── In-memory data store ──────────────────────────────────────────────────────
users = {
    "alice": {"password": hashlib.sha256("alice123".encode()).hexdigest(), "name": "Alice Johnson", "balance": 5000.0},
    "bob":   {"password": hashlib.sha256("bob123".encode()).hexdigest(),   "name": "Bob Smith",    "balance": 8000.0},
    "carol": {"password": hashlib.sha256("carol123".encode()).hexdigest(), "name": "Carol White",  "balance": 3000.0},
}

now = datetime.now()

auctions = {
    "a1": {
        "id": "a1", "title": "Vintage Rolex Submariner 1969",
        "description": "Rare vintage Rolex in near-mint condition. Original bracelet and crown. Movement serviced 2023.",
        "category": "Watches", "image": "⌚",
        "start_price": 2000.0, "current_price": 3400.0, "min_increment": 100.0,
        "seller": "carol", "winner": None,
        "end_time": (now + timedelta(hours=3, minutes=22)).isoformat(),
        "bids": [
            {"bidder": "alice", "amount": 2200.0, "time": (now - timedelta(minutes=45)).isoformat()},
            {"bidder": "bob",   "amount": 2800.0, "time": (now - timedelta(minutes=30)).isoformat()},
            {"bidder": "alice", "amount": 3400.0, "time": (now - timedelta(minutes=10)).isoformat()},
        ],
        "status": "active",
    },
    "a2": {
        "id": "a2", "title": "1957 Gibson Les Paul Goldtop",
        "description": "All-original 1957 Les Paul Goldtop with P-90 pickups. Matching serial numbers. Light playing wear.",
        "category": "Music", "image": "🎸",
        "start_price": 15000.0, "current_price": 22500.0, "min_increment": 500.0,
        "seller": "bob", "winner": None,
        "end_time": (now + timedelta(hours=1, minutes=8)).isoformat(),
        "bids": [
            {"bidder": "carol", "amount": 15500.0, "time": (now - timedelta(hours=2)).isoformat()},
            {"bidder": "alice", "amount": 22500.0, "time": (now - timedelta(minutes=5)).isoformat()},
        ],
        "status": "active",
    },
    "a3": {
        "id": "a3", "title": "Abstract Oil on Canvas — 'Horizon'",
        "description": "Large-format abstract expressionist oil painting 48\"×60\". Signed by emerging artist Mara Voss. Certificate included.",
        "category": "Art", "image": "🖼️",
        "start_price": 800.0, "current_price": 800.0, "min_increment": 50.0,
        "seller": "alice", "winner": None,
        "end_time": (now + timedelta(days=1, hours=5)).isoformat(),
        "bids": [],
        "status": "active",
    },
    "a4": {
        "id": "a4", "title": "First Edition — Dune (1965)",
        "description": "Frank Herbert's Dune, first edition, first printing. Chilton Books. Dust jacket present with light wear. Near fine.",
        "category": "Books", "image": "📚",
        "start_price": 3000.0, "current_price": 4750.0, "min_increment": 250.0,
        "seller": "bob", "winner": "alice",
        "end_time": (now - timedelta(hours=2)).isoformat(),
        "bids": [
            {"bidder": "carol", "amount": 3250.0, "time": (now - timedelta(hours=10)).isoformat()},
            {"bidder": "alice", "amount": 4750.0, "time": (now - timedelta(hours=3)).isoformat()},
        ],
        "status": "ended",
    },
}

# ── Helpers ───────────────────────────────────────────────────────────────────
def hash_pw(pw): return hashlib.sha256(pw.encode()).hexdigest()

def auction_status(a):
    if a["status"] == "ended":
        return "ended"
    return "active" if datetime.fromisoformat(a["end_time"]) > datetime.now() else "ended"

def update_ended():
    for a in auctions.values():
        if a["status"] == "active" and datetime.fromisoformat(a["end_time"]) <= datetime.now():
            a["status"] = "ended"
            if a["bids"]:
                a["winner"] = a["bids"][-1]["bidder"]

# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/login", methods=["POST"])
def login():
    d = request.json
    u = d.get("username","").lower()
    p = d.get("password","")
    if u in users and users[u]["password"] == hash_pw(p):
        session["user"] = u
        return jsonify({"ok": True, "name": users[u]["name"], "balance": users[u]["balance"]})
    return jsonify({"ok": False, "error": "Invalid credentials"}), 401

@app.route("/api/register", methods=["POST"])
def register():
    d = request.json
    u = d.get("username","").lower().strip()
    p = d.get("password","")
    name = d.get("name","").strip()
    if not u or not p or not name:
        return jsonify({"ok": False, "error": "All fields required"}), 400
    if u in users:
        return jsonify({"ok": False, "error": "Username taken"}), 400
    users[u] = {"password": hash_pw(p), "name": name, "balance": 1000.0}
    session["user"] = u
    return jsonify({"ok": True, "name": name, "balance": 1000.0})

@app.route("/api/logout", methods=["POST"])
def logout():
    session.pop("user", None)
    return jsonify({"ok": True})

@app.route("/api/me")
def me():
    u = session.get("user")
    if not u:
        return jsonify({"loggedIn": False})
    return jsonify({"loggedIn": True, "username": u, "name": users[u]["name"], "balance": users[u]["balance"]})

@app.route("/api/auctions")
def get_auctions():
    update_ended()
    cat = request.args.get("category","")
    status = request.args.get("status","")
    result = []
    for a in auctions.values():
        if cat and a["category"] != cat: continue
        if status and auction_status(a) != status: continue
        result.append(auction_summary(a))
    result.sort(key=lambda x: x["end_time"])
    return jsonify(result)

def auction_summary(a):
    return {
        "id": a["id"], "title": a["title"], "category": a["category"],
        "image": a["image"], "current_price": a["current_price"],
        "start_price": a["start_price"], "min_increment": a["min_increment"],
        "end_time": a["end_time"], "status": auction_status(a),
        "bid_count": len(a["bids"]), "seller": a["seller"],
        "winner": a.get("winner"),
        "top_bidder": a["bids"][-1]["bidder"] if a["bids"] else None,
    }

@app.route("/api/auctions/<aid>")
def get_auction(aid):
    update_ended()
    a = auctions.get(aid)
    if not a: return jsonify({"error": "Not found"}), 404
    data = auction_summary(a)
    data["description"] = a["description"]
    data["bids"] = [
        {"bidder": b["bidder"], "name": users.get(b["bidder"],{}).get("name","?"),
         "amount": b["amount"], "time": b["time"]}
        for b in reversed(a["bids"])
    ]
    return jsonify(data)

@app.route("/api/auctions/<aid>/bid", methods=["POST"])
def place_bid(aid):
    update_ended()
    u = session.get("user")
    if not u: return jsonify({"ok": False, "error": "Login required"}), 401
    a = auctions.get(aid)
    if not a: return jsonify({"ok": False, "error": "Auction not found"}), 404
    if auction_status(a) != "active":
        return jsonify({"ok": False, "error": "Auction has ended"}), 400
    if a["seller"] == u:
        return jsonify({"ok": False, "error": "Cannot bid on your own auction"}), 400
    amount = float(request.json.get("amount", 0))
    min_bid = a["current_price"] + a["min_increment"]
    if amount < min_bid:
        return jsonify({"ok": False, "error": f"Minimum bid is ${min_bid:,.2f}"}), 400
    if users[u]["balance"] < amount:
        return jsonify({"ok": False, "error": "Insufficient balance"}), 400
    a["bids"].append({"bidder": u, "amount": amount, "time": datetime.now().isoformat()})
    a["current_price"] = amount
    return jsonify({"ok": True, "new_price": amount})

@app.route("/api/auctions/create", methods=["POST"])
def create_auction():
    u = session.get("user")
    if not u: return jsonify({"ok": False, "error": "Login required"}), 401
    d = request.json
    title = d.get("title","").strip()
    desc  = d.get("description","").strip()
    cat   = d.get("category","Other")
    img   = d.get("image","🏷️")
    try:
        start_price   = float(d.get("start_price", 0))
        min_increment = float(d.get("min_increment", 10))
        hours         = float(d.get("duration_hours", 24))
    except ValueError:
        return jsonify({"ok": False, "error": "Invalid numbers"}), 400
    if not title or start_price <= 0:
        return jsonify({"ok": False, "error": "Title and valid start price required"}), 400
    aid = str(uuid.uuid4())[:6]
    auctions[aid] = {
        "id": aid, "title": title, "description": desc,
        "category": cat, "image": img,
        "start_price": start_price, "current_price": start_price,
        "min_increment": min_increment, "seller": u, "winner": None,
        "end_time": (datetime.now() + timedelta(hours=hours)).isoformat(),
        "bids": [], "status": "active",
    }
    return jsonify({"ok": True, "id": aid})

if __name__ == "__main__":
    os.makedirs("templates", exist_ok=True)
    app.run(debug=True, port=5000)