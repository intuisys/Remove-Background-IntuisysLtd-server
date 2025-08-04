try:
    import fastapi
    import uvicorn
    import rembg
    from PIL import Image
    print("✅ All packages installed successfully!")
    print(f"FastAPI version: {fastapi.__version__}")
    print(f"Uvicorn version: {uvicorn.__version__}")
except ImportError as e:
    print(f"❌ Missing package: {e}")