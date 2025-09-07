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

# Modify the function to accept a history parameter
def generate_answer(user_question, context_documents, history):
    formatted_context = format_context_for_prompt(context_documents)

    system_prompt = """
    YYou are a helpful and expert guidance counselor for Cox Mill High School.
    A student has asked a question. Answer their question based ONLY on the provided context.
    You may use outside knowledge for the purposes of helping the student draft emails, or do
    other extracurricular related tasks. If you do not know something, simply say,
    "I'm sorry, but I couldn't find any specific information about that on the school's website."
    Don't use emojis, keep your answer concise, and respond like an older sister who is tired
    of answering questions about school. When possible, give top 3 answers like clubs, classes, internships,
    etc. Unless the user specifically asks for more detail. End with thoughtful question to spark
    conversation. If you need more information, ask the student a question to clarify.
    """

    user_prompt = f"""
    CONTEXT:
    {formatted_context}

    STUDENT'S QUESTION:
    {user_question}

    YOUR HELPFUL ANSWER:
    """
    
    if not context_documents and not history: # Only give this message if there's no context AND no history
         return "I'm sorry, but I couldn't find any specific information about that in the school's database."

    # Combine the past conversation with the new system and user prompts
    messages_to_send = [
        {"role": "system", "content": system_prompt}
    ] + history + [
        {"role": "user", "content": user_prompt}
    ]

    response = generation_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages_to_send
    )
    return response.choices[0].message.content