import os

print("cwd:", os.getcwd())
print("__file__:", __file__)
print("dirname(__file__):", os.path.dirname(__file__))
print("abspath(__file__):", os.path.abspath(__file__))
print("dirname(abspath(__file__)):", os.path.dirname(os.path.abspath(__file__)))
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
print("static_dir:", static_dir)
print("exists:", os.path.exists(static_dir))
assets_dir = os.path.join(static_dir, "assets")
print("assets_dir:", assets_dir)
print("exists:", os.path.exists(assets_dir))
