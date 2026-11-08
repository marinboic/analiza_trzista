import os
from pathlib import Path

SAVE_DIR = Path(__file__).resolve().parent.parent

def create_file(name:str, content:str):
    '''
    Creates a new file.
    
    Args:
        name (str): The name of the file.
                    Example: "portfolio_analysis.md".
        content (str): The text content to write into the file.
    
    Returns:
        str: A confirmation that the file was created succesfully.
    '''
    path = os.path.join(str(SAVE_DIR), name)
    try:
        with open(path, 'w', encoding='utf-8') as file:
            file.write(content)
        return 'Succes!'
    except Exception as e:
        return 'OPERATION UNSUCCESFUL:' + '\n\n' + repr(e)