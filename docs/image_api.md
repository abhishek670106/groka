# Image Generation API Documentation

## Overview

The [`image.py`](app/api/v1/image.py) file implements the **Image Generation API** endpoints for the Grok2API service. It provides OpenAI-compatible REST API endpoints for generating and editing images using the Grok Imagine models.

## Table of Contents

- [File Information](#file-information)
- [Architecture](#architecture)
- [Constants](#constants)
- [Request Models](#request-models)
- [Validation Functions](#validation-functions)
- [Helper Functions](#helper-functions)
- [API Endpoints](#api-endpoints)
- [Response Formats](#response-formats)
- [Error Handling](#error-handling)
- [Usage Examples](#usage-examples)

---

## File Information

| Property | Value |
|----------|-------|
| **Module Path** | `app/api/v1/image.py` |
| **Framework** | FastAPI |
| **Tags** | `["Images"]` |
| **Base Route** | `/v1` (inherited from router) |
| **Python Version** | 3.10+ |

---

## Architecture

### Request Flow

```
Client Request
      │
      ▼
┌─────────────────┐
│  FastAPI Router │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌──────────────────┐
│  Validation      │────▶│  ValidationException │
│  Functions       │     │  (if invalid)     │
└────────┬────────┘     └──────────────────┘
         │
         ▼
┌─────────────────┐
│  Token Manager  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌──────────────────┐
│  Image Service  │────▶│  Image Generation │
│  (Generation/   │     │  or Edit Result   │
│   Edit)         │     └──────────────────┘
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Response       │
│  (JSON/Stream)  │
└─────────────────┘
```

### Dependencies

The module imports the following components:

```python
from app.services.grok.services.image import ImageGenerationService
from app.services.grok.services.image_edit import ImageEditService
from app.services.grok.services.model import ModelService
from app.services.token import get_token_manager
from app.core.exceptions import ValidationException, AppException, ErrorType
from app.core.config import get_config
```

| Component | Purpose |
|-----------|---------|
| [`ImageGenerationService`](app/services/grok/services/image.py) | Handles image generation logic |
| [`ImageEditService`](app/services/grok/services/image_edit.py) | Handles image editing logic |
| [`ModelService`](app/services/grok/services/model.py) | Manages model information and validation |
| `get_token_manager` | Token management for API access |
| `ValidationException` | Custom validation error handling |
| `AppException` | General application exception |
| `get_config` | Configuration management |

---

## Constants

### ALLOWED_IMAGE_SIZES

Supported image dimensions for generation:

```python
ALLOWED_IMAGE_SIZES = {
    "1280x720",   # 16:9 (Landscape HD)
    "720x1280",   # 9:16 (Portrait HD)
    "1792x1024",  # 3:2 (Wide)
    "1024x1792",  # 2:3 (Tall)
    "1024x1024",  # 1:1 (Square)
}
```

### SIZE_TO_ASPECT

Maps image sizes to aspect ratios for the Grok Imagine API:

```python
SIZE_TO_ASPECT = {
    "1280x720": "16:9",
    "720x1280": "9:16",
    "1792x1024": "3:2",
    "1024x1792": "2:3",
    "1024x1024": "1:1",
}
```

---

## Request Models

### ImageGenerationRequest

Pydantic model for image generation requests (OpenAI-compatible):

```python
class ImageGenerationRequest(BaseModel):
    prompt: str = Field(..., description="Image description")
    model: Optional[str] = Field("grok-imagine-1.0", description="Model name")
    n: Optional[int] = Field(1, ge=1, le=10, description="Number of images (1-10)")
    size: Optional[str] = Field(
        "1024x1024",
        description="Image size: 1280x720, 720x1280, 1792x1024, 1024x1792, 1024x1024"
    )
    quality: Optional[str] = Field("standard", description="Image quality (not supported)")
    response_format: Optional[str] = Field(None, description="Response format")
    style: Optional[str] = Field(None, description="Style (not supported)")
    stream: Optional[bool] = Field(False, description="Enable streaming")
```

#### Field Descriptions

| Field | Type | Default | Constraints | Description |
|-------|------|---------|-------------|-------------|
| `prompt` | `str` | Required | Non-empty | Text description of the desired image |
| `model` | `Optional[str]` | `"grok-imagine-1.0"` | Must be `"grok-imagine-1.0"` | Model identifier |
| `n` | `Optional[int]` | `1` | 1-10 | Number of images to generate |
| `size` | `Optional[str]` | `"1024x1024"` | See `ALLOWED_IMAGE_SIZES` | Output image dimensions |
| `quality` | `Optional[str]` | `"standard"` | - | (Not currently supported) |
| `response_format` | `Optional[str]` | `None` | `b64_json`, `base64`, `url` | Output format |
| `style` | `Optional[str]` | `None` | - | (Not currently supported) |
| `stream` | `Optional[bool]` | `False` | - | Enable Server-Sent Events streaming |

### ImageEditRequest

Pydantic model for image editing requests (OpenAI-compatible):

```python
class ImageEditRequest(BaseModel):
    prompt: str = Field(..., description="Edit description")
    model: Optional[str] = Field("grok-imagine-1.0-edit", description="Model name")
    image: Optional[Union[str, List[str]]] = Field(None, description="Image(s) to edit")
    n: Optional[int] = Field(1, ge=1, le=10, description="Number of results (1-10)")
    size: Optional[str] = Field(
        "1024x1024",
        description="Image size: 1280x720, 720x1280, 1792x1024, 1024x1792, 1024x1024"
    )
    quality: Optional[str] = Field("standard", description="Image quality (not supported)")
    response_format: Optional[str] = Field(None, description="Response format")
    style: Optional[str] = Field(None, description="Style (not supported)")
    stream: Optional[bool] = Field(False, description="Enable streaming")
```

#### Field Descriptions

| Field | Type | Default | Constraints | Description |
|-------|------|---------|-------------|-------------|
| `prompt` | `str` | Required | Non-empty | Description of desired edits |
| `model` | `Optional[str]` | `"grok-imagine-1.0-edit"` | Must be `"grok-imagine-1.0-edit"` | Model identifier |
| `image` | `Optional[Union[str, List[str]]]` | `None` | 1-16 images | Image(s) to edit |
| `n` | `Optional[int]` | `1` | 1-10 | Number of edited images to generate |
| `size` | `Optional[str]` | `"1024x1024"` | See `ALLOWED_IMAGE_SIZES` | Output dimensions |
| `quality` | `Optional[str]` | `"standard"` | - | (Not currently supported) |
| `response_format` | `Optional[str]` | `None` | `b64_json`, `base64`, `url` | Output format |
| `style` | `Optional[str]` | `None` | - | (Not currently supported) |
| `stream` | `Optional[bool]` | `False` | - | Enable SSE streaming |

---

## Validation Functions

### `_validate_common_request`

Validates common parameters shared between generation and editing requests.

**Function Signature:**
```python
def _validate_common_request(
    request: Union[ImageGenerationRequest, ImageEditRequest],
    *,
    allow_ws_stream: bool = False,
)
```

**Validation Rules:**

1. **Prompt Validation** (lines 80-84)
   - Cannot be empty or whitespace-only
   - Raises `ValidationException` with code `empty_prompt`

2. **Count Parameter Validation** (lines 86-90)
   - `n` must be between 1 and 10
   - Raises `ValidationException` with code `invalid_n`

3. **Streaming with n Parameter** (lines 92-98)
   - When `stream=True`, `n` must be 1 or 2
   - Raises `ValidationException` with code `invalid_stream_n`

4. **Response Format Validation** (lines 100-117)
   - Allowed values: `b64_json`, `base64`, `url`
   - Streaming has stricter format requirements
   - Raises `ValidationException` with code `invalid_response_format`

5. **Size Validation** (lines 119-124)
   - Must be one of `ALLOWED_IMAGE_SIZES`
   - Raises `ValidationException` with code `invalid_size`

---

### `validate_generation_request`

Validates image generation-specific parameters.

**Function Signature:**
```python
def validate_generation_request(request: ImageGenerationRequest)
```

**Validation Rules:**

1. Model must be `"grok-imagine-1.0"`
2. Model must be registered as an image model in `ModelService`
3. Calls `_validate_common_request` with `allow_ws_stream=True`

**Raises:**
- `ValidationException` with code `model_not_supported` if model is invalid

---

### `validate_edit_request`

Validates image editing-specific parameters.

**Function Signature:**
```python
def validate_edit_request(request: ImageEditRequest, images: List[UploadFile])
```

**Validation Rules:**

1. Model must be `"grok-imagine-1.0-edit"`
2. Model must be registered as an image edit model in `ModelService`
3. At least one image is required
4. Maximum 16 images allowed
5. Calls `_validate_common_request` with `allow_ws_stream=False`

**Raises:**
- `ValidationException` with code `model_not_supported` if model is invalid
- `ValidationException` with code `missing_image` if no images provided
- `ValidationException` with code `invalid_image_count` if too many images

---

## Helper Functions

### `resolve_response_format`

Resolves the response format, falling back to configuration default.

**Function Signature:**
```python
def resolve_response_format(response_format: Optional[str]) -> str
```

**Parameters:**
- `response_format`: User-specified format or `None`

**Returns:**
- One of: `"b64_json"`, `"base64"`, `"url"`

**Logic:**
```python
fmt = response_format or get_config("app.image_format")
if fmt in ("b64_json", "base64", "url"):
    return fmt
raise ValidationException(...)
```

---

### `response_field_name`

Gets the appropriate response field name based on format.

**Function Signature:**
```python
def response_field_name(response_format: str) -> str
```

**Mapping:**
| Input | Output |
|-------|--------|
| `"url"` | `"url"` |
| `"base64"` | `"base64"` |
| `"b64_json"` | `"b64_json"` (default) |

---

### `resolve_aspect_ratio`

Maps OpenAI size format to Grok Imagine aspect ratio.

**Function Signature:**
```python
def resolve_aspect_ratio(size: str) -> str
```

**Mapping:**
| Size | Aspect Ratio |
|------|--------------|
| `"1280x720"` | `"16:9"` |
| `"720x1280"` | `"9:16"` |
| `"1792x1024"` | `"3:2"` |
| `"1024x1792"` | `"2:3"` |
| `"1024x1024"` | `"1:1"` |
| (other) | `"2:3"` (default) |

---

### `_get_token`

Retrieves an available authentication token for the specified model.

**Function Signature:**
```python
async def _get_token(model: str)
```

**Process:**
1. Reload token manager if stale
2. Iterate through pool candidates for the model
3. Get first available token
4. Return token manager and token

**Raises:**
- `AppException` with code `rate_limit_exceeded` (HTTP 429) if no tokens available

---

## API Endpoints

### POST /images/generations

Creates new images from a text prompt.

**Endpoint:** `POST /v1/images/generations`

**Request Body:** [`ImageGenerationRequest`](#imagegenerationrequest)

#### Example Request

```bash
curl -X POST "http://localhost:8000/v1/images/generations" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A sunset over mountains with vibrant colors",
    "model": "grok-imagine-1.0",
    "n": 1,
    "size": "1024x1024",
    "response_format": "b64_json"
  }'
```

#### Non-Streaming Response

```json
{
  "created": 1700000000,
  "data": [
    {
      "b64_json": "iVBORw0KGgoAAAANSUhEUgAA..."
    }
  ],
  "usage": {
    "total_tokens": 0,
    "input_tokens": 0,
    "output_tokens": 0,
    "input_tokens_details": {
      "text_tokens": 0,
      "image_tokens": 0
    }
  }
}
```

### Raw Upstream Response (Non-Stream)

The non-stream image edit request processes the Grok API response through [`ImageCollectProcessor`](app/services/grok/services/image_edit.py:436). Here's the raw response flow:

**1. Initial SSE Response Lines:**
```
data: {"result":{"response":{"text":"<thinking>..."}}}
data: {"result":{"response":{"modelResponse":{"text":"Here is your edited image"}}}}
data: {"result":{"response":{"modelResponse":{"media":[{"url":"https://...","contentType":"image/png"}]}}}}
```

**2. Processed Response (after [`_collect_images()`](app/services/grok/services/image_edit.py:219)):**

The service returns a list of base64-encoded images (or URLs based on `response_format`):
```python
# From ImageCollectProcessor.process() (lines 445-487)
images: List[str] = []
# For each modelResponse with media:
for url in urls:
    if response_format == "url":
        processed = await self.process_url(url, "image")  # Returns URL
    else:
        base64_data = await dl_service.parse_b64(url, self.token, "image")
        # Returns base64 string without data URI prefix
        b64 = base64_data.split(",", 1)[1] if "," in base64_data else base64_data
        images.append(b64)
```

**3. Final API Response:**

The [`image.py`](app/api/v1/image.py:420) endpoint wraps this in OpenAI-compatible format:
```python
data = [{response_field: img} for img in result.data]

return JSONResponse(
    content={
        "created": int(time.time()),
        "data": data,
        "usage": {...}
    }
)
```

**Raw Response Fields:**

| Field | Type | Description |
|-------|------|-------------|
| `created` | `int` | Unix timestamp when request was processed |
| `data` | `List[dict]` | Array of image objects |
| `data[].b64_json` | `string` | Base64-encoded PNG image (when `response_format=b64_json`) |
| `data[].url` | `string` | Public URL of generated image (when `response_format=url`) |
| `usage` | `dict` | Token usage information (currently zeros) |

#### Streaming Response (SSE)

When `stream: true`, returns Server-Sent Events:

```
event: image_generation.partial_image
data: {"partial": "data:image/png;base64,iVBORw0..."}

event: image_generation.completed
data: {"b64_json": "iVBORw0KGgoAAAANSUhEUgAA..."}
```

---

### POST /images/edits

Edits an existing image based on a text prompt.

**Endpoint:** `POST /v1/images/edits`

**Content-Type:** `multipart/form-data`

#### Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `prompt` | `str` | Yes | - | Edit description |
| `image` | `List[UploadFile]` | Yes | - | Image(s) to edit (1-16) |
| `model` | `str` | No | `"grok-imagine-1.0-edit"` | Model identifier |
| `n` | `int` | No | `1` | Number of outputs (1-10) |
| `size` | `str` | No | `"1024x1024"` | Output dimensions |
| `quality` | `str` | No | `"standard"` | (Not supported) |
| `response_format` | `str` | No | Config default | Output format |
| `style` | `str` | No | `None` | (Not supported) |
| `stream` | `bool` | No | `false` | Enable streaming |

#### File Validation

- **Allowed types:** `image/png`, `image/jpeg`, `image/webp`, `image/jpg`
- **Maximum size:** 50MB per file
- **Encoding:** Base64 with data URI prefix

#### Example Request

```bash
curl -X POST "http://localhost:8000/v1/images/edits" \
  -F "prompt=Remove the background" \
  -F "image=@photo.png" \
  -F "model=grok-imagine-1.0-edit" \
  -F "n=1" \
  -F "size=1024x1024"
```

#### Image Upload Processing

The uploaded images go through a multi-step validation and conversion process:

1. **Read File Content** (lines 364-365)
   ```python
   content = await item.read()
   await item.close()
   ```

2. **Empty Content Check** (lines 366-371)
   ```python
   if not content:
       raise ValidationException(
           message="File content is empty",
           param="image",
           code="empty_file",
       )
   ```

3. **File Size Validation** (lines 372-377)
   ```python
   if len(content) > max_image_bytes:  # 50MB limit
       raise ValidationException(
           message="Image file too large. Maximum is 50MB.",
           param="image",
           code="file_too_large",
       )
   ```

4. **MIME Type Detection** (lines 378-394)
   - First checks `UploadFile.content_type`
   - Falls back to file extension if MIME type is missing/invalid
   - Supported types: `image/png`, `image/jpeg`, `image/webp`, `image/jpg`
   ```python
   mime = (item.content_type or "").lower()
   # ... validation logic ...
   if mime not in allowed_types:
       ext = Path(item.filename or "").suffix.lower()
       # Map extension to MIME type
   ```

5. **Base64 Encoding with Data URI** (lines 395-396)
   ```python
   b64 = base64.b64encode(content).decode()
   images.append(f"data:{mime};base64,{b64}")
   ```

**Complete Upload Processing Flow:**
```python
max_image_bytes = 50 * 1024 * 1024  # 50MB
allowed_types = {"image/png", "image/jpeg", "image/webp", "image/jpg"}

images: List[str] = []
for item in image:
    # 1. Read content
    content = await item.read()
    await item.close()
    
    # 2. Validate not empty
    if not content:
        raise ValidationException(...)
    
    # 3. Validate size (max 50MB)
    if len(content) > max_image_bytes:
        raise ValidationException(...)
    
    # 4. Detect/validate MIME type
    mime = (item.content_type or "").lower()
    ext = Path(item.filename or "").suffix.lower()
    # ... type validation with extension fallback ...
    
    # 5. Convert to base64 data URI
    b64 = base64.b64encode(content).decode()
    images.append(f"data:{mime};base64,{b64}")
```

The final `images` list contains data URIs that are passed to [`ImageEditService.edit()`](app/services/grok/services/image_edit.py) for processing.

```json
{
  "created": 1700000000,
  "data": [
    {
      "b64_json": "iVBORw0KGgoAAAANSUhEUgAA..."
    }
  ],
  "usage": {
    "total_tokens": 0,
    "input_tokens": 0,
    "output_tokens": 0,
    "input_tokens_details": {
      "text_tokens": 0,
      "image_tokens": 0
    }
  }
}
```

---

## Response Formats

### Response Format Options

| Format | Field Name | Description |
|--------|------------|-------------|
| `b64_json` | `b64_json` | Base64-encoded PNG image |
| `base64` | `base64` | Alias for b64_json |
| `url` | `url` | URL to generated image |

### Standard Response Structure

```python
{
    "created": int,          # Unix timestamp
    "data": List[dict],      # Array of image objects
    "usage": {               # Token usage (currently zeros)
        "total_tokens": int,
        "input_tokens": int,
        "output_tokens": int,
        "input_tokens_details": {
            "text_tokens": int,
            "image_tokens": int
        }
    }
}
```

### Image Data Object

```python
{
    "<field_name>": "<image_data>"
}
# Where field_name is one of: b64_json, base64, or url
```

---

## Error Handling

### ValidationException

Raised for invalid request parameters.

```python
class ValidationException(Exception):
    def __init__(
        self,
        message: str,
        param: Optional[str] = None,
        code: Optional[str] = None
    )
```

**Error Codes:**

| Code | Description |
|------|-------------|
| `empty_prompt` | Prompt is empty or whitespace |
| `invalid_n` | n parameter out of range (1-10) |
| `invalid_stream_n` | Streaming requires n=1 or n=2 |
| `invalid_response_format` | Unsupported response format |
| `invalid_size` | Unsupported image size |
| `model_not_supported` | Invalid or unsupported model |
| `missing_image` | No image provided for edit |
| `invalid_image_count` | Too many images (>16) |
| `empty_file` | File content is empty |
| `file_too_large` | File exceeds 50MB limit |
| `invalid_image_type` | Unsupported image type |

### AppException

Raised for application-level errors.

```python
class AppException(Exception):
    def __init__(
        self,
        message: str,
        error_type: str = ErrorType.INTERNAL_ERROR.value,
        code: Optional[str] = None,
        status_code: int = 500
    )
```

**Error Codes:**

| Code | Status | Description |
|------|--------|-------------|
| `rate_limit_exceeded` | 429 | No available tokens |

---

## Usage Examples

### Python Example - Image Generation

```python
import requests
import base64
from io import BytesIO
from PIL import Image

# Generate an image
response = requests.post(
    "http://localhost:8000/v1/images/generations",
    json={
        "prompt": "A cute cat sitting on a windowsill",
        "model": "grok-imagine-1.0",
        "n": 1,
        "size": "1024x1024",
        "response_format": "b64_json"
    }
)

data = response.json()
image_data = data["data"][0]["b64_json"]

# Decode and save
img_bytes = base64.b64decode(image_data)
img = Image.open(BytesIO(img_bytes))
img.save("generated_cat.png")
```

### Python Example - Image Editing

```python
import requests

# Edit an image
with open("input.png", "rb") as f:
    response = requests.post(
        "http://localhost:8000/v1/images/edits",
        data={
            "prompt": "Make it black and white",
            "model": "grok-imagine-1.0-edit",
            "n": 1,
            "size": "1024x1024"
        },
        files={"image": f}
    )

data = response.json()
image_data = data["data"][0]["b64_json"]
```

### JavaScript Example - Streaming

```javascript
const response = await fetch('http://localhost:8000/v1/images/generations', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    prompt: 'A futuristic city',
    model: 'grok-imagine-1.0',
    stream: true
  })
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  
  const chunk = decoder.decode(value);
  console.log(chunk); // Process SSE events
}
```

---

## Configuration

### Image Format Config

The default response format can be configured via:

```toml
# config.defaults.toml or data/config.toml
[app]
image_format = "b64_json"  # or "url"
```

---

## Related Files

| File | Description |
|------|-------------|
| [`app/services/grok/services/image.py`](app/services/grok/services/image.py) | Image generation service implementation |
| [`app/services/grok/services/image_edit.py`](app/services/grok/services/image_edit.py) | Image editing service implementation |
| [`app/services/grok/services/model.py`](app/services/grok/services/model.py) | Model management service |
| [`app/services/token/manager.py`](app/services/token/manager.py) | Token management |
| [`app/core/exceptions.py`](app/core/exceptions.py) | Exception definitions |
| [`app/api/v1/public_api/imagine.py`](app/api/v1/public_api/imagine.py) | Public-facing Imagine API |

---

## Notes

1. **Streaming Limitations**: Streaming is only supported when `n=1` or `n=2`
2. **Quality & Style**: These parameters are defined for OpenAI compatibility but not currently implemented
3. **Token Management**: The API uses a token pool system to manage Grok API access
4. **Rate Limiting**: Returns HTTP 429 when no tokens are available
5. **OpenAI Compatibility**: The API follows OpenAI's image generation endpoint specifications for easy migration
