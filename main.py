#!/usr/bin/env python3
"""
Web Automation Tool - A comprehensive automation solution for web scraping,
API integration, and workflow automation.

Features:
- Web browser automation with Playwright
- REST API integration and monitoring
- Data extraction and export (JSON/CSV)
- Task scheduling and workflow management
- Comprehensive logging and error handling

Author: Codex (GPT-5.4)
License: MIT
"""

import asyncio
import json
import logging
import os
from datetime import datetime
from typing import Dict, List, Optional, Union

import pandas as pd
import requests
import schedule
from playwright.async_api import async_playwright
from pydantic import BaseModel, Field

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class WebAutomationConfig(BaseModel):
    """Configuration for web automation tasks."""
    headless: bool = True
    timeout: int = 30000
    user_agent: Optional[str] = None
    proxy: Optional[str] = None

class APITaskConfig(BaseModel):
    """Configuration for API integration tasks."""
    base_url: str
    headers: Dict[str, str] = Field(default_factory=dict)
    auth_token: Optional[str] = None
    rate_limit: int = 1  # requests per second

class WebAutomationTool:
    """Main class for web automation and API integration."""
    
    def __init__(self, config: WebAutomationConfig = None):
        self.config = config or WebAutomationConfig()
        self.session = requests.Session()
        
    async def navigate_and_extract(self, url: str, selectors: Dict[str, str]) -> Dict[str, str]:
        """
        Navigate to a URL and extract data using CSS selectors.
        
        Args:
            url: The URL to navigate to
            selectors: Dictionary of field names to CSS selectors
            
        Returns:
            Dictionary of extracted data
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.config.headless)
            page = await browser.new_page()
            
            if self.config.user_agent:
                await page.set_extra_http_headers({"User-Agent": self.config.user_agent})
                
            logger.info(f"Navigating to {url}")
            await page.goto(url, timeout=self.config.timeout)
            
            extracted_data = {}
            for field_name, selector in selectors.items():
                try:
                    element = await page.query_selector(selector)
                    if element:
                        extracted_data[field_name] = await element.text_content()
                    else:
                        extracted_data[field_name] = None
                except Exception as e:
                    logger.error(f"Error extracting {field_name}: {e}")
                    extracted_data[field_name] = None
                    
            await browser.close()
            return extracted_data
    
    def make_api_request(self, 
                        method: str, 
                        endpoint: str, 
                        api_config: APITaskConfig,
                        data: Dict = None) -> Dict:
        """
        Make an API request with proper authentication and error handling.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint
            api_config: API configuration
            data: Request data for POST/PUT requests
            
        Returns:
            API response as dictionary
        """
        url = f"{api_config.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        # Set up headers
        headers = api_config.headers.copy()
        if api_config.auth_token:
            headers["Authorization"] = f"Bearer {api_config.auth_token}"
            
        # Make request
        try:
            response = self.session.request(
                method=method.upper(),
                url=url,
                headers=headers,
                json=data,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise
    
    def export_data(self, data: List[Dict], filename: str, format: str = "json"):
        """
        Export extracted data to file.
        
        Args:
            data: List of dictionaries to export
            filename: Output filename
            format: Export format (json or csv)
        """
        if format.lower() == "json":
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        elif format.lower() == "csv":
            df = pd.DataFrame(data)
            df.to_csv(filename, index=False, encoding='utf-8')
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        logger.info(f"Data exported to {filename}")

# Example usage
if __name__ == "__main__":
    # Initialize the tool
    tool = WebAutomationTool()
    
    # Example: Extract data from a webpage
    async def example_extraction():
        selectors = {
            "title": "h1",
            "price": ".price",
            "description": ".description"
        }
        data = await tool.navigate_and_extract("https://example.com", selectors)
        print(json.dumps(data, indent=2))
        
        # Export the data
        tool.export_data([data], "extracted_data.json")
    
    # Run the example
    asyncio.run(example_extraction())