import os

from starlette.staticfiles import StaticFiles

static_dir = os.path.join(os.getcwd(), "static", "assets")
sf = StaticFiles(directory=static_dir)
print("Directory:", sf.directory)
print("Exists:", os.path.exists(static_dir))
print("Files:", os.listdir(static_dir))

# Test the static files app
from starlette.testclient import TestClient

app = StaticFiles(directory=static_dir)
client = TestClient(app)
response = client.get("/index-gEnzwng_.js")
print("Test response:", response.status_code)
