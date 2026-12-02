import os
import requests

API_URL = "https://megatec-center.com"
USERNAME = os.environ.get("MEGA_USER")
API_KEY = os.environ.get("MEGA_KEY")

def send_request(payload):
    if not USERNAME or not API_KEY:
        return {"status": False, "message": "بيانات الربط (MEGA_USER / MEGA_KEY) غير مضبوطة في إعدادات Render."}
    
    # إضافة ترويسة متصفح لتجنب حظر الحماية (Cloudflare / WAF)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json"
    }
    
    try:
        response = requests.post(
            API_URL,
            auth=(USERNAME.strip(), API_KEY.strip()),
            data=payload,
            headers=headers,
            timeout=20
        )
        
        # التحقق مما إذا كان الرد فارغاً
        if not response.text or not response.text.strip():
            return {
                "status": False, 
                "message": f"السيرفر أعاد رداً فارغاً (كود الحالة: {response.status_code}). تأكد من تفعيل الـ IP لدى ميجا سنتر."
            }
            
        # محاولة قراءة الرد كـ JSON
        try:
            return response.json()
        except ValueError:
            # في حال أعاد السيرفر صفحة HTML أو نصاً عادياً بدلاً من JSON
            snippet = response.text.strip()[:150]
            return {
                "status": False, 
                "message": f"رد غير مفهوم من السيرفر (كود {response.status_code}):\n{snippet}"
            }
            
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
