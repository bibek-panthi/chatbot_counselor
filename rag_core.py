import os
from openai import OpenAI
from sentence_transformers import SentenceTransformer
from supabase import create_client, Client
from dotenv import load_dotenv

# --- 1. Initialization (runs only once when the server starts) ---
load_dotenv()
supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_KEY")
openai_api_key = os.getenv("OPENAI_API_KEY")

supabase: Client = create_client(supabase_url, supabase_key)
retrieval_model = SentenceTransformer('all-MiniLM-L6-v2')
generation_client = OpenAI(api_key=openai_api_key)
print("✅ RAG Core Initialized Successfully.")

# --- 2. The RAG Core Functions ---
def retrieve_hybrid_context(user_question):
    # ... (your existing retrieve_hybrid_context function) ...
    query_embedding = retrieval_model.encode(user_question).tolist()
    results = supabase.rpc('match_temp_clubs', {
        'query_embedding': query_embedding,
        'match_threshold': 0.4, # Adjust as needed
        'match_count': 5
    }).execute().data
    return results

def format_context_for_prompt(documents):
    # ... (your existing format_context_for_prompt function) ...
    context_text = ""
    for doc in documents:
        if 'club_name' in doc:
            context_text += f"Source: Club List\nClub Name: {doc['club_name']}\nAdvisor: {doc.get('staff_advisor', 'N/A')}\nDescription: {doc['description']}\n---\n"
    return context_text

def generate_answer(user_question, context_documents):
    # ... (your existing generate_answer function) ...
    formatted_context = format_context_for_prompt(context_documents)
    system_prompt = "You are a helpful guidance counselor for Cox Mill High School..." # Keep your full prompt
    user_prompt = f"CONTEXT:\n{formatted_context}\n\nSTUDENT'S QUESTION:\n{user_question}\n\nYOUR HELPFUL ANSWER:"
    
    if not context_documents:
         return "I'm sorry, but I couldn't find any specific information about that in the school's database."

    response = generation_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    )
    return response.choices[0].message.content