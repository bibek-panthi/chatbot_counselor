import os
from supabase import create_client, Client
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
import pprint

# --- 1. Initialization ---
print("--- Starting Diagnostic Test ---")
load_dotenv()

# Load API keys and URLs from .env file
supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_KEY")
if not supabase_url or not supabase_key:
    raise ValueError("Supabase credentials missing from .env file.")

# Connect to Supabase
print("Connecting to Supabase...")
supabase: Client = create_client(supabase_url, supabase_key)
print("✅ Connected to Supabase.")

# Load the local sentence transformer model
print("Loading embedding model...")
model = SentenceTransformer('all-MiniLM-L6-v2')
print("✅ Model loaded.")

# --- 2. The Test Function ---
def run_test(test_query):
    """
    Takes a query, finds the top 10 most similar documents in the database,
    and prints them along with their similarity score, no matter how low.
    """
    print(f"\n--- Running test for query: '{test_query}' ---")
    
    # Create an embedding for the query
    query_embedding = model.encode(test_query).tolist()

    # Search the database with a VERY low threshold to catch everything
    results = supabase.rpc('match_documents', {
        'query_embedding': query_embedding,
        'match_threshold': 0.1,  # Set extremely low to see ALL potential matches
        'match_count': 10
    }).execute()

    if not results.data:
        print("\n[RESULT] ❌ TEST FAILED: The search returned ZERO documents.")
        print("   - This means either the database is empty or the 'match_documents' SQL function is not working.")
    else:
        print("\n[RESULT] ✅ TEST PASSED: The search returned the following documents:")
        print("   - Review these results. The 'similarity' score shows how relevant the database thinks each chunk is.")
        pprint.pprint(results.data)

# --- 3. Main Execution ---
if __name__ == '__main__':
    # First, let's check if the table is empty
    try:
        count_result = supabase.table('documents').select('*', count='exact').execute()
        doc_count = count_result.count
        print(f"\n--- Database Check ---")
        print(f"Found {doc_count} total documents in your database.")
        if doc_count == 0:
            print("   - CRITICAL ERROR: Your database is empty. Please run the 'website_crawler.py' script again.")
            exit()
    except Exception as e:
        print(f"\nCRITICAL ERROR: Could not count documents in the database: {e}")
        exit()

    # Now, run the diagnostic tests
    run_test("what clubs are available?")
    run_test("information about AoIT Academy")
    run_test("what AP courses can I take?")
