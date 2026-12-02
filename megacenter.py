import os
import requests

API_URL = "https://megatec-center.com"
USERNAME = os.environ.get("MEGA_USER")
API_KEY = os.environ.get("MEGA_KEY")

def send_request(payload):
    if not USERNAME or not API_KEY:
        return {"status": False, "message": "بيانات الربط (Username/API Key) غير مضبوطة في السيرفر."}
    try:
        response = requests.post(
            API_URL,
            auth=(USERNAME, API_KEY),
            data=payload,
            timeout=20
        )
        return response.json()
    except requests.exceptions.Timeout:
        return {"status": False, "message": "انتهت مهلة الاتصال بسيرفر ميجا سنتر."}
    except Exception as e:
        return {"status": False, "message": f"خطأ في الاتصال: {str(e)}"}

def get_balance():
    return send_request({"request": "balance"})

def get_services():
    return send_request({"request": "servicelist"})

def place_order(service_id, reference_id, player_id, quantity=None):
    payload = {
        "request": "neworder",
        "service": str(service_id).strip(),
        "reference": str(reference_id).strip(),
        "player_id": str(player_id).strip()
    }
    if quantity:
        payload["quantity"] = str(quantity).strip()
    return send_request(payload)

def check_order_status(order_id):
    return send_request({
        "request": "orderstatus",
        "id": str(order_id).strip()
    })
