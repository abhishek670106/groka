"""
文件服务 API 路由
"""

import aiofiles.os
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request, Depends
from fastapi.responses import FileResponse, StreamingResponse
import httpx

from app.core.logger import logger
from app.core.storage import DATA_DIR
from app.core.config import get_config

router = APIRouter(tags=["Files"])

# 缓存根目录
BASE_DIR = DATA_DIR / "tmp"
IMAGE_DIR = BASE_DIR / "image"
VIDEO_DIR = BASE_DIR / "video"

# Grok assets base URL
ASSETS_BASE_URL = "https://assets.grok.com"


@router.get("/image/{filename:path}")
async def get_image(filename: str):
    """
    获取图片文件
    """
    if "/" in filename:
        filename = filename.replace("/", "-")

    file_path = IMAGE_DIR / filename

    if await aiofiles.os.path.exists(file_path):
        if await aiofiles.os.path.isfile(file_path):
            content_type = "image/jpeg"
            if file_path.suffix.lower() == ".png":
                content_type = "image/png"
            elif file_path.suffix.lower() == ".webp":
                content_type = "image/webp"

            # 增加缓存头，支持高并发场景下的浏览器/CDN缓存
            return FileResponse(
                file_path,
                media_type=content_type,
                headers={"Cache-Control": "public, max-age=31536000, immutable"},
            )

    logger.warning(f"Image not found: {filename}")
    raise HTTPException(status_code=404, detail="Image not found")


@router.get("/video/{filename:path}")
async def get_video(filename: str):
    """
    获取视频文件
    """
    if "/" in filename:
        filename = filename.replace("/", "-")

    file_path = VIDEO_DIR / filename

    if await aiofiles.os.path.exists(file_path):
        if await aiofiles.os.path.isfile(file_path):
            return FileResponse(
                file_path,
                media_type="video/mp4",
                headers={"Cache-Control": "public, max-age=31536000, immutable"},
            )

    logger.warning(f"Video not found: {filename}")
    raise HTTPException(status_code=404, detail="Video not found")


@router.get("/proxy/image")
async def proxy_image(url: str = None):
    """
    Reverse proxy for image URLs from assets.grok.com
    
    Query params:
        url: The full image URL to proxy (e.g., https://assets.grok.com/users/.../image.jpg)
    """
    from app.core.config import get_config
    from app.services.token.manager import get_token_manager
    
    if not url:
        return HTTPException(status_code=400, detail="Missing url parameter")
    
    # Validate the URL is from assets.grok.com
    if "assets.grok.com" not in url:
        return HTTPException(status_code=403, detail="Only assets.grok.com allowed")
    
    # Get token from token manager
    token_mgr = await get_token_manager()
    await token_mgr.reload_if_stale()
    token = token_mgr.get_token("ssoBasic")
    if not token:
        return HTTPException(status_code=503, detail="No token available")
    
    # Build cookie from token (token_mgr returns token without "sso=" prefix)
    cookie_parts = [f"sso={token}", f"sso-rw={token}"]
    
    # Add cf_clearance from config if available
    cf_clearance = get_config("proxy.cf_clearance", "")
    if cf_clearance:
        cookie_parts.append(f"cf_clearance={cf_clearance}")
    
    # Build headers
    headers = {
        "Cookie": "; ".join(cookie_parts),
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
        "Referer": "https://grok.com/",
        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "keep-alive",
    }
    
    async def fetch_and_stream():
        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                async with client.stream("GET", url, headers=headers) as response:
                    if response.status_code != 200:
                        logger.warning(f"Proxy image failed: {url} - Status: {response.status_code}")
                        yield b""
                        return
                    
                    async for chunk in response.aiter_bytes(chunk_size=8192):
                        yield chunk
        except httpx.RequestError as e:
            logger.error(f"Proxy image request error: {e}")
            yield b""
            return
    
    return StreamingResponse(
        fetch_and_stream(),
        media_type="image/jpeg",
        headers={
            "Cache-Control": "no-store",
            "Access-Control-Allow-Origin": "*",
        },
    )


@router.options("/proxy/image/{filename:path}")
async def proxy_image_options(filename: str):
    """Handle CORS preflight requests for proxy images."""
    return Response(
        status_code=200,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Max-Age": "3600",
        },
    )
