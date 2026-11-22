import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")

response = requests.post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    },
    json={
        "model":   "inclusionai/ling-3.0-flash-sante:free",  
        "messages": [
            {
                "role": "user",
                "content": """
You are an AI assistant supporting healthcare patient identity resolution.

Determine whether Patient A and Patient B represent the same person.

Use ONLY the information provided below.

Patient A:
Name: Arjun Menon
Date of Birth: 1988-03-21
Gender: Male
Phone: 9845123678
Email: arjun.menon@gmail.com
Address: 22 MG Road, Kochi

Patient B:
Name: Arjun Menon
Date of Birth: 1989-03-21
Gender: Male
Phone: 9845123678
Email: arjun.menon@gmail.com
Address: 22 MG Road, Kochi

Return ONLY this format:

Decision: MATCH / REVIEW / NO_MATCH
Confidence: 0-1
Reason: Brief explanation based only on the supplied evidence.

Do not invent missing information.
"""
            }
        ],
    },
)

print("Status:", response.status_code)
print("Response:", response.json())
