from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime
from pymongo import MongoClient
from transformers import pipeline
import os
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

client = MongoClient(os.getenv("MONGO_URL"))
db = client[os.getenv("DATABASE_NAME")]
analysis_collection = db["analysis_results"]

print("Loading AI model... please wait...")
classifier = pipeline(
    "text-classification",
    model="distilbert-base-uncased-finetuned-sst-2-english",
    truncation=True
)
print("AI model loaded successfully!")

DRUG_KEYWORDS = [
    # Common drug names
    "cocaine", "heroin", "meth", "marijuana", "weed", "cannabis",
    "mdma", "ecstasy", "lsd", "acid", "pills", "powder", "crystal",
    
    # Street slang for cocaine
    "snow", "white", "blow", "coke", "charlie", "nose candy",
    
    # Street slang for heroin
    "brown", "smack", "horse", "junk", "skag",
    
    # Street slang for meth
    "ice", "glass", "tina", "tweak", "crank",
    
    # Street slang for marijuana
    "weed", "grass", "ganja", "bud", "green", "mary jane",
    "chronic", "dope", "reefer", "herb", "420",
    
    # Street slang for mdma
    "molly", "mandy", "beans", "rolls",
    
    # Dealing slang
    "score", "plug", "dealer", "trap", "re-up", "pack",
    "work", "move", "shift", "drop", "pickup", "serve",
    
    # Transaction slang
    "buy", "sell", "gram", "ounce", "oz", "quarter",
    "eight", "ball", "kilo", "brick", "weight",
    
    # Delivery slang
    "delivery", "ship", "package", "drop", "pickup",
    "meet", "spot", "location", "address",
    
    # Payment slang
    "cash", "bitcoin", "crypto", "btc", "payment",
    "bread", "paper", "bands", "stack",
    
    # General suspicious
    "deal", "product", "gear", "rock", "stuff",
    "supply", "connect", "hook up", "sorted",
    "loud", "fire", "top shelf", "premium"
]

class MessageAnalysis(BaseModel):
    username: str
    platform: str
    message: str
    user_id: str = "unknown"

def calculate_risk_score(message: str, ai_result: dict):
    message_lower = message.lower()
    keyword_count = 0
    found_keywords = []

    for keyword in DRUG_KEYWORDS:
        if keyword in message_lower:
            keyword_count += 1
            found_keywords.append(keyword)

    keyword_score = min(keyword_count * 15, 60)

    ai_score = 0
    if ai_result["label"] == "NEGATIVE":
        ai_score = ai_result["score"] * 40
    else:
        ai_score = (1 - ai_result["score"]) * 20

    total_score = keyword_score + ai_score

    if total_score >= 60:
        risk_level = "HIGH"
        risk_color = "red"
    elif total_score >= 30:
        risk_level = "MEDIUM"
        risk_color = "yellow"
    else:
        risk_level = "LOW"
        risk_color = "green"

    return {
        "score": round(total_score, 2),
        "level": risk_level,
        "color": risk_color,
        "found_keywords": found_keywords,
        "keyword_count": keyword_count
    }

@router.post("/analyze")
def analyze_message(data: MessageAnalysis):
    try:
        ai_result = classifier(data.message)[0]
        risk = calculate_risk_score(data.message, ai_result)

        result = {
            "username": data.username,
            "user_id": data.user_id,
            "platform": data.platform,
            "message": data.message,
            "risk_level": risk["level"],
            "risk_score": risk["score"],
            "risk_color": risk["color"],
            "found_keywords": risk["found_keywords"],
            "keyword_count": risk["keyword_count"],
            "ai_label": ai_result["label"],
            "ai_confidence": round(ai_result["score"], 4),
            "analyzed_by": "system",
            "timestamp": datetime.utcnow()
        }

        analysis_collection.insert_one(result)
        result.pop("_id", None)
        result["timestamp"] = result["timestamp"].isoformat()

        return {
            "message": "Analysis complete!",
            "result": result
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/results")
def get_results(limit: int = 50):
    results = list(
        analysis_collection
        .find({}, {"_id": 0})
        .sort("timestamp", -1)
        .limit(limit)
    )
    for r in results:
        if "timestamp" in r:
            r["timestamp"] = str(r["timestamp"])
    return {"results": results, "total": len(results)}

@router.get("/stats")
def get_stats():
    total = analysis_collection.count_documents({})
    high_risk = analysis_collection.count_documents({"risk_level": "HIGH"})
    medium_risk = analysis_collection.count_documents({"risk_level": "MEDIUM"})
    low_risk = analysis_collection.count_documents({"risk_level": "LOW"})
    return {
        "total_analyzed": total,
        "high_risk": high_risk,
        "medium_risk": medium_risk,
        "low_risk": low_risk
    }