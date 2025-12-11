"""
Cloudinary storage implementation for file uploads
"""
from typing import Optional
import cloudinary
import cloudinary.uploader
from fastapi import UploadFile
from config import settings

# Initialize Cloudinary if credentials are available
if settings.USE_CLOUDINARY:
    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=True
    )

async def save_to_cloudinary(file: UploadFile, contents: bytes = None, folder: str = "alisto_uploads") -> Optional[str]:
    """
    Upload file to Cloudinary and return the public URL
    """
    if not settings.USE_CLOUDINARY:
        return None
    
    try:
        if contents is None:
            contents = await file.read()
        
        # Upload to Cloudinary
        result = cloudinary.uploader.upload(
            contents,
            folder=folder,
            resource_type="image",
            format="jpg",
            quality="auto:good"
        )
        
        # Return the secure URL
        return result.get('secure_url')
        
    except Exception as e:
        return None
