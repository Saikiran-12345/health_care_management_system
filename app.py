import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Add the project directory to python path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app import create_app, db

# Create application instance
app = create_app()

if __name__ == "__main__":
    with app.app_context():
        print("CareFlow Initialization: Checking database schemas...")
        try:
            # Check or create schemas
            db.create_all()
            print("Database schemas created/verified successfully.")
            
            # Check if seeding is required (e.g. if User table is empty)
            from app.models.user import User
            if db.session.query(User).count() == 0:
                print("Database is empty. Executing seed script...")
                from scripts.seed_db import seed_database
                seed_database()
                print("Seeding completed successfully.")
            else:
                print("Database tables present and not empty. Skipping initial seeding.")
        except Exception as e:
            print(f"Database verification warning: {e}")
            import traceback
            traceback.print_exc()
            
    # Read server config
    host = os.getenv("FLASK_RUN_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_RUN_PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "True").lower() == "true"
    
    print(f"Starting CareFlow Web Server on http://{host}:{port}...")
    app.run(host=host, port=port, debug=debug)
