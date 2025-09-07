import os
import requests
import json
import time
import random
from flask import Flask, request
from dotenv import load_dotenv
from rag_core import retrieve_hybrid_context, generate_answer
from message_utils import break_into_realistic_messages # <--- Import our new function

load_dotenv()

app = Flask(__name__)

# In-memory storage for conversation history. Key: user's phone number.
conversation_history = {}
processed_message_ids = set()

# Load credentials from .env
WHATSAPP_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
VERIFY_TOKEN = "your_secret_verify_token" # Can be any string

@app.route('/webhook', methods=['GET', 'POST'])
def webhook():
    if request.method == 'GET':
        # Verification step
        mode = request.args.get('hub.mode')
        token = request.args.get('hub.verify_token')
        challenge = request.args.get('hub.challenge')
        if mode == 'subscribe' and token == VERIFY_TOKEN:
            print("WEBHOOK VERIFIED")
            return challenge, 200
        else:
            return 'Forbidden', 403

    if request.method == 'POST':
        data = request.get_json()
        if data.get('object'):
            if (data.get('entry') and data['entry'][0].get('changes') and 
                data['entry'][0]['changes'][0].get('value') and 
                data['entry'][0]['changes'][0]['value'].get('messages') and 
                data['entry'][0]['changes'][0]['value']['messages'][0]):
                
                message_data = data['entry'][0]['changes'][0]['value']['messages'][0]

                if 'text' not in message_data:
                    return 'OK', 200

                # --- THE FIX: Check if we've already processed this message ---
                message_id = message_data.get('id')
                if message_id in processed_message_ids:
                    print(f"Ignoring duplicate message ID: {message_id}")
                    return 'OK', 200 # Acknowledge the request but do nothing
                
                # Add the new message ID to our set
                processed_message_ids.add(message_id)

                from_number = message_data['from']
                user_question = message_data['text']['body']
                
                print(f"Received '{user_question}' from {from_number} (ID: {message_id})")

                # ... (the rest of your logic is the same) ...
                user_history = conversation_history.get(from_number, [])
                context = retrieve_hybrid_context(user_question)
                answer = generate_answer(user_question, context, user_history)
                user_history.append({"role": "user", "content": user_question})
                user_history.append({"role": "assistant", "content": answer})
                conversation_history[from_number] = user_history
                send_staggered_messages(from_number, answer)

        return 'OK', 200

def _send_single_message(to_number, message_text):
    """Sends one message chunk via the WhatsApp API."""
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

def _send_typing_indicator(to_number):
    """Sends the 'is typing...' indicator to the user."""
    url = f"https://graph.facebook.com/v18.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_number,
        "type": "typing_action"
    }
    try:
        requests.post(url, headers=headers, json=data, timeout=5)
    except requests.exceptions.RequestException as e:
        print(f"Error sending typing indicator: {e}")


def send_staggered_messages(to_number, full_message_text):
    """Breaks a message into chunks and sends them with realistic delays and typing indicators."""
    
    # --- FIX: Don't chunk short messages ---
    if len(full_message_text.split()) < 30:
        _send_typing_indicator(to_number)
        # Simulate thinking for a short response
        time.sleep(random.uniform(1.5, 4.0))
        _send_single_message(to_number, full_message_text)
        return

    message_chunks = break_into_realistic_messages(full_message_text)

    if not message_chunks:
        return

    # Initial "thinking" delay
    _send_typing_indicator(to_number)
    time.sleep(random.uniform(3.0, 7.0))

    for i, chunk in enumerate(message_chunks):
        # Send the typing indicator again before sending the chunk
        _send_typing_indicator(to_number)
        
        # --- FIX: Longer, more variable delay based on chunk length ---
        delay = random.uniform(1.0, 2.5) + len(chunk) * random.uniform(0.05, 0.1)
        time.sleep(delay)

        _send_single_message(to_number, chunk)
        
        # Add a small pause after sending, unless it's the last message
        if i < len(message_chunks) - 1:
            time.sleep(random.uniform(0.5, 1.5))

if __name__ == '__main__':
    app.run(port=5000, debug=True)