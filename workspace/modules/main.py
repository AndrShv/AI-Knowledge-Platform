import uvicorn
from fastapi import FastAPI
from modules.api.authcontroller import auth_router
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
ai_knowledge_base_app = FastAPI()
ai_knowledge_base_app.include_router(router=auth_router, prefix="/auth")
if __name__ == "__main__":
    uvicorn.run("main:ai_knowledge_base_app", host="127.0.0.1", port=8001, reload=True)