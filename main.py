import hmac
import hashlib
import time
from flask import Flask, request, jsonify, send_from_directory
import requests

app = Flask(__name__, static_folder='.', static_url_path='')

# =================================================================
# ГОЛОВНІ НАЛАШТУВАННЯ БЕЗПЕКИ (Вставте свої реальні дані сюди)
# =================================================================
TG_BOT_TOKEN = 'YOUR_TELEGRAM_BOT_TOKEN'  # Токен від BotFather
TG_CHAT_ID = 'YOUR_TELEGRAM_CHAT_ID'      # ID чату або групи куди надсилати
WFP_MERCHANT_ACCOUNT = 'test_merch_n1'    # Ваш Merchant ID у WayForPay
WFP_SECRET_KEY = 'flk3409ref0c39902flk3190lfe3490l'  # Ваш Секретний Ключ у WayForPay
WFP_DOMAIN = 'yourdomain.com'             # Домен вашого сайту

@app.route('/')
def serve_index():
    return send_from_directory('.', 'index.html')

@app.route('/api/create-order', methods=['POST'])
def create_order():
    data = request.json
    if not data:
        return jsonify({"success": False, "message": "Дані відсутні"}), 400

    name = data.get('name')
    phone = data.get('phone')
    email = data.get('email', 'Не вказано')
    city = data.get('city', 'Не вказано')
    delivery = data.get('delivery')
    subType = data.get('subType')
    items = data.get('items', [])
    total = data.get('total', 0)

    # Генерація унікального ID замовлення та мітки часу
    order_reference = f"ID_CENTER_{int(time.time())}"
    order_date = int(time.time())

    # 1. ВІДПРАВКА СПОВІЩЕННЯ В TELEGRAM
    msg = f"🛍 <b>Нове замовлення: {order_reference}</b>\n\n"
    msg += f"👤 <b>Клієнт:</b> {name}\n"
    msg += f"📞 <b>Телефон:</b> {phone}\n"
    msg += f"✉️ <b>Зв'язок:</b> {email}\n"
    msg += f"📍 <b>Адреса/Відділення:</b> {city}\n"
    msg += f"🚚 <b>Доставка:</b> {delivery} ({subType})\n\n"
    msg += "<b>Обрані послуги:</b>\n"

    prod_names = []
    prod_prices = []
    prod_counts = []

    for item in items:
        msg += f"- {item['name']} (x{item['qty']}) = {item['price'] * item['qty']} ₴\n"
        prod_names.append(str(item['name']))
        prod_prices.append(str(item['price']))
        prod_counts.append(str(item['qty']))

    msg += f"\n💰 <b>Разом до оплати: {total} ₴</b>"

    try:
        requests.post(f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage", json={
            "chat_id": TG_CHAT_ID,
            "text": msg,
            "parse_mode": "HTML"
        })
    except Exception as e:
        print(f"Помилка відправки в Telegram: {e}")

    # 2. СТВОРЕННЯ СЕКРЕТНОГО ЦИФРОВОГО ПІДПИСУ ДЛЯ WAYFORPAY
    # За регламентом WayForPay параметри з'єднуються через крапку з комою
    sign_fields = [
        WFP_MERCHANT_ACCOUNT,
        WFP_DOMAIN,
        order_reference,
        str(order_date),
        str(total),
        'UAH'
    ]
    sign_fields.extend(prod_names)
    sign_fields.extend(prod_counts)
    sign_fields.extend(prod_prices)

    sign_string = ';'.join(sign_fields)
    signature = hmac.new(WFP_SECRET_KEY.encode('utf-8'), sign_string.encode('utf-8'), hashlib.md5).hexdigest()

    # Повертаємо згенеровані дані для платіжної форми
    return jsonify({
        "success": True,
        "wfp_data": {
            "action": "https://secure.wayforpay.com/pay",
            "fields": {
                "merchantAccount": WFP_MERCHANT_ACCOUNT,
                "merchantDomainName": WFP_DOMAIN,
                "merchantSignature": signature,
                "orderReference": order_reference,
                "orderDate": order_date,
                "amount": str(total),
                "currency": "UAH",
                "productName[]": prod_names,
                "productPrice[]": prod_prices,
                "productCount[]": prod_counts,
                "clientFirstName": name,
                "clientPhone": phone,
                "clientEmail": email
            }
        }
    })

if __name__ == '__main__':
    print("Сервер запущено! Перейдіть за посиланням: http://127.0.0.1:5000")
    app.run(debug=True, port=5000)