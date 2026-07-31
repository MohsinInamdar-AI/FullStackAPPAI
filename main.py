import base64
import io
import os
import uuid
from typing import Dict, List, Optional
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import httpx
from dotenv import load_dotenv

# ==========================================
# 1. INITIALIZATION & CONFIG
# ==========================================
load_dotenv()

# Hugging Face Spaces automatically injects the HF_TOKEN if you ask for it, 
# but for the free serverless API, it is highly recommended to avoid rate limits.
HF_TOKEN = os.getenv("HF_TOKEN")

# Free, high-quality open-source text-to-image model
MODEL_URL = "https://huggingface.co"

app = FastAPI(
    title="Free Text-to-Image Backend with CRUD",
    description="Hugging Face powered FastAPI backend for image generation and management.",
    version="1.0.0"
)

# ==========================================
# 2. CORS MIDDLEWARE
# ==========================================
origins = [
    "http://localhost",
    "http://localhost:8080",
    "http://localhost:3000",
    "http://localhost:5173",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# 3. DATABASE & SCHEMAS
# ==========================================
image_db: Dict[str, dict] = {}

class ImageRequest(BaseModel):
    prompt: str = Field(..., description="The text prompt to generate the image.")
    quality: Optional[str] = Field("standard", description="Kept for backward compatibility.")

class ImageUpdateRequest(BaseModel):
    prompt: Optional[str] = Field(None, description="Updated prompt text metadata.")
    tags: Optional[List[str]] = Field(None, description="List of category tags.")

class ImageResponse(BaseModel):
    id: str
    prompt: str
    quality: str
    image_base64: str
    tags: List[str]

# ==========================================
# 4. GENERATION ENDPOINT (CREATE)
# ==========================================
@app.post("/generate", response_model=ImageResponse, status_code=status.HTTP_201_CREATED)
async def generate_image(req: ImageRequest):
    try:
        headers = {}
        if HF_TOKEN:
            headers["Authorization"] = f"Bearer {HF_TOKEN}"
        
        # Call Hugging Face Serverless API directly
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                MODEL_URL,
                headers=headers,
                json={"inputs": req.prompt}
            )
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code, 
                    detail=f"Hugging Face API Error: {response.text}"
                )
            
            # The API directly returns binary image data (JPEG/PNG)
            image_bytes = response.content

        # Convert binary data directly to base64 string
        img_str = base64.b64encode(image_bytes).decode("utf-8")

        # Create the database record
        image_id = str(uuid.uuid4())
        image_record = {
            "id": image_id,
            "prompt": req.prompt,
            "quality": req.quality or "standard",
            "image_base64": img_str,
            "tags": []
        }
        image_db[image_id] = image_record
        return image_record

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Generation failed: {str(e)}"
        )

# ==========================================
# 5. CRUD ENDPOINTS
# ==========================================
@app.get("/")
async def root():
    return {"message": "API is running. Access documentation at /docs"}

@app.get("/images", response_model=List[ImageResponse])
async def get_all_images():
    return list(image_db.values())

@app.get("/images/{image_id}", response_model=ImageResponse)
async def get_image(image_id: str):
    if image_id not in image_db:
        raise HTTPException(status_code=404, detail="Image record not found")
    return image_db[image_id]

@app.put("/images/{image_id}", response_model=ImageResponse)
async def update_image_metadata(image_id: str, req: ImageUpdateRequest):
    if image_id not in image_db:
        raise HTTPException(status_code=404, detail="Image record not found")
    
    current_record = image_db[image_id]
    if req.prompt is not None:
        current_record["prompt"] = req.prompt
    if req.tags is not None:
        current_record["tags"] = req.tags
        
    image_db[image_id] = current_record
    return current_record

@app.delete("/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_image(image_id: str):
    if image_id not in image_db:
        raise HTTPException(status_code=404, detail="Image record not found")
    del image_db[image_id]
    return None

# ==========================================
# 6. EXECUTION
# ==========================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=7860, reload=True)
