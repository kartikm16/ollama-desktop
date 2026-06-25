import os
import sys
import json 
from ollama import chat
import subprocess



messages=[]
tools=[
            {
            "type": "function",
            "function": {
                "name": "Read",
                "description": "Read and return the contents of a file",
                "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                    "type": "string",
                    "description": "The path to the file to read"
                    }
                },
                "required": ["file_path","id"]
                }
            }},
            {
            "type": "function",
            "function": {
                "name": "Write",
                "description": "Write content to a file",
                "parameters": {
                "type": "object",
                "required": ["file_path", "content","id"],
                "properties": {
                    "file_path": {
                    "type": "string",
                    "description": "The path of the file to write to"
                    },
                    "content": {
                    "type": "string",
                    "description": "The content to write to the file"
                    }
                }
                }
            }
            },
            {
                "type": "function",
                "function": {
                    "name": "Bash",
                    "description": "Execute a shell command",
                    "parameters": {
                    "type": "object",
                    "required": ["command","id"],
                    "properties": {
                        "command": {
                        "type": "string",
                        "description": "The command to execute"
                        }
                    }
                    }
                }
                }]
       
def main():
    while True:
        prompt=input("User: ")
        messages.append({"role": "user", "content": prompt})
        agent()
def agent():
    global tools,messages
    while True:
        # print(f"messages: {messages}")
        stream = chat(
        model="qwen3",
        messages=messages,
        tools=tools,
        stream=True
        )
        content=""
        tool_calls=False
        print('------------------------------------------------THINKING--------------------------------------')
        for chunk in stream:
            if chunk.message.thinking:
                print(chunk.message.thinking,end="",flush=True)
            if chunk.message.content:
                content+=chunk.message.content
            if chunk.message.tool_calls:
                tool_calls=chunk.message.tool_calls
        print('------------------------------------------------------------------------------------------------')
        # if not chat.choices or len(chat.choices) == 0:
        #     raise RuntimeError("no choices in response")
        
        response={
            "role":"assistant",
            "content":content,
            "tool_calls":tool_calls
        }
     
        messages.append(response)
        if not tool_calls:
            print(f"ChadGPT:{response['content']}")
            return
                
        else:
            for tool in tool_calls:
                fun=tool.function.name
                result=""
                arguments=tool.function.arguments
                if fun == "Read": 
                    result=Read(arguments)
                elif fun == "Write":
                    result=Write(arguments)
                elif fun == "Bash":
                    result=Bash(arguments)
                messages.append({"role":"tool","arguments":arguments,"content":result})
            

       

def Read(arguments):
    file_path = arguments["file_path"]
    try:
        with open(file_path) as file:
            content = file.read();
            return content
    except Exception as e:
        return e

def Write(arguments):
    file_path= arguments['file_path']
    content = arguments['content']
    try:
        with open(file_path,"w") as file:
            file.write(content)
    except Exception as e:
        return f"Error: {str(e)}"
    return content
def Bash(arguments):
    command=arguments['command']
    print(f"command {command}")
    try:
        result=subprocess.run(command,shell=True,capture_output=True,text=True)
    except Exception as e:
        return f"Error: {str(e)}"
    print(f"result: {result}")
    if result.stderr == '':
        return result.stdout
    else : return result.stderr
if __name__ == "__main__":
    main()
