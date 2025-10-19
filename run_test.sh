#!/bin/bash
# Simple script to run the LinkedIn HTML scraper test

cd "$(dirname "$0")"
source .venv/bin/activate
python -m examples.test_linkedin_html_scraper
