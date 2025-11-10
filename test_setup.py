"""Quick setup test for TRAFFIX."""

import os
from dotenv import load_dotenv

print("🚦 TRAFFIX Setup Test\n" + "="*60)

# Load environment variables
load_dotenv()

# Check required variables
checks = {
    "OpenAI API Key": os.getenv("OPENAI_API_KEY"),
    "Tavily API Key": os.getenv("TAVILY_API_KEY"),
    "Database Host": os.getenv("DB_HOST"),
    "Database Name": os.getenv("DB_NAME"),
    "Database User": os.getenv("DB_USER"),
}

all_good = True

for name, value in checks.items():
    if value and value != "your_openai_api_key_here" and value != "your_tavily_api_key_here" and value != "your_db_user":
        print(f"✅ {name}: Configured")
    else:
        print(f"❌ {name}: NOT CONFIGURED")
        all_good = False

print("\n" + "="*60)

if all_good:
    print("✅ All required configuration set!")
    print("\nNext steps:")
    print("1. Test database connection")
    print("2. Install full dependencies: pip install -r requirements.txt")
    print("3. Run Streamlit: streamlit run ui/streamlit_app.py")
else:
    print("⚠️  Please edit .env file with your actual:")
    print("   - OpenAI API key")
    print("   - Tavily API key")
    print("   - Database credentials")

print("="*60)

