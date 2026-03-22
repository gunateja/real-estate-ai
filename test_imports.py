import sys
sys.path.insert(0, '/app')
sys.path.insert(0, '/app/modules')
print("Testing imports...")
from app.core.config import settings
print(f"Config OK - env: {settings.ENVIRONMENT}")
from app.db.session import Base
print("DB session OK")
from app.api.v1.router import api_router
print("Router OK")
print("All imports successful!")
