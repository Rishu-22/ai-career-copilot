"""
Phase 9: Interview Preparation & Mock Interviews Service.
Provides curated question banks across categories (Technical, System Design, Behavioral, IoT/Embedded)
and answer evaluation logic.
"""

from typing import List, Dict, Any, Optional

CURATED_QUESTION_BANK: List[Dict[str, Any]] = [
    {
        "id": "qb_sys_1",
        "role": "Backend Engineer",
        "category": "System Design",
        "difficulty": "Medium",
        "question": "How would you design a distributed URL shortening service (like Bitly) handling 100M daily active users?",
        "key_points": ["Base62 encoding", "Hashing collision strategies", "Redis caching layer", "Database sharding", "Rate limiting"],
        "sample_answer": "Use Base62 encoding on an auto-incrementing ID or MD5 hash prefix. Cache top 20% URLs in Redis cluster, store mapping in horizontally sharded NoSQL/SQL DB with read replicas."
    },
    {
        "id": "qb_tech_2",
        "role": "Full Stack Engineer",
        "category": "Technical",
        "difficulty": "Medium",
        "question": "Explain the difference between optimistic locking and pessimistic locking with a real-world scenario.",
        "key_points": ["Row versioning", "SELECT FOR UPDATE", "High concurrency vs contention", "Deadlock risks"],
        "sample_answer": "Optimistic locking checks a version column before committing (ideal for low collision scenarios like profile updates). Pessimistic locking acquires a DB lock immediately (ideal for seat bookings or inventory checkout where collision is high)."
    },
    {
        "id": "qb_beh_3",
        "role": "Software Engineer",
        "category": "Behavioral",
        "difficulty": "Easy",
        "question": "Tell me about a time you strongly disagreed with a product or architecture decision. How did you handle it?",
        "key_points": ["STAR framework", "Data-driven disagreement", "Constructive debate", "Commit and support outcome"],
        "sample_answer": "In my previous role, product wanted synchronous payment webhook processing. I prepared load testing data showing webhook queue saturation, presented an async Kafka architecture, and we aligned on an async retry queue."
    },
    {
        "id": "qb_iot_4",
        "role": "Embedded / IoT Engineer",
        "category": "Technical",
        "difficulty": "Hard",
        "question": "How do you minimize power consumption on an ESP32 edge device reporting sensor telemetry over MQTT?",
        "key_points": ["Deep sleep cycles", "RTC memory persistence", "MQTT keep-alive tuning", "WiFi connection caching"],
        "sample_answer": "Keep the device in deep sleep (~10uA current draw), wake periodically via RTC timer, sample ADC sensors quickly, store readings in RTC slow memory, and only turn on WiFi/RF radio when a threshold is breached or a batch is ready."
    },
    {
        "id": "qb_db_5",
        "role": "Data / Backend Engineer",
        "category": "Technical",
        "difficulty": "Medium",
        "question": "What is the difference between a clustered and non-clustered index, and how does it affect query execution?",
        "key_points": ["Physical disk ordering", "Leaf page contents", "Secondary pointer lookup", "Index scans"],
        "sample_answer": "A clustered index defines the physical order of data on disk (only one per table, usually primary key). A non-clustered index stores sorted keys with pointers to the data rows."
    }
]


def get_curated_questions(
    role: Optional[str] = None,
    category: Optional[str] = None,
    difficulty: Optional[str] = None
) -> List[Dict[str, Any]]:
    results = CURATED_QUESTION_BANK
    if role:
        role_lower = role.lower()
        results = [q for q in results if role_lower in q["role"].lower() or "engineer" in q["role"].lower()]
    if category:
        cat_lower = category.lower()
        results = [q for q in results if q["category"].lower() == cat_lower]
    if difficulty:
        diff_lower = difficulty.lower()
        results = [q for q in results if q["difficulty"].lower() == diff_lower]
    return results
