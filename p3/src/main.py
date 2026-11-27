from p2.src.main import app
from p3.src.patcher import router as patcher_router

app.include_router(patcher_router)
