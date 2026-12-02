import os
import requests

API_URL = "https://megatec-center.com"
USERNAME = os.environ.get("MEGA_USER", "").strip()
API_KEY = os.environ.get("MEGA_KEY", "").strip()

def send_request(payload):
    if not USERNAME or not API_KEY:
        return {"status": False, "message": "⚠️ لم يتم إضافة MEGA_USER أو MEGA_KEY في إعدادات Render."}
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json"
    }
    
    try:
        response = requests.post(
            API_URL,
            auth=(USERNAME, API_KEY),
            data=payload,
            headers=headers,
            timeout=25
        )
        
        if response.status_code == 403 or "cloudflare" in response.text.lower():
            return {"status": False, "message": "🚫 سيرفر الحماية حظر اتصال Render. الحل: استخدام سيرفر VPS بـ IP ثابت."}
            
        if not response.text.strip():
            return {"status": False, "message": "⚠️ السيرفر أعاد رداً فارغاً. تواصل مع دعم ميجا سنتر لتفعيل الـ API."}
            
        data = response.json()
        
        # ترجمة أشهر أكواد الخطأ من مستند ميجا سنتر
        code = data.get("code")
        if code == 401:
            data["message"] = "❌ اسم المستخدم أو مفتاح الـ API غير صحيح."
        elif code == 405:
            data["message"] = "❌ رصيدك الأساسي في ميجا سنتر لا يكفي لإتمام الطلب."
        elif code == 417:
            data["message"] = "🔒 خطأ IP (417): السيرفر يرفض الاتصال لأن IP الاستضافة غير مصرح به في حسابك."
            
        return data
    except Exception as e:
        return {"status": False, "message": f"❌ خطأ اتصال: {str(e)}"}

def get_balance():
    return send_request({"request": "balance"})

def get_services():
    return send_request({"request": "servicelist"})

def place_order(service_id, reference_id, player_id):
    return send_request({
        "request": "neworder",
        "service": str(service_id).strip(),
        "reference": str(reference_id).strip(),
        "player_id": str(player_id).strip()
    })

def check_order_status(order_id):
    return send_request({
        "request": "orderstatus",
        "id": str(order_id).strip()
    })
