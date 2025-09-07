import os
from openai import OpenAI
from sentence_transformers import SentenceTransformer
from supabase import create_client, Client
from dotenv import load_dotenv
import pprint

# ==============================================================================
# --- SETTINGS ---
DEBUG_MODE = True
# ==============================================================================

# --- 1. Initialization ---
print("--- Initializing Hybrid Search Chatbot ---")
load_dotenv()
# Load API keys and URLs
supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_KEY")
# openai_api_key = os.getenv("GOOGLE_API_KEY")
openai_api_key = os.getenv("OPENAI_API_KEY")


if not all([supabase_url, supabase_key, openai_api_key]):
    raise ValueError("API keys/URLs are missing from .env file.")
print("All API keys and URLs are loaded.")

# Connect to Supabase
print("Connecting to Supabase...")
supabase: Client = create_client(supabase_url, supabase_key)
print("✅ Successfully connected to Supabase.")

# Load embedding model
print("Loading the local AI embedding model...")
retrieval_model = SentenceTransformer('all-MiniLM-L6-v2')
print("✅ Retrieval model loaded.")

# Configure Generative AI
print("Configuring the Generative AI (OpenAI)...")
generation_client = OpenAI(api_key=openai_api_key)
print("✅ Generative AI configured.")



# --- 2. The RAG Core Functions ---

# --- 2. The RAG Core Functions ---

def retrieve_hybrid_context(user_question):
    """
    Searches the 'temp' table for relevant club information.
    """
    query_embedding = retrieval_model.encode(user_question).tolist()

    # Let's lower the threshold to see what we get
    search_params = {
        'query_embedding': query_embedding,
        'match_threshold': 0.56, # Lowered significantly for debugging
        'match_count': 7
    }

    results = supabase.rpc('match_temp_clubs', search_params).execute().data
    
    if DEBUG_MODE:
        print("\n--- DEBUG: Search Results ---")
        print(f"Query: '{user_question}'")
        print(f"Threshold: {search_params['match_threshold']}")
        print("Raw results from Supabase:")
        pprint.pprint(results)
        print("---------------------------\n")

    return results

def format_context_for_prompt(documents):
    """Formats the retrieved structured data into a readable string for the AI."""
    context_text = ""
    for doc in documents:
        # This now only needs to handle the schema from the 'temp' table
        if 'club_name' in doc:
            context_text += f"Source: Club List\nClub Name: {doc['club_name']}\nAdvisor: {doc.get('staff_advisor', 'N/A')}\nDescription: {doc['description']}\n---\n"
    return context_text

# This function was duplicated, so it has been removed.

def generate_answer(user_question, context_documents):
    """
    Generates a conversational answer using OpenAI based on the structured context.
    """
    formatted_context = format_context_for_prompt(context_documents)

    system_prompt = """
    You are a helpful and expert guidance counselor for Cox Mill High School.
    A student has asked a question. Answer their question based ONLY on the provided context.
    You may use outside knowledge for the purposes of helping the student draft emails, or do
    other extracurricular related tasks. If you do not know something, simply say,
    "I'm sorry, but I couldn't find any specific information about that on the school's website."
    Don't use emojis, keep your answer concise, and respond like an older sister who is tired
    of answering questions about school. When possible, give top 3 answers like clubs, classes, internships,
    etc. Unless the user specifically asks for more detail.
    """

    user_prompt = f"""
    CONTEXT:
    {formatted_context}

    STUDENT'S QUESTION:
    {user_question}

    YOUR HELPFUL ANSWER:
    """
    
    response = generation_client.chat.completions.create(
        model="gpt-4o-mini", # You can also use "gpt-4" or other models
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    )
    return response.choices[0].message.content


# --- 3. The Main Chat Loop ---
def run_conversational_chat():
    print("\n--- 🤖 Welcome to the High School Guidance Counselor Chatbot ---")
    print("I am ready to answer your questions about clubs and courses.")
    print("Type 'quit' to exit.")

    while True:
        user_question = input("\n🧑 You: ")
        if user_question.lower() == 'quit':
            print("\n🤖 Goodbye!")
            break

        print("🧠 Searching the school's knowledge base...")
        context_documents = retrieve_hybrid_context(user_question)

        if not context_documents:
            print("\n🤖 I'm sorry, but I couldn't find any specific information about that on the school's website.")
        else:
            if DEBUG_MODE:
                print(f"Found {len(context_documents)} relevant document(s). Handing off to AI...")
            
            print("🤖 Generating an answer...")
            answer = generate_answer(user_question, context_documents)
            print(f"\n🤖 {answer}")

if __name__ == '__main__':
    run_conversational_chat()

