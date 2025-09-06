import os
from dotenv import load_dotenv

print("--- Attempting to load environment variables from .env file ---")

# This is the function that finds and loads the .env file
load_dotenv()

# Now, we try to get the variables
supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_KEY")

print(f"Value for SUPABASE_URL: {supabase_url}")
print(f"Value for SUPABASE_KEY: {supabase_key}")

print("\n--- Check complete ---")

if supabase_url and supabase_key:
    print("\n✅ SUCCESS: Both variables were loaded correctly.")
else:
    print("\n❌ FAILED: One or both variables are missing. Please check:")
    print("1. Is the file named EXACTLY `.env` (with a dot at the beginning)?")
    print("2. Is the `.env` file in the SAME FOLDER as this script?")
    print("3. Does the file contain the correct variable names (SUPABASE_URL and SUPABASE_KEY)?")
