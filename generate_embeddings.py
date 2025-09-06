import os
from dotenv import load_dotenv
from supabase import create_client, Client
from sentence_transformers import SentenceTransformer

print("--- Starting Embedding Generation ---")
load_dotenv()

# --- 1. Connect to Database and Model ---
supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(supabase_url, supabase_key)
print("✅ Connected to Supabase.")

model = SentenceTransformer('all-MiniLM-L6-v2')
print("✅ Embedding model loaded.")

# --- 2. Fetch Data ---
# Fetch all rows where the embedding is not yet set
# The fix is here: use .is_('embedding', None)
response = supabase.table('temp').select('club_name, description').is_('embedding', None).execute()

if not response.data:
    print("✅ No new clubs to embed. All entries are up to date.")
    exit()

clubs_to_embed = response.data
print(f"Found {len(clubs_to_embed)} clubs that need embeddings.")

# --- 3. Generate and Update Embeddings ---
for club in clubs_to_embed:
    if club['description']:
        print(f"Embedding: '{club['club_name']}'...")
        # Generate the vector embedding for the description
        embedding = model.encode(club['description']).tolist()
        
        # Save the embedding back to the corresponding row in Supabase
        supabase.table('temp').update({'embedding': embedding}).eq('club_name', club['club_name']).execute()
    else:
        print(f"Skipping '{club['club_name']}' due to empty description.")

print("\n--- ✅ Embedding generation complete! ---")