from fastapi import APIRouter
from pymongo import MongoClient
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

client = MongoClient(os.getenv("MONGO_URL"))
db = client[os.getenv("DATABASE_NAME")]
analysis_collection = db["analysis_results"]

@router.get("/summary")
def get_summary():
    total = analysis_collection.count_documents({})
    high_risk = analysis_collection.count_documents({"risk_level": "HIGH"})
    medium_risk = analysis_collection.count_documents({"risk_level": "MEDIUM"})
    low_risk = analysis_collection.count_documents({"risk_level": "LOW"})

    last_24h = datetime.utcnow() - timedelta(hours=24)
    recent = analysis_collection.count_documents({
        "timestamp": {"$gte": last_24h}
    })

    last_7d = datetime.utcnow() - timedelta(days=7)
    weekly_high = analysis_collection.count_documents({
        "risk_level": "HIGH",
        "timestamp": {"$gte": last_7d}
    })

    return {
        "total_analyzed": total,
        "high_risk": high_risk,
        "medium_risk": medium_risk,
        "low_risk": low_risk,
        "last_24_hours": recent,
        "weekly_high_risk": weekly_high
    }

@router.get("/recent-alerts")
def get_recent_alerts(limit: int = 20):
    alerts = list(
        analysis_collection
        .find(
            {"risk_level": {"$in": ["HIGH", "MEDIUM"]}},
            {"_id": 0}
        )
        .sort("timestamp", -1)
        .limit(limit)
    )
    for alert in alerts:
        if "timestamp" in alert:
            alert["timestamp"] = str(alert["timestamp"])
    return {"alerts": alerts, "total": len(alerts)}

@router.get("/activity-log")
def get_activity_log(limit: int = 100):
    logs = list(
        analysis_collection
        .find({}, {"_id": 0})
        .sort("timestamp", -1)
        .limit(limit)
    )
    for log in logs:
        if "timestamp" in log:
            log["timestamp"] = str(log["timestamp"])
    return {"logs": logs, "total": len(logs)}

@router.get("/platform-stats")
def get_platform_stats():
    platforms = analysis_collection.distinct("platform")
    platform_data = []
    for platform in platforms:
        count = analysis_collection.count_documents({"platform": platform})
        high = analysis_collection.count_documents({
            "platform": platform,
            "risk_level": "HIGH"
        })
        platform_data.append({
            "platform": platform,
            "total": count,
            "high_risk": high
        })
    return {"platforms": platform_data}

@router.get("/risk-trend")
def get_risk_trend():
    trend_data = []
    for i in range(7):
        day_start = datetime.utcnow() - timedelta(days=i+1)
        day_end = datetime.utcnow() - timedelta(days=i)
        high = analysis_collection.count_documents({
            "risk_level": "HIGH",
            "timestamp": {"$gte": day_start, "$lt": day_end}
        })
        medium = analysis_collection.count_documents({
            "risk_level": "MEDIUM",
            "timestamp": {"$gte": day_start, "$lt": day_end}
        })
        low = analysis_collection.count_documents({
            "risk_level": "LOW",
            "timestamp": {"$gte": day_start, "$lt": day_end}
        })
        trend_data.append({
            "date": day_start.strftime("%Y-%m-%d"),
            "high": high,
            "medium": medium,
            "low": low
        })
    return {"trend": trend_data}