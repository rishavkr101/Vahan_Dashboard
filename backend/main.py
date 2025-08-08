from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Dict, Any
import os

# Import the scraping function from your other file
from fetch_data import scrape_vahan_data

# It's good practice to run blocking I/O operations in a thread pool
from fastapi.concurrency import run_in_threadpool

app = FastAPI(
    title="Vahan Data Scraper API",
    description="An API to scrape vehicle registration data from the Parivahan Vahan dashboard.",
    version="1.0.0"
)

# Use Pydantic to define the structure of your request body
# This provides automatic data validation and shows up in the /docs
class ScrapeRequest(BaseModel):
    year: int = Field(...)
    vehicle_type: str = Field(...)

class ScrapeResponse(BaseModel):
    status: str
    message: str
    data: List[Dict[str, Any]] = None
    csv_file: str = None
    total_records: int = 0
    error: str = None

@app.get("/")
def read_root():
    return {"message": "Welcome to the FastAPI app!"}

@app.get("/csv-files/")
def list_csv_files():
    """
    List all CSV files in the current directory
    """
    try:
        current_dir = os.getcwd()
        csv_files = [f for f in os.listdir(current_dir) if f.endswith('.csv') and f.startswith('vahan_data_')]
        
        # Get file details
        file_details = []
        for filename in csv_files:
            filepath = os.path.join(current_dir, filename)
            file_size = os.path.getsize(filepath)
            file_details.append({
                "filename": filename,
                "size_bytes": file_size,
                "size_kb": round(file_size / 1024, 2)
            })
        
        return {
            "total_files": len(csv_files),
            "files": file_details
        }
    except Exception as e:
        return {"error": f"Failed to list CSV files: {e}"}
      
@app.post("/scrape/", response_model=ScrapeResponse, tags=["Scraping"])
async def run_scraping_task(request: ScrapeRequest):
    """
    Accepts a year and vehicle type, and scrapes the corresponding data.
    
    This endpoint runs the scraper in the background to avoid blocking the API.
    The scraped data is automatically saved as a CSV file in the current folder.
    """
    print(f"API call received for Year: {request.year}, Type: {request.vehicle_type}")
        
    # Run the synchronous scrape_vahan_data function in a separate thread
    # This is crucial for performance and prevents the server from hanging
    scraped_result = await run_in_threadpool(
        scrape_vahan_data, 
        year=request.year, 
        v_type=request.vehicle_type
    )
    
    # Handle different response formats
    if isinstance(scraped_result, dict):
        if "error" in scraped_result:
            return ScrapeResponse(
                status="failed",
                message="Scraping failed",
                error=scraped_result["error"]
            )
        elif "data" in scraped_result and "csv_file" in scraped_result:
            return ScrapeResponse(
                status="completed",
                message=f"Successfully scraped {len(scraped_result['data'])} records",
                data=scraped_result["data"],
                csv_file=scraped_result["csv_file"],
                total_records=len(scraped_result["data"])
            )
    elif isinstance(scraped_result, list):
        if len(scraped_result) == 0:
            return ScrapeResponse(
                status="completed",
                message="No data found",
                data=[],
                total_records=0
            )
        else:
            return ScrapeResponse(
                status="completed",
                message=f"Successfully scraped {len(scraped_result)} records",
                data=scraped_result,
                total_records=len(scraped_result)
            )
    
    return ScrapeResponse(
        status="failed",
        message="Unknown response format",
        error="Unexpected response from scraper"
    )





    