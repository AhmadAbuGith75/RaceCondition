from flask import Flask, request, jsonify, send_from_directory
from datetime import datetime
import threading
import time

app = Flask(__name__, static_folder="static")



accounts = {
    "1001": 1000,
    "1002": 500
}

transaction_history = []
history_lock = threading.Lock()

RACE_DELAY = 2


def record_transaction(tx_type, account, amount, success):
    with history_lock:
        transaction_history.insert(0, {
            "type": tx_type,
            "account": str(account),
            "amount": amount,
            "success": success,
            "time": datetime.now().strftime("%H:%M:%S")
        })




@app.route("/")
def home():
    return send_from_directory("static", "index.html")




@app.route("/balance/<account_id>", methods=["GET"])
def balance(account_id):

    if account_id not in accounts:
        return jsonify({
            "error": "الحساب غير موجود"
        }), 404

    return jsonify({
        "account": account_id,
        "balance": accounts[account_id]
    })




@app.route("/history", methods=["GET"])
def get_history():
    with history_lock:
        return jsonify({
            "history": transaction_history
        })


# =====================================
# إيداع
# =====================================

@app.route("/deposit", methods=["POST"])
def deposit():

    data = request.get_json(silent=True) or {}

    account_id = str(data.get("account_id", ""))
    amount = data.get("amount")

    if account_id not in accounts:
        return jsonify({
            "error": "الحساب غير موجود"
        }), 404

    if type(amount) is not int or amount <= 0:
        return jsonify({
            "error": "مبلغ غير صالح"
        }), 400

    accounts[account_id] += amount
    record_transaction("deposit", account_id, amount, True)

    return jsonify({
        "message": "تم الإيداع بنجاح",
        "account": account_id,
        "deposited": amount,
        "balance": accounts[account_id]
    })




@app.route("/withdraw", methods=["POST"])
def withdraw():

    data = request.get_json(silent=True) or {}

    account_id = str(data.get("account_id", ""))
    amount = data.get("amount")

    if account_id not in accounts:
        return jsonify({
            "error": "الحساب غير موجود"
        }), 404

    if type(amount) is not int or amount <= 0:
        return jsonify({
            "error": "مبلغ غير صالح"
        }), 400

    # الخطوة 1: قراءة الرصيد
    current_balance = accounts[account_id]

    # الخطوة 2: التحقق من الرصيد
    if current_balance < amount:
        record_transaction("withdraw", account_id, amount, False)
        return jsonify({
            "error": "الرصيد غير كافٍ"
        }), 400

    # الخطوة 3: نافذة زمنية ضعيفة لحالة السباق
    time.sleep(RACE_DELAY)

    # الخطوة 4: تحديث الرصيد
    accounts[account_id] = current_balance - amount
    record_transaction("withdraw", account_id, amount, True)

    return jsonify({
        "message": "تم السحب بنجاح",
        "account": account_id,
        "withdrawn": amount,
        "balance": accounts[account_id]
    })


# =====================================
# تحويل
# ضعيف عمداً (ثغرة حالة السباق)
# =====================================

@app.route("/transfer", methods=["POST"])
def transfer():

    data = request.get_json(silent=True) or {}

    sender = str(data.get("from", ""))
    receiver = str(data.get("to", ""))
    amount = data.get("amount")

    if sender not in accounts or receiver not in accounts:
        return jsonify({
            "error": "الحساب غير موجود"
        }), 404

    if sender == receiver:
        return jsonify({
            "error": "لا يمكن التحويل إلى نفس الحساب"
        }), 400

    if type(amount) is not int or amount <= 0:
        return jsonify({
            "error": "مبلغ غير صالح"
        }), 400

    # الخطوة 1: قراءة الأرصدة
    sender_balance = accounts[sender]
    receiver_balance = accounts[receiver]

    # الخطوة 2: التحقق من رصيد المرسل
    if sender_balance < amount:
        record_transaction("transfer", f"{sender} -> {receiver}", amount, False)
        return jsonify({
            "error": "الرصيد غير كافٍ"
        }), 400

    # الخطوة 3: نافذة زمنية ضعيفة لحالة السباق
    time.sleep(RACE_DELAY)

    # الخطوة 4: تحديث الأرصدة
    accounts[sender] = sender_balance - amount
    accounts[receiver] = receiver_balance + amount
    record_transaction("transfer", f"{sender} -> {receiver}", amount, True)

    return jsonify({
        "message": "تم التحويل بنجاح",
        "from": sender,
        "to": receiver,
        "amount": amount,
        "sender_balance": accounts[sender],
        "receiver_balance": accounts[receiver]
    })


# =====================================
# إعادة ضبط البنك
# =====================================

@app.route("/reset", methods=["POST"])
def reset():

    accounts["1001"] = 1000
    accounts["1002"] = 500

    with history_lock:
        transaction_history.clear()

    return jsonify({
        "message": "تمت إعادة ضبط البنك بنجاح",
        "accounts": accounts
    })


# =====================================
# تشغيل الخادم
# =====================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        threaded=True,
        debug=False
    )