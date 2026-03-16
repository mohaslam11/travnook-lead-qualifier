"""
ai_analyzer.py
--------------
Handles all AI-powered lead analysis using the Groq API.
Sends each lead to an LLM and returns structured scoring data.
"""

import json
import time
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

# ── Groq client ────────────────────────────────────────────
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SYSTEM_PROMPT = """You are a senior B2B sales analyst at TravNook Travel & Tourism, 
a premium corporate travel management company based in Dubai, UAE. 

Your job is to qualify incoming sales leads and determine their business value 
based on their job title, company, and the message they have sent.

You MUST return ONLY a valid JSON object. 
No markdown. No backticks. No explanation. No extra text whatsoever.
Just the raw JSON object and nothing else."""

def build_user_prompt(lead: dict) -> str:
    """
    Build the user prompt string from a lead dictionary.
    
    Args:
        lead: Dictionary containing lead fields from CSV
        
    Returns:
        Formatted prompt string for the LLM
    """
    return f"""Analyze this incoming sales lead for TravNook Travel & Tourism and return a JSON object.

Lead Details:
Name: {lead.get('Name', 'Unknown')}
Email: {lead.get('Email', 'Unknown')}
Company: {lead.get('Company Name', 'Unknown')}
Job Title: {lead.get('Job Title', 'Unknown')}
Message: {lead.get('Message', 'No message provided')}

Return ONLY this exact JSON structure with no extra text:
{{
  "lead_score": <integer between 0 and 100>,
  "industry": <string, industry category of the company>,
  "business_need": <string, one clear sentence describing what they need>,
  "recommended_action": <string, one specific action the sales team should take>,
  "priority": <string, exactly one of: "Hot", "Warm", or "Cold">,
  "reasoning": <string, 2-3 sentences explaining why you gave this score>
}}

Scoring rules you must follow:
- 80 to 100: Corporate client, decision maker or senior title, clear B2B travel need, budget signals present, high volume potential
- 50 to 79: SME owner or mid-level manager, possible opportunity, needs nurturing, some business signals
- 0 to 49: Personal/leisure inquiry, student, retiree, low budget, no business travel need, one-off request

Priority must match the score:
- Hot = score 80-100
- Warm = score 50-79  
- Cold = score 0-49"""


def parse_response(response_text: str) -> dict:
    """
    Safely parse the LLM JSON response.
    
    Args:
        response_text: Raw string response from the LLM
        
    Returns:
        Parsed dictionary or raises ValueError
    """
    # Strip any accidental whitespace or newlines
    cleaned = response_text.strip()
    
    # Sometimes models wrap in backticks despite instructions — strip them
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        lines = [l for l in lines if not l.startswith("```")]
        cleaned = "\n".join(lines).strip()
    
    return json.loads(cleaned)


def fallback_result(lead: dict, error_msg: str) -> dict:
    """
    Return a safe fallback result when AI analysis fails.
    
    Args:
        lead: The original lead dictionary
        error_msg: The error that occurred
        
    Returns:
        Fallback result dictionary with error info
    """
    return {
        "lead_score": 0,
        "industry": "Unknown",
        "business_need": "Could not analyze — AI parsing error",
        "recommended_action": "Manual review required",
        "priority": "Cold",
        "reasoning": f"Automated analysis failed: {error_msg}. Please review this lead manually.",
        "error": True
    }


def analyze_lead(lead: dict) -> dict:
    """
    Analyze a single lead using the Groq LLM API.
    Retries once on JSON parse failure before returning a fallback.
    
    Args:
        lead: Dictionary with keys: Name, Email, Company Name, Job Title, Message
        
    Returns:
        Dictionary with lead_score, industry, business_need, 
        recommended_action, priority, reasoning
    """
    prompt = build_user_prompt(lead)
    
    for attempt in range(2):  # Try twice before giving up
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,      # Low temperature = consistent structured output
                max_tokens=500,
            )
            raw_text = response.choices[0].message.content
            raw_text = raw_text.strip()
            if raw_text.startswith("```"):
                raw_text = "\n".join([l for l in raw_text.split("\n") if not l.startswith("```")]).strip()
            if raw_text.lower().startswith("json"):
                raw_text = raw_text[4:].strip()
            result = parse_response(raw_text)
            
            # Validate required keys are present
            required_keys = ["lead_score", "industry", "business_need", 
                           "recommended_action", "priority", "reasoning"]
            for key in required_keys:
                if key not in result:
                    raise ValueError(f"Missing key in response: {key}")
            
            # Ensure score is an integer
            result["lead_score"] = int(result["lead_score"])
            
            # Add small delay between calls to respect rate limits
            time.sleep(0.5)
            
            return result
            
        except json.JSONDecodeError as e:
            if attempt == 0:
                # First attempt failed — wait a moment and retry
                time.sleep(1)
                continue
            else:
                return fallback_result(lead, f"JSON parse error: {str(e)}")
                
        except Exception as e:
            if attempt == 0:
                time.sleep(1)
                continue
            else:
                return fallback_result(lead, str(e))
    
    return fallback_result(lead, "Max retries reached")
