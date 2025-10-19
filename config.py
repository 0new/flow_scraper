import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class Config(BaseModel):
    """Configuration class for LinkedIn scraper"""
    
    # Input and output directories
    input_dir: str = Field(
        default="./input_html",
        description="Directory containing HTML files to process"
    )
    output_dir: str = Field(
        default="./output_json", 
        description="Directory to save extracted JSON files"
    )
    
    # Extraction mode
    mode: Literal["basic", "detailed", "both"] = Field(
        default="both",
        description="Extraction mode: basic, detailed, or both"
    )
    
    # Optional settings
    verbose: bool = Field(
        default=True,
        description="Enable verbose logging"
    )
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Convert to absolute paths
        self.input_dir = str(Path(self.input_dir).resolve())
        self.output_dir = str(Path(self.output_dir).resolve())
        
        # Create directories if they don't exist
        Path(self.input_dir).mkdir(parents=True, exist_ok=True)
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def from_env(cls):
        """Create config from environment variables"""
        return cls(
            input_dir=os.getenv("LINKEDIN_INPUT_DIR", "./input_html"),
            output_dir=os.getenv("LINKEDIN_OUTPUT_DIR", "./output_json"),
            mode=os.getenv("LINKEDIN_MODE", "both"),
            verbose=os.getenv("LINKEDIN_VERBOSE", "true").lower() == "true"
        )
    
    def to_dict(self) -> dict:
        """Convert config to dictionary"""
        return {
            "input_dir": self.input_dir,
            "output_dir": self.output_dir,
            "mode": self.mode,
            "verbose": self.verbose
        }

