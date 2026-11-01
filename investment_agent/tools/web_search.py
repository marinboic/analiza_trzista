from ddgs import DDGS
from pathlib import Path
import os

def search_text(query : str, timelimit : str = 'w'):
    '''
    Perform a general web search for text-based information.
    
    Use this function for:
    - General knowledge queries and fact-checking
    - Finding articles, documentation, or reference material
    - Researching concepts, definitions, or background information
    - Non-time-sensitive information gathering
    
    Parameters:
        query (str): The search query string.
        timelimit (str): d, w, m, y. Defaults to `w`, set to a higher span
        if data recency is not a priority.

        
    Returns:
        list: Up to 5 search results containing title, url, and snippet
              or error message if operation fails
    '''
    try:
        ds = DDGS()
        results = ds.text(query, backend='duckduckgo', max_results=5, timelimit = timelimit)
        if results:
            return results
    except Exception as e:
        pass
    try:
         results = ds.text(query, backend='brave', max_results=5, timelimit = timelimit)
         if results:
            return results
    except Exception as e:
        pass
    try:
         results = ds.text(query, backend='bing', max_results=5, timelimit = timelimit)
         if results:
            return results
    except Exception as e:
        return 'OPERATION FAILED: ' + '\n\n' + repr(e)
    

def search_news(query : str, timelimit : str = 'd'):
    '''
    Search for recent news articles with a focus on current events.
    
    Use this function for:
    - Breaking news and recent developments
    - Time-sensitive information (last month only)
    - Current events, politics, or trending topics
    - News from English-speaking regions
    
    Parameters:
        query (str): The news search query string.
        timelimit (str): d, w, m, y. Defaults to `d`.
        
    Returns:
        list: News article results with title, url, source, and published date
              or error message if operation fails
    '''
    try:
        ds = DDGS()
        results = ds.news(query=query, region="en", safesearch="off", timelimit=timelimit, page=1, backend="duckduckgo")
        if results:
            return results
    except Exception as e:
        pass
    try:
        results = ds.news(query=query, region="en", safesearch='off', timelimit=timelimit, page=1, backend="yahoo")
        if results:
            return results
    except Exception as e:
        return 'OPERATION FAILED: ' + '\n\n' + repr(e)


def extract_content(url : str):
    '''
    Fetch a URL and extract its content in various formats.
    
    Use this function for:
    - extracting text-based information from web URLs.
    
    Args:
        url: The URL to fetch and extract content from.

    Returns:
        Dictionary with 'url' and 'content' keys.
        
    '''
    try:
        ds = DDGS()
        results = ds.extract(url, fmt="text_markdown")
        return results
    except Exception as e:
        return 'OPERATION FAILED: '+ '\n\n' + repr(e)