import os
import json
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()  # Load environment variables from .env file

CHAT_FOLDER = os.getenv("CHAT_FOLDER", "chat_history")  # Default to "chat_history" if not set




def save_chat(path, messages, title=None):
    os.makedirs(CHAT_FOLDER, exist_ok=True)  # Ensure the chat folder exists

    if path is None:
        filename = f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        path = os.path.join(CHAT_FOLDER, filename)

    data = {
        "title": messages[0]["content"][:50] if messages else "Untitled Chat",
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "messages": messages,
    }
    
    # write a temporary file first to avoid data loss
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    os.replace(temp_path, path)  # Atomically replace the old file with the new one

    return path




# load a chat from a JSON file
def load_chat(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return data


# list saved chats, most recently modified first
def list_chats():
    if not os.path.exists(CHAT_FOLDER):
        return []

    chats = []
    for filename in os.listdir(CHAT_FOLDER):
        if filename.endswith(".json"):
            path = os.path.join(CHAT_FOLDER, filename)
            data = load_chat(path)
            if data is None:
                print(f"Warning: Could not load chat from {path}. Skipping.")
                continue

            chats.append(
                {
                    "path": path,
                    "title": data.get("title", "Untitled Chat"),
                    "updated": data.get("updated",""),
                    "count": len(data["messages"]),
                }
            )

    # Sort by modified time, most recent first
    chats.sort(key=lambda x: x["updated"], reverse=True)
    return chats