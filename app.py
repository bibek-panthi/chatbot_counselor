import os
import requests
import json
from flask import Flask, request
from dotenv import load_dotenv
from rag_core import retrieve_hybrid_context, generate_answer

load_dotenv()

app = Flask(__name__)

# Load credentials from .env
WHATSAPP_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
VERIFY_TOKEN = "your_secret_verify_token" # Can be any string

@app.route('/webhook', methods=['GET', 'POST'])
def webhook():
    if request.method == 'GET':
        # This is the verification step from Meta
        if request.args.get('hub.mode') == 'subscribe' and request.args.get('hub.verify_token') == VERIFY_TOKEN:
            return request.args.get('hub.challenge'), 200
        else:
            return 'Verification token mismatch', 403
    
    if request.method == 'POST':
        # This is where you receive user messages
        data = request.get_json()
        if data.get('object'):
            if (data.get('entry') and data['entry'][0].get('changes') and 
                data['entry'][0]['changes'][0].get('value') and 
                data['entry'][0]['changes'][0]['value'].get('messages') and 
                data['entry'][0]['changes'][0]['value']['messages'][0]):
                
                message_data = data['entry'][0]['changes'][0]['value']['messages'][0]
                from_number = message_data['from']
                user_question = message_data['text']['body']
                
                print(f"Received '{user_question}' from {from_number}")

                # Use your RAG logic to get an answer
                context = retrieve_hybrid_context(user_question)
                answer = generate_answer(user_question, context)
                
                # Send the answer back to the user
                send_whatsapp_message(from_number, answer)

        return 'OK', 200

def send_whatsapp_message(to_number, message_text):
    url = f"https://graph.facebook.com/v18.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "text": {"body": message_text}
    }
    response = requests.post(url, headers=headers, json=data)
    print(f"WhatsApp API Response: {response.status_code}, {response.text}")

if __name__ == '__main__':
    app.run(port=5000, debug=True)