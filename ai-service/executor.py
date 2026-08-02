import json
from web_tools import web_search, fetch_page, extract_table, fetch_json


def execute_tool_call(tool_call):
    """Route un tool_call vers la bonne fonction et retourne le resultat"""
    try:
        args = json.loads(tool_call.function.arguments)
    except json.JSONDecodeError:
        return [{"error": "Arguments JSON invalides"}]

    name = tool_call.function.name

    if name == "web_search":
        return web_search(args.get("query", ""), args.get("max_results", 5))
    elif name == "fetch_page":
        return fetch_page(args.get("url", ""))
    elif name == "extract_table":
        return extract_table(args.get("url", ""))
    elif name == "fetch_json":
        return fetch_json(args.get("url", ""))
    else:
        return [{"error": f"Outil inconnu: {name}"}]
