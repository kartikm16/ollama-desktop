from __future__ import annotations

from pathlib import Path

from agent.core.tool_manager import Tool, ToolContext, ToolResult, ToolSpec
from agent.tools.common import text_schema, workspace_path


def media_tools() -> list[Tool]:
    return [
        Tool(
            spec=ToolSpec(
                name="pdf_extract_text",
                description="Extract text from a PDF when pypdf is installed.",
                parameters_schema=text_schema({"path": {"type": "string"}}, ["path"]),
            ),
            handler=extract_pdf_text,
        ),
        Tool(
            spec=ToolSpec(
                name="image_ocr",
                description="Run OCR on an image when pytesseract/Pillow are installed.",
                parameters_schema=text_schema({"path": {"type": "string"}}, ["path"]),
            ),
            handler=ocr_image,
        ),
        Tool(
            spec=ToolSpec(
                name="vision_describe",
                description="Describe an image when a vision model integration is configured.",
                parameters_schema=text_schema({"path": {"type": "string"}}, ["path"]),
            ),
            handler=describe_image,
        ),
        Tool(
            spec=ToolSpec(
                name="clipboard_read",
                description="Read clipboard text when pyperclip is installed.",
                parameters_schema=text_schema({}, []),
            ),
            handler=read_clipboard,
        ),
    ]


def extract_pdf_text(args: dict, context: ToolContext) -> ToolResult:
    path = workspace_path(context.workspace, args["path"])
    try:
        from pypdf import PdfReader
    except ImportError:
        return ToolResult(ok=False, content="Install pypdf to use pdf.extract_text.")
    reader = PdfReader(str(path))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    return ToolResult(ok=True, content=text)


def ocr_image(args: dict, context: ToolContext) -> ToolResult:
    path = workspace_path(context.workspace, args["path"])
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        return ToolResult(ok=False, content="Install pytesseract and Pillow to use image.ocr.")
    return ToolResult(ok=True, content=pytesseract.image_to_string(Image.open(path)))


def describe_image(args: dict, context: ToolContext) -> ToolResult:
    path = workspace_path(context.workspace, args["path"])
    if not Path(path).exists():
        return ToolResult(ok=False, content=f"Image not found: {path}")
    return ToolResult(ok=False, content="No local vision provider is configured yet.")


def read_clipboard(args: dict, context: ToolContext) -> ToolResult:
    try:
        import pyperclip
    except ImportError:
        return ToolResult(ok=False, content="Install pyperclip to use clipboard.read.")
    return ToolResult(ok=True, content=pyperclip.paste())
