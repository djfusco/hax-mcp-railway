# app.py - Railway-ready MCP Server
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import os
import subprocess
import json

app = FastAPI(title="HAX MCP Server on Railway")

# Add CORS middleware for web access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class MCPRequest(BaseModel):
    method: str
    params: dict = {}

class MCPResponse(BaseModel):
    result: dict = {}
    error: str = None

def run_hax_command(cmd_args):
    """Execute HAX CLI commands"""
    try:
        # Railway has longer timeouts, so we can be more generous
        result = subprocess.run(['npx', '@haxtheweb/create'] + cmd_args, 
                              capture_output=True, text=True, timeout=300)
        return {
            "success": True,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": "Command timed out"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.post("/mcp")
async def handle_mcp_request(request: MCPRequest):
    """Handle MCP protocol requests"""
    
    if request.method == "tools/list":
        return MCPResponse(result={
            "tools": [
                {
                    "name": "hax_start",
                    "description": "Start HAX interactive CLI with ASCII art and prompts",
                    "inputSchema": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                },
                {
                    "name": "hax_webcomponent",
                    "description": "Create a new HAX-capable web component with i18n and DDD support",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Name of the web component (e.g., 'my-element')"
                            },
                            "yes_to_all": {
                                "type": "boolean",
                                "description": "Skip prompts and use defaults",
                                "default": False
                            },
                            "path": {
                                "type": "string", 
                                "description": "Custom path for the component"
                            }
                        },
                        "required": ["name"]
                    }
                },
                {
                    "name": "hax_site",
                    "description": "Create a new HAXsite (HAXcms, single site)",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Name of the site (e.g., 'mysite')"
                            },
                            "yes_to_all": {
                                "type": "boolean",
                                "description": "Skip prompts and use defaults",
                                "default": False
                            },
                            "path": {
                                "type": "string",
                                "description": "Custom path for the site"
                            }
                        },
                        "required": ["name"]
                    }
                },
                {
                    "name": "hax_audit",
                    "description": "Audit web components for HAX DDD compliance",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "Path to audit (defaults to current directory)"
                            },
                            "format": {
                                "type": "string",
                                "enum": ["json", "yaml"],
                                "description": "Output format",
                                "default": "json"
                            },
                            "verbose": {
                                "type": "boolean",
                                "description": "Verbose output",
                                "default": False
                            }
                        },
                        "required": []
                    }
                },
                {
                    "name": "hax_help",
                    "description": "Get help for HAX CLI commands",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "command": {
                                "type": "string",
                                "description": "Specific command to get help for (webcomponent, site, audit)"
                            }
                        },
                        "required": []
                    }
                },
                {
                    "name": "get_weather",
                    "description": "Get weather for a location", 
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "location": {"type": "string"}
                        },
                        "required": ["location"]
                    }
                }
            ]
        })
    
    elif request.method == "tools/call":
        tool_name = request.params.get("name")
        arguments = request.params.get("arguments", {})
        
        if tool_name == "hax_start":
            result = run_hax_command(["start"])
            return MCPResponse(result={
                "content": [
                    {
                        "type": "text",
                        "text": f"HAX Start Output:\n{result.get('stdout', '')}\n{result.get('stderr', '')}"
                    }
                ]
            })
            
        elif tool_name == "hax_webcomponent":
            name = arguments.get("name")
            cmd_args = ["webcomponent", name]
            
            if arguments.get("yes_to_all"):
                cmd_args.append("--y")
            if arguments.get("path"):
                cmd_args.extend(["--path", arguments["path"]])
                
            result = run_hax_command(cmd_args)
            return MCPResponse(result={
                "content": [
                    {
                        "type": "text",
                        "text": f"Created web component '{name}':\n{result.get('stdout', '')}\n{result.get('stderr', '')}"
                    }
                ]
            })
            
        elif tool_name == "hax_site":
            name = arguments.get("name")
            cmd_args = ["site", name]
            
            if arguments.get("yes_to_all"):
                cmd_args.append("--y")
            if arguments.get("path"):
                cmd_args.extend(["--path", arguments["path"]])
                
            result = run_hax_command(cmd_args)
            return MCPResponse(result={
                "content": [
                    {
                        "type": "text", 
                        "text": f"Created HAX site '{name}':\n{result.get('stdout', '')}\n{result.get('stderr', '')}"
                    }
                ]
            })
            
        elif tool_name == "hax_audit":
            cmd_args = ["audit"]
            
            if arguments.get("path"):
                cmd_args.extend(["--path", arguments["path"]])
            if arguments.get("format"):
                cmd_args.extend(["--format", arguments["format"]])
            if arguments.get("verbose"):
                cmd_args.append("--v")
                
            result = run_hax_command(cmd_args)
            return MCPResponse(result={
                "content": [
                    {
                        "type": "text",
                        "text": f"HAX Audit Results:\n{result.get('stdout', '')}\n{result.get('stderr', '')}"
                    }
                ]
            })
            
        elif tool_name == "hax_help":
            cmd_args = ["help"]
            if arguments.get("command"):
                cmd_args.append(arguments["command"])
                
            result = run_hax_command(cmd_args)
            return MCPResponse(result={
                "content": [
                    {
                        "type": "text",
                        "text": f"HAX Help:\n{result.get('stdout', '')}"
                    }
                ]
            })
        
        elif tool_name == "get_weather":
            location = arguments.get("location", "Unknown")
            return MCPResponse(result={
                "content": [
                    {
                        "type": "text",
                        "text": f"Weather in {location}: Sunny, 72°F"
                    }
                ]
            })
    
    return MCPResponse(error="Method not supported")

@app.get("/")
async def root():
    return {"message": "HAX MCP Server is running on Railway!", "docs": "/docs"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "platform": "railway"}

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)