from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import dashboard, supply_chain, exceptions, auth, erp

app = FastAPI(title="AASC-MVP Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(supply_chain.router, prefix="/api/supply-chain", tags=["supply-chain"])
app.include_router(exceptions.router, prefix="/api/exceptions", tags=["exceptions"])
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(erp.router, prefix="/api/erp", tags=["erp"])

@app.get("/api/health")
async def health_check():
    return {"status": "ok"}
