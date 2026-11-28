from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import uuid

router = APIRouter()

class LoginRequest(BaseModel):
    email: str
    password: str

# Mock users for MVP
MOCK_USERS = {
    "planner@aasc.com": {
        "id": "USR-101",
        "name": "Sarah Chen",
        "email": "planner@aasc.com",
        "role": "Supply Chain Planner"
    },
    "manager@aasc.com": {
        "id": "USR-102",
        "name": "Marcus Johnson",
        "email": "manager@aasc.com",
        "role": "Supply Chain Manager"
    }
}

@router.post("/login")
async def login(credentials: LoginRequest):
    # In MVP, we accept 'password' for the mocked users
    if credentials.email in MOCK_USERS and credentials.password == "password":
        user = MOCK_USERS[credentials.email]
        # Return a fake token along with user info
        return {
            "token": f"mock-token-{uuid.uuid4()}",
            "user": user
        }
    
    raise HTTPException(status_code=401, detail="Invalid credentials")
