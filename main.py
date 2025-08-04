"""
Simple FastAPI Background Removal API
Save this as main.py and run with: python main.py
"""

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from typing import List
import io
import zipfile
import time
from rembg import remove
import uvicorn

# Create FastAPI app
app = FastAPI(
    title="Background Removal API",
    description="Remove backgrounds from images using AI",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # You can specify your frontend domain here instead of "*"
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
MAX_FILE_SIZE = 20 * 1024 * 1024  # 10MB
MAX_BATCH_SIZE = 20  # Maximum 10 files per batch
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp'}

def validate_image(file: UploadFile):
    """Validate uploaded image file"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    # Check file extension
    file_ext = '.' + file.filename.lower().split('.')[-1]
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    return True

@app.get("/")
async def root():
    """API information"""
    return {
        "message": "Background Removal API",
        "version": "1.0.0",
        "endpoints": [
            "GET /health - Health check",
            "POST /remove-background/single - Remove background from single image",
            "POST /remove-background/batch - Remove background from multiple images"
        ]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "message": "Background Removal API is running"
    }

@app.post("/remove-background/single")
async def remove_background_single(file: UploadFile = File(...)):
    """
    Remove background from a single image
    Returns processed image as PNG
    """
    # Validate file
    validate_image(file)
    
    try:
        # Read uploaded file
        file_bytes = await file.read()
        
        # Check file size
        if len(file_bytes) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413, 
                detail=f"File too large. Max size: {MAX_FILE_SIZE // (1024*1024)}MB"
            )
        
        # Remove background using rembg
        print(f"Processing image: {file.filename}")
        result_bytes = remove(file_bytes)
        print(f"Successfully processed: {file.filename}")
        
        # Return processed image
        return Response(
            content=result_bytes,
            media_type="image/png",
            headers={
                "Content-Disposition": f"attachment; filename=no_bg_{file.filename}.png"
            }
        )
        
    except Exception as e:
        print(f"Error processing {file.filename}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to process image: {str(e)}")

@app.post("/remove-background/batch")
async def remove_background_batch(files: List[UploadFile] = File(...)):
    """
    Remove background from multiple images
    Returns ZIP file containing all processed images
    """
    # Validate batch size
    if len(files) > MAX_BATCH_SIZE:
        raise HTTPException(
            status_code=400, 
            detail=f"Too many files. Maximum: {MAX_BATCH_SIZE} files per batch"
        )
    
    if len(files) == 0:
        raise HTTPException(status_code=400, detail="No files provided")
    
    processed_files = []
    failed_files = []
    
    # Process each file
    for file in files:
        try:
            # Validate file
            validate_image(file)
            
            # Read file
            file_bytes = await file.read()
            
            # Check file size
            if len(file_bytes) > MAX_FILE_SIZE:
                failed_files.append(f"{file.filename} - File too large")
                continue
            
            # Remove background
            print(f"Processing: {file.filename}")
            result_bytes = remove(file_bytes)
            
            # Generate output filename
            original_name = file.filename.rsplit('.', 1)[0]
            output_filename = f"{original_name}_no_bg.png"
            
            processed_files.append((output_filename, result_bytes))
            print(f"Successfully processed: {file.filename}")
            
        except Exception as e:
            error_msg = f"{file.filename} - {str(e)}"
            failed_files.append(error_msg)
            print(f"Failed to process {file.filename}: {str(e)}")
    
    # Create ZIP file
    if not processed_files:
        raise HTTPException(
            status_code=400, 
            detail=f"No files were processed successfully. Errors: {'; '.join(failed_files)}"
        )
    
    try:
        # Create ZIP in memory
        zip_buffer = io.BytesIO()
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            # Add processed images
            for filename, file_bytes in processed_files:
                zip_file.writestr(filename, file_bytes)
            
            # Add error log if there were failures
            if failed_files:
                error_log = "Failed files:\n" + "\n".join(failed_files)
                zip_file.writestr("processing_errors.txt", error_log)
        
        zip_buffer.seek(0)
        zip_bytes = zip_buffer.getvalue()
        
        # Generate ZIP filename
        timestamp = int(time.time())
        zip_filename = f"processed_images_{timestamp}.zip"
        
        print(f"Created ZIP with {len(processed_files)} processed images")
        
        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={
                "Content-Disposition": f"attachment; filename={zip_filename}"
            }
        )
        
    except Exception as e:
        print(f"Error creating ZIP: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create ZIP file: {str(e)}")

# Run the application
if __name__ == "__main__":
    print("Starting Background Removal API...")
    print("API will be available at: http://localhost:8000")
    print("API Documentation: http://localhost:8000/docs")
    print("Health Check: http://localhost:8000/health")
    print("\nPress Ctrl+C to stop the server")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )