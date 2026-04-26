import webview
import os
import sys

def get_app_root():
    """Return the runtime root for both source mode and PyInstaller mode."""
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


APP_ROOT = get_app_root()
BACKEND_PATH = os.path.join(APP_ROOT, 'backend')

# Add backend directory to sys.path when available
if os.path.isdir(BACKEND_PATH) and BACKEND_PATH not in sys.path:
    sys.path.insert(0, BACKEND_PATH)

from api.excel_api import ExcelApi
from api.image_api import ImageApi
from api.pdf_api import PdfApi
from api.file_api import FileApi
from api.ai_api import AiApi
from api.settings_api import SettingsApi

class Api:
    def __init__(self):
        self.excel = ExcelApi()
        self.image = ImageApi()
        self.pdf = PdfApi()
        self.file = FileApi()
        self.ai = AiApi()
        self.settings = SettingsApi()

def get_entrypoint():
    # If in development, point to the Vite dev server
    # In production, point to the built frontend files
    dev_url = "http://localhost:5173"
    prod_path = os.path.join(APP_ROOT, "frontend", "dist", "index.html")
    
    # Simple check: if dist exists, use it, otherwise use dev server
    # Note: In real app, use environment variables or CLI flags
    if os.path.exists(prod_path):
        return prod_path
    return dev_url

if __name__ == '__main__':
    api = Api()
    
    # Create the window
    window = webview.create_window(
        '办公工具箱 (Office Toolkit)', 
        url=get_entrypoint(),
        js_api=api,
        width=1024,
        height=768
    )
    
    # Start the webview application
    webview.start(debug=not getattr(sys, 'frozen', False))
