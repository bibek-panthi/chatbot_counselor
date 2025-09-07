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

                # --- THIS IS THE FIX ---
                # Only process the message if it's a text message from a user.
                # This ignores status updates about messages the bot has sent.
                if 'text' not in message_data:
                    return 'OK', 200 # Not a user message, ignore it.

                from_number = message_data['from']
                user_question = message_data['text']['body']
                
                print(f"Received '{user_question}' from {from_number}")

                # Get the user's past conversation, or start a new one
                user_history = conversation_history.get(from_number, [])

                # Use your RAG logic to get an answer, now with history
                context = retrieve_hybrid_context(user_question)
                answer = generate_answer(user_question, context, user_history)

                # Update the history with the new exchange
                user_history.append({"role": "user", "content": user_question})
                user_history.append({"role": "assistant", "content": answer})
                conversation_history[from_number] = user_history
                
                # Send the answer back to the user in staggered chunks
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

def send_staggered_messages(to_number, full_message_text):
    """Breaks a message into chunks and sends them with realistic delays."""
    message_chunks = break_into_realistic_messages(full_message_text)

    if not message_chunks:
        return

    # Initial "thinking" delay
    time.sleep(random.uniform(1.5, 3.0))

    for i, chunk in enumerate(message_chunks):
        _send_single_message(to_number, chunk)
        
        # If not the last message, add a "typing" delay
        if i < len(message_chunks) - 1:
            delay = random.uniform(0.8, 2.0) + len(chunk) * random.uniform(0.03, 0.06)
            time.sleep(delay)

if __name__ == '__main__':
    app.run(port=5000, debug=True)