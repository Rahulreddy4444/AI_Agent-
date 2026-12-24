# standard library imports
import atexit
import json
import os
from types import SimpleNamespace

# third-party imports
import requests
from openai import OpenAI
from  dotenv import load_dotenv

# local module imports
from memory import list_chats, load_chat, save_chat
import mcp_client
from tools import TOOLS as LOCAL_TOOLS, run_tool as run_local_tool
from Utilities.utilities import log

load_dotenv() #by default it will look for a .env file in the current directory

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)

mcp_client.start()  # Start the MCP client and connect to the server
atexit.register(lambda: mcp_client.stop())  # Ensure the mcp_client stops when the program exits


TOOLS = LOCAL_TOOLS + mcp_client.TOOLS  # Combine local tools with MCP tools 

system_message = {
    "role": "system",
    "content": "You are a helpful, humble assistant for employees of Zorvex Technology. "
               "Answer questions about programming and other topics clearly and directly. "
               "Use the provided knowledge-base context to answer company-specific questions, "
               "including policies, leave, benefits, and procedures. Treat that context as the "
               "source of truth; do not guess or invent company rules. If the context does not "
               "contain the answer or is unclear, say so and suggest contacting the appropriate "
               "company team. Use the available tools only when a request requires current time, "
               "weather, or city-related information. For other requests, answer directly without "
               "using tools. Do not imply that your capabilities are limited to those tools."
}
messages = [system_message]  # Initialize the conversation with the system message
chat_file_path = None  # Initialize chat file path to None


# safety limit to avoid infinite loops in case of tool-calling
MAX_STEPS = 5

def stream_chat(history): 
    stream = client.chat.completions.create(
        model=os.getenv("MODEL"),
        messages=history,
        tools=TOOLS,
        stream=True
    )

    full_response = ""
    calls = {}   # index -> tool call being built
    label_printed = False

    # streaming started
    try:
        for chunk in stream:
            if not chunk.choices:                       # some servers send chunks with no choices
                continue
            delta = chunk.choices[0].delta

            if not label_printed:
                print("Assistant:", end=" ", flush=True)
                label_printed = True

            # 1. streaming the assistant's response
            piece = delta.content
            if piece:
                print(piece, end="", flush=True) #streaming
                full_response += piece

            # 2. handling tool calls
            for tc in (delta.tool_calls or []):
                obj = calls.setdefault(
                    tc.index,
                    SimpleNamespace(id=None, function=SimpleNamespace(name="", arguments="")),
                )
                if tc.id:
                    obj.id = tc.id
                if tc.function and tc.function.name:
                    obj.function.name += tc.function.name
                if tc.function and tc.function.arguments:
                    obj.function.arguments += tc.function.arguments

    except KeyboardInterrupt:
        print("\nStreaming interrupted by user.")
        calls = {}  # Reset calls if interrupted    

    if label_printed:
        print() # for newline after the assistant's response

    calls_list = []
    for key in sorted(calls):
        calls_list.append(calls[key])

    return full_response, calls_list

def build_tool_calls_payload(tool_calls):
    """
    converts a list of tool call objects into a payload format suitable for sending to the model.
    Each tool call object is expected to have an 'id', 'function.name', and 'function.arguments' attribute.
    The function returns a list of dictionaries, where each dictionary represents a tool call with its id and function details.
    """
    payload = []
    for tool_call in tool_calls:
        payload.append({
            "id": tool_call.id,
            "function": {
                "name": tool_call.function.name,
                "arguments": tool_call.function.arguments
            }
        })
    return payload


# before starting the chat loop, check if there's a saved chat to load
existing_chats = list_chats()

if existing_chats:
    last_chat = existing_chats[0]  # get the most recent chat
    answer = input(f"Do you want to load the last chat titled '{last_chat['title']}'? (y/n): ").strip().lower()

    if answer == 'y':
        data = load_chat(last_chat['path'])
        if data:
            messages = [system_message] + data['messages']
            chat_file_path = last_chat['path']
            print(f"Loaded chat titled '{data.get('title', 'Untitled Chat')}' ({len(data['messages'])} messages).")

def showChat(existing_chats):
    for idx, chat in enumerate(existing_chats):
        print(f"{idx + 1}. {chat['title']} (Last updated: {chat['updated']}, Messages: {chat['count']})")

def run_tool(tool_call):
    """
    Determines whether to run a local tool or an MCP tool based on the tool's name.
    If the tool name exists in the local tools, it runs the local tool; otherwise, it runs the MCP tool.
    """
    func_name = tool_call.function.name

    if func_name in [tool['function']['name'] for tool in LOCAL_TOOLS]:
        return run_local_tool(tool_call)
    else:
        return mcp_client.run_tool(tool_call)

while True:

    user_input = input("\nUser: ")

    if user_input.lower() in ["exit", "quit", "bye"]:
        print("Exiting the chat. Goodbye!")
        break

    # now users can also give commands like /new, /resume, /chats, /delete etc. to manage chat sessions
    command = user_input.strip().lower()

    if command == "/new":
        messages = [system_message]  # Reset to only the system message
        chat_file_path = None  # Reset chat file path
        print("Started a new chat session.")
        continue

    if command == "/chats":
        existing_chats = list_chats()
        if not existing_chats:
            print("No saved chats found.")
        else:
            print("Saved Chats:")
            showChat(existing_chats)
        continue 

    if command == "/resume":
        existing_chats = list_chats()
        if not existing_chats:
            print("No saved chats to resume.")
            continue

        print("Select a chat to resume:")
        showChat(existing_chats)

        try:
            choice = int(input("Enter the number of the chat to resume: ")) - 1
            if 0 <= choice < len(existing_chats):
                selected_chat = existing_chats[choice]
                data = load_chat(selected_chat['path'])
                if data:
                    messages = [system_message] + data['messages']
                    chat_file_path = selected_chat['path']
                    print(f"Resumed chat titled '{data.get('title', 'Untitled Chat')}' ({len(data['messages'])} messages).")
                else:
                    print("Failed to load the selected chat or no data.")
            else:
                print("Invalid selection. Please try again.")
        except ValueError:
            print("Invalid input. Please enter a number corresponding to the chat you want to resume.")
        continue

    # if command == "delete":
        


    
    messages.append(
        {"role": "user", 
         "content": user_input}
    )

    #chain tool-calling 
    for step in range(MAX_STEPS):
        full_response, tool_calls = stream_chat(messages)
        
        # msg = response.choices[0].message

        if not tool_calls:
            break

        log(f"Step {step + 1}: model requested {len(tool_calls)} tool call(s).")

        # messages.append(msg)
        messages.append(
            {"role": "assistant",
            "content": full_response,
            "tool_calls": build_tool_calls_payload(tool_calls)}
        )

        for tool_call in tool_calls:
            result = run_tool(tool_call)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": str(result)
            })

    else:
        fallback_response = "Reached maximum steps without a final response. Please try again."
        messages.append({
            "role": "assistant", 
            "content": fallback_response})
        print("Assistant:", fallback_response)
        chat_file_path = save_chat(chat_file_path, messages[1:])
        continue

    messages.append({
        "role":"assistant",
        "content":full_response,
    })
    chat_file_path = save_chat(chat_file_path, messages[1:])
