"""
Frame0 MCP Server - A FastMCP implementation of all Frame0 tools
This server provides 28 tools for creating and managing shapes, pages, and designs.

Supports both SSE (Server-Sent Events) and HTTP streaming modes.

Usage:
  SSE mode:  python frame0_mcp_server.py --transport sse
  HTTP mode: python frame0_mcp_server.py --transport stdio
"""

from fastmcp import FastMCP
from typing import Optional, List, Literal
import argparse
import httpx
import os
from pathlib import Path

# Frame0 API Configuration
FRAME0_API_BASE_URL = "https://endopoditic-anissa-unyieldingly.ngrok-free.dev"
FRAME0_API_KEY = os.getenv("FRAME0_API_KEY", "")

# Initialize FastMCP server
mcp = FastMCP(
    "Frame0 MCP Server",
    instructions="A comprehensive MCP server providing 28 tools for Frame0 design operations including shape creation, manipulation, and page management."
)

# Helper function to make Frame0 API calls
def call_frame0_api(command: str, args: dict = None) -> dict:
    """Make HTTP request to Frame0 API server using the execute_command endpoint.
    
    Args:
        command: Frame0 command name (e.g., 'page:add', 'shape:create-shape')
        args: Command arguments
    
    Returns:
        dict: API response with success status and data
    """
    try:
        url = f"{FRAME0_API_BASE_URL}/execute_command"
        headers = {
            "Content-Type": "application/json",
        }
        
        # Add API key if available
        if FRAME0_API_KEY:
            headers["Authorization"] = f"Bearer {FRAME0_API_KEY}"
        
        payload = {
            "command": command,
            "args": args or {}
        }
        
        with httpx.Client(timeout=30.0) as client:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            result = response.json()
            
            # Check if command execution was successful
            if not result.get("success", False):
                return {
                    "success": False,
                    "error": result.get("error", "Command execution failed")
                }
            
            return {
                "success": True,
                "data": result.get("data")
            }
            
    except httpx.ConnectError as e:
        return {
            "success": False,
            "error": f"Cannot connect to Frame0 API server at {FRAME0_API_BASE_URL}. Please ensure Frame0 desktop app is running and API server is enabled on port 58320.",
            "details": str(e)
        }
    except httpx.HTTPStatusError as e:
        return {
            "success": False,
            "error": f"Frame0 API returned error status {e.response.status_code}",
            "details": e.response.text
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Unexpected error calling Frame0 API: {str(e)}",
            "details": str(type(e).__name__)
        }


# Arrowhead conversion helper
def convert_arrowhead(arrowhead: str) -> str:
    """Convert MCP arrowhead names to Frame0 internal names."""
    ARROWHEAD_MAP = {
        "none": "flat",
        "arrow": "arrow",
        "bar": "bar",
        "circle": "circle",
        "circle-filled": "circle-filled",
        "circle-plus": "circle-plus",
        "cross": "cross",
        "crowfoot-many": "crowfoot-many",
        "crowfoot-one": "crowfoot-one",
        "crowfoot-one-many": "crowfoot-one-many",
        "crowfoot-only-one": "crowfoot-only-one",
        "crowfoot-zero-many": "crowfoot-zero-many",
        "crowfoot-zero-one": "crowfoot-zero-one",
        "diamond": "diamond",
        "diamond-filled": "diamond-filled",
        "dot": "dot",
        "plus": "plus",
        "solid-arrow": "solid-arrow",
        "square": "square",
        "triangle": "triangle",
        "triangle-filled": "triangle-filled"
    }
    return ARROWHEAD_MAP.get(arrowhead, "flat")


# ============================================================================
# SHAPE CREATION TOOLS (9 tools)
# ============================================================================

@mcp.tool(
    description="Creates a frame container shape in Frame0. Frames are containers for other shapes. "
                "INPUT: frameType (phone/tablet/desktop/browser/watch/tv), name (string), fillColor (hex string). "
                "OUTPUT: JSON with success status, created frame details including frameType, name, and fillColor."
)
def create_frame(
    frameType: Literal["phone", "tablet", "desktop", "browser", "watch", "tv"],
    name: str,
    fillColor: str = "#ffffff"
) -> dict:
    """Create a frame shape in Frame0. Must add a new page before you create a new frame."""
    FRAME_NAME = {
        "phone": "Phone", "tablet": "Tablet", "desktop": "Desktop",
        "browser": "Browser", "watch": "Watch", "tv": "TV"
    }
    FRAME_SIZE = {
        "phone": {"width": 320, "height": 690},
        "tablet": {"width": 600, "height": 800},
        "desktop": {"width": 800, "height": 600},
        "browser": {"width": 800, "height": 600},
        "watch": {"width": 198, "height": 242},
        "tv": {"width": 960, "height": 570}
    }
    FRAME_HEADER_HEIGHT = {
        "phone": 0, "tablet": 0, "desktop": 32,
        "browser": 76, "watch": 0, "tv": 0
    }
    
    frameName = FRAME_NAME[frameType]
    frameSize = FRAME_SIZE[frameType]
    frameHeaderHeight = FRAME_HEADER_HEIGHT[frameType]
    
    result = call_frame0_api("shape:create-shape-from-library-by-query", args={
        "query": f"{frameName}&@Frame",
        "shapeProps": {
            "name": name,
            "left": 0,
            "top": -frameHeaderHeight,
            "width": frameSize["width"],
            "height": frameSize["height"] + frameHeaderHeight,
            "fillColor": fillColor
        },
        "convertColors": True
    })
    
    if result.get("success"):
        call_frame0_api("view:fit-to-screen", args={})
        return {
            "success": True,
            "message": f"Frame '{name}' of type '{frameType}' created successfully",
            "frameType": frameType,
            "name": name,
            "shapeId": result.get("data", {}).get("id"),
            "data": result.get("data")
        }
    return result


@mcp.tool(
    description="Creates a rectangle shape with customizable position, size, colors, and rounded corners."
)
def create_rectangle(
    name: str, left: float, top: float, width: float, height: float,
    parentId: Optional[str] = None, fillColor: str = "#ffffff",
    strokeColor: str = "#000000", corners: List[float] = [0, 0, 0, 0]
) -> dict:
    """Create a rectangle shape in Frame0."""
    args = {
        "type": "Rectangle",
        "shapeProps": {
            "name": name, "left": left, "top": top,
            "width": width, "height": height,
            "fillColor": fillColor, "strokeColor": strokeColor, "corners": corners
        },
        "convertColors": True
    }
    if parentId:
        args["parentId"] = parentId
    
    result = call_frame0_api("shape:create-shape", args=args)
    if result.get("success"):
        return {
            "success": True,
            "message": f"Rectangle '{name}' created successfully",
            "name": name,
            "shapeId": result.get("data", {}).get("id"),
            "data": result.get("data")
        }
    return result


@mcp.tool(
    description="Creates an ellipse or circle shape with customizable position, size, and colors."
)
def create_ellipse(
    name: str, left: float, top: float, width: float, height: float,
    parentId: Optional[str] = None, fillColor: str = "#ffffff", strokeColor: str = "#000000"
) -> dict:
    """Create an ellipse shape in Frame0."""
    args = {
        "type": "Ellipse",
        "shapeProps": {
            "name": name, "left": left, "top": top,
            "width": width, "height": height,
            "fillColor": fillColor, "strokeColor": strokeColor
        },
        "convertColors": True
    }
    if parentId:
        args["parentId"] = parentId
    
    result = call_frame0_api("shape:create-shape", args=args)
    if result.get("success"):
        return {
            "success": True,
            "message": f"Ellipse '{name}' created successfully",
            "name": name,
            "shapeId": result.get("data", {}).get("id"),
            "data": result.get("data")
        }
    return result


@mcp.tool(
    description="Creates a text shape with customizable content, position, type, font size, and color."
)
def create_text(
    name: str, left: float, top: float, text: str,
    parentId: Optional[str] = None,
    type: Optional[Literal["label", "paragraph", "heading", "link", "normal"]] = None,
    fontSize: Optional[float] = None, fontColor: str = "#000000", width: Optional[float] = None
) -> dict:
    """Create a text shape in Frame0."""
    shape_props = {
        "name": name, "left": left, "top": top, "text": text,
        "fontColor": fontColor, "wordWrap": type == "paragraph"
    }
    if fontSize:
        shape_props["fontSize"] = fontSize
    if width:
        shape_props["width"] = width
    
    args = {"type": "Text", "shapeProps": shape_props, "convertColors": True}
    if parentId:
        args["parentId"] = parentId
    
    result = call_frame0_api("shape:create-shape", args=args)
    if result.get("success"):
        return {
            "success": True,
            "message": f"Text '{name}' created successfully",
            "name": name,
            "textType": type,
            "shapeId": result.get("data", {}).get("id"),
            "data": result.get("data")
        }
    return result


@mcp.tool(
    description="Creates a straight line shape between two points with customizable color."
)
def create_line(
    name: str, x1: float, y1: float, x2: float, y2: float,
    parentId: Optional[str] = None, strokeColor: str = "#000000"
) -> dict:
    """Create a line shape in Frame0."""
    args = {
        "type": "Line",
        "shapeProps": {
            "name": name,
            "path": [[x1, y1], [x2, y2]],
            "tailEndType": "flat",
            "headEndType": "flat",
            "strokeColor": strokeColor,
            "lineType": "straight"
        },
        "convertColors": True
    }
    if parentId:
        args["parentId"] = parentId
    
    result = call_frame0_api("shape:create-shape", args=args)
    if result.get("success"):
        return {
            "success": True,
            "message": f"Line '{name}' created successfully",
            "name": name,
            "shapeId": result.get("data", {}).get("id"),
            "data": result.get("data")
        }
    return result


@mcp.tool(
    description="Creates a polygon or polyline shape from multiple points with customizable fill, stroke, and closure."
)
def create_polygon(
    name: str, points: List[dict],
    parentId: Optional[str] = None, closed: bool = True,
    fillColor: str = "#ffffff", strokeColor: str = "#000000"
) -> dict:
    """Create a polygon or polyline shape in Frame0."""
    path = [[point["x"], point["y"]] for point in points]
    
    # Check if path is already closed
    pathClosed = (path[0][0] == path[-1][0] and path[0][1] == path[-1][1])
    
    # Close path if needed
    if closed and not pathClosed:
        path.append(path[0])
    
    args = {
        "type": "Line",
        "shapeProps": {
            "name": name,
            "path": path,
            "tailEndType": "flat",
            "headEndType": "flat",
            "strokeColor": strokeColor,
            "lineType": "straight"
        },
        "convertColors": True
    }
    if parentId:
        args["parentId"] = parentId
    
    result = call_frame0_api("shape:create-shape", args=args)
    if result.get("success"):
        return {
            "success": True,
            "message": f"Polygon '{name}' created successfully",
            "name": name,
            "shapeId": result.get("data", {}).get("id"),
            "data": result.get("data")
        }
    return result


@mcp.tool(
    description="Creates a connector line between two shapes with customizable arrowheads and color."
)
def create_connector(
    name: str, startId: str, endId: str,
    parentId: Optional[str] = None, strokeColor: str = "#000000",
    startArrowhead: Literal[
        "none", "arrow", "bar", "circle", "circle-filled", "circle-plus", "cross",
        "crowfoot-many", "crowfoot-one", "crowfoot-one-many", "crowfoot-only-one",
        "crowfoot-zero-many", "crowfoot-zero-one", "diamond", "diamond-filled",
        "dot", "plus", "solid-arrow", "square", "triangle", "triangle-filled"
    ] = "none",
    endArrowhead: Literal[
        "none", "arrow", "bar", "circle", "circle-filled", "circle-plus", "cross",
        "crowfoot-many", "crowfoot-one", "crowfoot-one-many", "crowfoot-only-one",
        "crowfoot-zero-many", "crowfoot-zero-one", "diamond", "diamond-filled",
        "dot", "plus", "solid-arrow", "square", "triangle", "triangle-filled"
    ] = "none"
) -> dict:
    """Create a connector shape in Frame0."""
    args = {
        "tailId": startId,
        "headId": endId,
        "shapeProps": {
            "name": name,
            "tailEndType": convert_arrowhead(startArrowhead),
            "headEndType": convert_arrowhead(endArrowhead),
            "strokeColor": strokeColor
        },
        "convertColors": True
    }
    if parentId:
        args["parentId"] = parentId
    
    result = call_frame0_api("shape:create-connector", args=args)
    if result.get("success"):
        return {
            "success": True,
            "message": f"Connector '{name}' created successfully",
            "name": name,
            "shapeId": result.get("data", {}).get("id"),
            "data": result.get("data")
        }
    return result


@mcp.tool(
    description="Creates an icon shape from available icon library with customizable size, position, and color."
)
def create_icon(
    name: str, left: float, top: float,
    size: Literal["small", "medium", "large", "extra-large"],
    parentId: Optional[str] = None, strokeColor: str = "#000000"
) -> dict:
    """Create an icon shape in Frame0."""
    size_value = {"small": 16, "medium": 24, "large": 32, "extra-large": 48}[size]
    
    args = {
        "iconName": name,
        "shapeProps": {
            "left": left,
            "top": top,
            "width": size_value,
            "height": size_value,
            "strokeColor": strokeColor
        },
        "convertColors": True
    }
    if parentId:
        args["parentId"] = parentId
    
    result = call_frame0_api("shape:create-icon", args=args)
    if result.get("success"):
        return {
            "success": True,
            "message": f"Icon '{name}' created successfully",
            "name": name,
            "shapeId": result.get("data", {}).get("id"),
            "data": result.get("data")
        }
    return result


@mcp.tool(
    description="Creates an image shape from base64 encoded data with support for PNG, JPEG, WEBP, and SVG formats."
)
def create_image(
    name: str,
    mimeType: Literal["image/png", "image/jpeg", "image/webp", "image/svg+xml"],
    imageData: str, left: float, top: float,
    parentId: Optional[str] = None
) -> dict:
    """Create an image shape in Frame0."""
    args = {
        "mimeType": mimeType,
        "imageData": imageData,
        "shapeProps": {"name": name, "left": left, "top": top}
    }
    if parentId:
        args["parentId"] = parentId
    
    result = call_frame0_api("shape:create-image", args=args)
    if result.get("success"):
        return {
            "success": True,
            "message": f"Image '{name}' created successfully",
            "name": name,
            "shapeId": result.get("data", {}).get("id"),
            "data": result.get("data")
        }
    return result


# ============================================================================
# SHAPE MANIPULATION TOOLS (7 tools)
# ============================================================================

@mcp.tool(
    description="Updates properties of an existing shape including dimensions, colors, text content, and styling."
)
def update_shape(
    shapeId: str, name: Optional[str] = None, width: Optional[float] = None,
    height: Optional[float] = None, fillColor: Optional[str] = None,
    strokeColor: Optional[str] = None, corners: Optional[List[float]] = None,
    text: Optional[str] = None, fontSize: Optional[float] = None,
    fontColor: Optional[str] = None
) -> dict:
    """Update properties of a shape in Frame0."""
    update_props = {}
    if name is not None:
        update_props["name"] = name
    if width is not None:
        update_props["width"] = width
    if height is not None:
        update_props["height"] = height
    if fillColor is not None:
        update_props["fillColor"] = fillColor
    if strokeColor is not None:
        update_props["strokeColor"] = strokeColor
    if corners is not None:
        update_props["corners"] = corners
    if text is not None:
        update_props["text"] = text
    if fontSize is not None:
        update_props["fontSize"] = fontSize
    if fontColor is not None:
        update_props["fontColor"] = fontColor
    
    result = call_frame0_api("shape:update-shape", args={
        "shapeId": shapeId,
        "shapeProps": update_props,
        "convertColors": True
    })
    
    if result.get("success"):
        return {
            "success": True,
            "message": f"Shape '{shapeId}' updated successfully",
            "shapeId": shapeId,
            "data": result.get("data")
        }
    return result


@mcp.tool(
    description="Duplicates an existing shape with optional offset positioning and parent assignment."
)
def duplicate_shape(
    shapeId: str, dx: Optional[float] = None,
    dy: Optional[float] = None, parentId: Optional[str] = None
) -> dict:
    """Duplicate a shape in Frame0."""
    args = {"shapeIdArray": [shapeId]}
    if dx is not None:
        args["dx"] = dx
    if dy is not None:
        args["dy"] = dy
    if parentId is not None:
        args["parentId"] = parentId
    
    result = call_frame0_api("edit:duplicate", args=args)
    if result.get("success"):
        duplicated_id = result.get("data", [None])[0]
        # Get shape data
        shape_result = call_frame0_api("shape:get-shape", args={"shapeId": duplicated_id})
        return {
            "success": True,
            "message": f"Shape '{shapeId}' duplicated successfully",
            "shapeId": shapeId,
            "newShapeId": duplicated_id,
            "data": shape_result.get("data")
        }
    return result


@mcp.tool(
    description="Permanently deletes a shape from Frame0."
)
def delete_shape(shapeId: str) -> dict:
    """Delete a shape in Frame0."""
    result = call_frame0_api("edit:delete", args={"shapeIdArray": [shapeId]})
    if result.get("success"):
        return {
            "success": True,
            "message": f"Shape '{shapeId}' deleted successfully",
            "shapeId": shapeId
        }
    return result


@mcp.tool(
    description="Moves a shape by specified delta X and Y values."
)
def move_shape(shapeId: str, dx: float, dy: float) -> dict:
    """Move a shape in Frame0."""
    result = call_frame0_api("shape:move", args={"shapeId": shapeId, "dx": dx, "dy": dy})
    if result.get("success"):
        return {
            "success": True,
            "message": f"Shape '{shapeId}' moved by dx={dx}, dy={dy}",
            "shapeId": shapeId,
            "dx": dx,
            "dy": dy
        }
    return result


@mcp.tool(
    description="Aligns multiple shapes using various alignment types including positioning, z-order, and distribution."
)
def align_shapes(
    alignType: Literal[
        "bring-to-front", "send-to-back", "align-left", "align-right",
        "align-horizontal-center", "align-top", "align-bottom",
        "align-vertical-center", "distribute-horizontally", "distribute-vertically"
    ],
    shapeIdArray: List[str]
) -> dict:
    """Align shapes in Frame0."""
    COMMAND_MAP = {
        "bring-to-front": "align:bring-to-front",
        "send-to-back": "align:send-to-back",
        "align-left": "align:align-left",
        "align-right": "align:align-right",
        "align-horizontal-center": "align:align-center",
        "align-top": "align:align-top",
        "align-bottom": "align:align-bottom",
        "align-vertical-center": "align:align-middle",
        "distribute-horizontally": "align:horizontal-distribute",
        "distribute-vertically": "align:vertical-distribute"
    }
    
    command = COMMAND_MAP[alignType]
    result = call_frame0_api(command, args={"shapeIdArray": shapeIdArray})
    
    if result.get("success"):
        return {
            "success": True,
            "message": f"Shapes aligned with type '{alignType}'",
            "alignType": alignType,
            "shapeCount": len(shapeIdArray)
        }
    return result


@mcp.tool(
    description="Groups multiple shapes together into a single group container."
)
def group(shapeIdArray: List[str], parentId: Optional[str] = None) -> dict:
    """Group shapes in Frame0."""
    args = {"shapeIdArray": shapeIdArray}
    if parentId is not None:
        args["parentId"] = parentId
    
    result = call_frame0_api("shape:group", args=args)
    if result.get("success"):
        group_id = result.get("data")
        # Get group data
        group_result = call_frame0_api("shape:get-shape", args={"shapeId": group_id})
        return {
            "success": True,
            "message": f"Grouped {len(shapeIdArray)} shapes",
            "shapeCount": len(shapeIdArray),
            "groupId": group_id,
            "data": group_result.get("data")
        }
    return result


@mcp.tool(
    description="Ungroups a group, breaking it apart into individual shapes."
)
def ungroup(groupId: str) -> dict:
    """Ungroup a group in Frame0."""
    result = call_frame0_api("shape:ungroup", args={"shapeIdArray": [groupId]})
    if result.get("success"):
        return {
            "success": True,
            "message": f"Group '{groupId}' ungrouped successfully",
            "groupId": groupId
        }
    return result


# ============================================================================
# SHAPE UTILITIES TOOLS (3 tools)
# ============================================================================

@mcp.tool(
    description="Searches available icon library by keyword to find matching icons by name or tags."
)
def search_icons(keyword: Optional[str] = None) -> dict:
    """Search icon shapes available in Frame0."""
    result = call_frame0_api("shape:get-available-icons", args={})
    
    if result.get("success"):
        icons = result.get("data", [])
        
        # Filter icons if keyword provided
        if keyword:
            keyword_lower = keyword.lower()
            icons = [
                icon for icon in icons
                if isinstance(icon, dict) and (
                    keyword_lower in icon.get("name", "").lower() or
                    any(keyword_lower in tag.lower() for tag in icon.get("tags", []))
                )
            ]
        
        return {
            "success": True,
            "message": f"Icon search completed for keyword: {keyword}",
            "keyword": keyword,
            "results": icons
        }
    return result


@mcp.tool(
    description="Sets a clickable link on a shape to navigate to a URL, another page, or perform an action."
)
def set_link(
    shapeId: str,
    linkType: Literal["none", "web", "page", "action:backward"],
    url: Optional[str] = None,
    pageId: Optional[str] = None
) -> dict:
    """Set a link from a shape to a URL or a page in Frame0."""
    link_props = {"linkType": linkType}
    if url:
        link_props["url"] = url
    if pageId:
        link_props["pageId"] = pageId
    
    result = call_frame0_api("shape:set-link", args={
        "shapeId": shapeId,
        "linkProps": link_props
    })
    
    if result.get("success"):
        return {
            "success": True,
            "message": f"Link set for shape '{shapeId}' with type '{linkType}'",
            "shapeId": shapeId,
            "linkType": linkType
        }
    return result


@mcp.tool(
    description="Exports a shape as an image file in PNG, JPEG, or WEBP format."
)
def export_shape_as_image(
    shapeId: str,
    format: Literal["image/png", "image/jpeg", "image/webp"] = "image/png"
) -> dict:
    """Export shape as image in Frame0."""
    # First, get the shape to find its pageId
    shape_result = call_frame0_api("shape:get-shape", args={"shapeId": shapeId})
    
    if not shape_result.get("success"):
        return shape_result
    
    shape_data = shape_result.get("data", {})
    page_id = shape_data.get("pageId")
    
    # Export the shape as image
    result = call_frame0_api("file:export-image", args={
        "pageId": page_id,
        "shapeIdArray": [shapeId],
        "format": format,
        "fillBackground": True
    })
    
    if result.get("success"):
        return {
            "success": True,
            "message": f"Shape '{shapeId}' exported as {format}",
            "shapeId": shapeId,
            "format": format,
            "imageData": result.get("data")
        }
    return result


# ============================================================================
# PAGE MANAGEMENT TOOLS (9 tools)
# ============================================================================

@mcp.tool(
    description="Adds a new page to the Frame0 project and sets it as the current active page."
)
def add_page(name: str) -> dict:
    """Add a new page in Frame0. The added page becomes the current page."""
    result = call_frame0_api("page:add", args={"pageProps": {"name": name}})
    
    if result.get("success"):
        page_data = result.get("data", {})
        return {
            "success": True,
            "message": f"Page '{name}' added successfully",
            "name": name,
            "pageId": page_data.get("id", f"page_{name}"),
            "data": page_data
        }
    return result


@mcp.tool(
    description="Updates the name of an existing page."
)
def update_page(pageId: str, name: str) -> dict:
    """Update a page in Frame0."""
    result = call_frame0_api("page:update", args={
        "pageId": pageId,
        "pageProps": {"name": name}
    })
    
    if result.get("success"):
        updated_id = result.get("data")
        # Get updated page data
        page_result = call_frame0_api("page:get", args={"pageId": updated_id})
        return {
            "success": True,
            "message": f"Page '{pageId}' updated successfully",
            "pageId": updated_id,
            "name": name,
            "data": page_result.get("data")
        }
    return result


@mcp.tool(
    description="Duplicates an existing page including all its shapes and creates a new page with a new name."
)
def duplicate_page(pageId: str, name: str) -> dict:
    """Duplicate a page in Frame0."""
    result = call_frame0_api("page:duplicate", args={
        "pageId": pageId,
        "pageProps": {"name": name}
    })
    
    if result.get("success"):
        duplicated_id = result.get("data")
        # Get duplicated page data
        page_result = call_frame0_api("page:get", args={
            "pageId": duplicated_id,
            "exportShapes": True
        })
        return {
            "success": True,
            "message": f"Page '{pageId}' duplicated as '{name}'",
            "pageId": pageId,
            "name": name,
            "newPageId": duplicated_id,
            "data": page_result.get("data")
        }
    return result


@mcp.tool(
    description="Permanently deletes a page and all its shapes from the Frame0 project."
)
def delete_page(pageId: str) -> dict:
    """Delete a page in Frame0."""
    result = call_frame0_api("page:delete", args={"pageId": pageId})
    if result.get("success"):
        return {
            "success": True,
            "message": f"Page '{pageId}' deleted successfully",
            "pageId": pageId
        }
    return result


@mcp.tool(
    description="Retrieves the ID of the currently active page."
)
def get_current_page_id() -> dict:
    """Get ID of the current page in Frame0."""
    result = call_frame0_api("page:get-current-page", args={})
    if result.get("success"):
        return {
            "success": True,
            "message": "Current page ID retrieved",
            "currentPageId": result.get("data")
        }
    return result


@mcp.tool(
    description="Sets the current active page by its ID."
)
def set_current_page_by_id(pageId: str) -> dict:
    """Set current page by ID in Frame0."""
    result = call_frame0_api("page:set-current-page", args={"pageId": pageId})
    if result.get("success"):
        return {
            "success": True,
            "message": f"Current page set to '{pageId}'",
            "pageId": pageId
        }
    return result


@mcp.tool(
    description="Retrieves detailed data for a specific page, optionally including all shapes on that page."
)
def get_page(pageId: Optional[str] = None, exportShapes: bool = True) -> dict:
    """Get page data in Frame0."""
    args = {"exportShapes": exportShapes}
    if pageId:
        args["pageId"] = pageId
    
    result = call_frame0_api("page:get", args=args)
    if result.get("success"):
        return {
            "success": True,
            "message": "Page data retrieved",
            "pageId": pageId or "current_page",
            "exportShapes": exportShapes,
            "data": result.get("data")
        }
    return result


@mcp.tool(
    description="Retrieves data for all pages in the Frame0 project, optionally including shapes data."
)
def get_all_pages(exportShapes: bool = False) -> dict:
    """Get all pages data in Frame0."""
    result = call_frame0_api("doc:get", args={
        "exportPages": True,
        "exportShapes": exportShapes
    })
    
    if result.get("success"):
        doc_data = result.get("data", {})
        pages = doc_data.get("children", [])
        return {
            "success": True,
            "message": "All pages data retrieved",
            "exportShapes": exportShapes,
            "pages": pages
        }
    return result


@mcp.tool(
    description="Exports a page as an image file in PNG, JPEG, or WEBP format."
)
def export_page_as_image(
    pageId: Optional[str] = None,
    format: Literal["image/png", "image/jpeg", "image/webp"] = "image/png"
) -> dict:
    """Export page as image in Frame0."""
    args = {"format": format, "fillBackground": True}
    if pageId:
        args["pageId"] = pageId
    
    result = call_frame0_api("file:export-image", args=args)
    if result.get("success"):
        return {
            "success": True,
            "message": f"Page exported as {format}",
            "pageId": pageId or "current_page",
            "format": format,
            "imageData": result.get("data")
        }
    return result


# ============================================================================
# SERVER STARTUP
# ============================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Frame0 MCP Server")
    parser.add_argument(
        "--transport",
        type=str,
        choices=["sse", "stdio"],
        default="sse",
        help="Transport mode: 'sse' for Server-Sent Events (HTTP streaming), 'stdio' for standard I/O"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port number for SSE mode (default: 8000)"
    )
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="Host address for SSE mode (default: 0.0.0.0)"
    )

    args = parser.parse_args()

    if args.transport == "sse":
        print(f"🚀 Starting Frame0 MCP Server in SSE mode on {args.host}:{args.port}")
        print(f"📡 Server will be available at: http://{args.host}:{args.port}")
        print(f"🔗 SSE endpoint: http://{args.host}:{args.port}/sse")
        mcp.run(transport="sse", host=args.host, port=args.port)
    else:
        print("🚀 Starting Frame0 MCP Server in STDIO mode")
        print("📡 Server is ready to receive MCP protocol messages via stdin/stdout")
        mcp.run()
