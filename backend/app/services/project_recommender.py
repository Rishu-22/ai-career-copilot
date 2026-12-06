"""
Phase 4: AI Project Recommendation Engine & Project Library Catalog.
Provides domain-specific, skill-gap-bridging project recommendations and a curated library
of portfolio projects covering Web, API, AI/ML, Cloud, IoT, Embedded, and DevOps domains.
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class ProjectRecommendationItem(BaseModel):
    id: str
    title: str
    category: str
    difficulty: str
    estimated_hours: int
    target_skills: List[str]
    description: str
    architecture: str
    resume_impact: str
    interview_talking_points: List[str]
    is_iot: bool = False
    hardware_target: Optional[str] = None


PROJECT_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "proj-distributed-task-queue",
        "title": "High-Throughput Distributed Task Engine",
        "category": "Backend",
        "difficulty": "Intermediate",
        "estimated_hours": 24,
        "tech_stack": ["Python", "FastAPI", "Redis", "Celery", "Docker", "PostgreSQL"],
        "target_skills": ["Python", "Redis", "FastAPI", "Docker", "Celery"],
        "description": "Distributed asynchronous task scheduling system with dead-letter queue, exponential backoff, worker pooling, and real-time WebSocket telemetry.",
        "architecture": "Producer-consumer model with Redis stream broker, distributed worker nodes, and async FastAPI ingress gateway.",
        "resume_impact": "Engineered distributed task queue processing 50k+ jobs/hour with Redis broker and Celery workers, achieving sub-20ms p99 job dispatch latency.",
        "interview_talking_points": [
            "Handled worker crashes using Redis visibility timeouts and dead-letter queues.",
            "Designed idempotent job deduplication via SHA-256 payload hashing."
        ],
        "is_iot": False
    },
    {
        "id": "proj-rag-knowledge-agent",
        "title": "Autonomous RAG Knowledge Retrieval Agent",
        "category": "AI/ML",
        "difficulty": "Advanced",
        "estimated_hours": 30,
        "tech_stack": ["Python", "LangChain", "ChromaDB", "FastAPI", "Docker", "OpenAI/Gemini"],
        "target_skills": ["Python", "LangChain", "Vector Databases", "Embeddings", "FastAPI"],
        "description": "Production retrieval-augmented generation engine with hybrid semantic search, chunk reranking, multi-tenant vector namespaces, and streaming response delivery.",
        "architecture": "Document chunking & vector embedding pipeline with cross-encoder re-ranking and streaming token inference.",
        "resume_impact": "Built enterprise RAG engine with hybrid dense-sparse vector search, boosting document recall to 94.2% across 100k+ technical PDFs.",
        "interview_talking_points": [
            "Implemented reciprocal rank fusion (RRF) combining BM25 keyword search with cosine vector similarity.",
            "Mitigated hallucination via source citation grounding and confidence scoring thresholds."
        ],
        "is_iot": False
    },
    {
        "id": "proj-esp32-telemetry-node",
        "title": "ESP32 Industrial Environmental Telemetry Node",
        "category": "Embedded / IoT",
        "difficulty": "Intermediate",
        "estimated_hours": 20,
        "tech_stack": ["C++", "ESP32", "FreeRTOS", "MQTT", "FastAPI", "TimescaleDB"],
        "target_skills": ["C++", "ESP32", "FreeRTOS", "MQTT", "Embedded C"],
        "description": "Low-power edge sensor station using ESP32 with FreeRTOS multitasking, deep sleep power cycling, encrypted MQTT telemetry transmission, and cloud ingestion.",
        "architecture": "Dual-core ESP32 reading I2C/SPI sensors on core 0, servicing TLS-encrypted MQTT transmission queue on core 1.",
        "resume_impact": "Developed FreeRTOS dual-core ESP32 firmware running MQTT over TLS with deep-sleep power management, cutting battery draw to <15uA.",
        "interview_talking_points": [
            "Utilized FreeRTOS task queues and mutex locks to prevent race conditions during sensor ADC sampling.",
            "Implemented offline flash buffer logging to survive intermittent WiFi drops without data loss."
        ],
        "is_iot": True,
        "hardware_target": "ESP32 DevKit V1"
    },
    {
        "id": "proj-cloud-kubernetes-gitops",
        "title": "Zero-Downtime GitOps CI/CD Platform",
        "category": "DevOps",
        "difficulty": "Advanced",
        "estimated_hours": 28,
        "tech_stack": ["Kubernetes", "Terraform", "GitHub Actions", "ArgoCD", "Prometheus", "Helm"],
        "target_skills": ["Kubernetes", "Docker", "Terraform", "CI/CD", "Prometheus", "AWS"],
        "description": "Declarative GitOps infrastructure deployment with automated blue-green progressive rollouts, Prometheus metric-driven canaries, and automated rollback triggers.",
        "architecture": "Terraform-provisioned cloud infrastructure managed via ArgoCD operator watching GitHub repository manifests.",
        "resume_impact": "Architected GitOps pipeline using ArgoCD and Kubernetes, shrinking release cycle from 3 days to 8 minutes with 99.99% service availability.",
        "interview_talking_points": [
            "Configured Prometheus automated canary analysis with 5-minute metric observation windows.",
            "Managed secrets dynamically using External Secrets Operator syncing with cloud secrets managers."
        ],
        "is_iot": False
    },
    {
        "id": "proj-realtime-collaborative-canvas",
        "title": "Real-Time Collaborative Canvas Engine",
        "category": "Full Stack",
        "difficulty": "Intermediate",
        "estimated_hours": 22,
        "tech_stack": ["TypeScript", "Next.js", "WebSockets", "Node.js", "Redis", "Tailwind CSS"],
        "target_skills": ["TypeScript", "WebSockets", "Next.js", "React", "Redis"],
        "description": "Interactive collaborative whiteboard with sub-30ms cursor sync using WebSockets, operational transformation/CRDT conflict resolution, and Redis pub/sub.",
        "architecture": "Next.js frontend with Canvas API connected via WebSockets to stateful gateway with Redis backplane.",
        "resume_impact": "Created real-time collaborative workspace supporting 50+ concurrent editors per canvas using WebSockets and Redis pub/sub.",
        "interview_talking_points": [
            "Resolved multi-user edit conflicts using Last-Write-Wins and CRDT state synchronization.",
            "Optimized rendering pipeline with HTML5 Canvas dirty-rectangle redraws."
        ],
        "is_iot": False
    },
    {
        "id": "proj-cloud-native-microservices",
        "title": "Cloud-Native API Gateway & Auth Service",
        "category": "Backend",
        "difficulty": "Advanced",
        "estimated_hours": 26,
        "tech_stack": ["Go", "FastAPI", "PostgreSQL", "Docker", "JWT", "Redis"],
        "target_skills": ["Go", "Docker", "PostgreSQL", "JWT", "Microservices", "REST APIs"],
        "description": "High-performance reverse proxy and identity gateway featuring token bucket rate-limiting, JWT validation, circuit breaking, and distributed tracing.",
        "architecture": "Stateless reverse proxy routing traffic to isolated backend services with centralized Redis session and rate limit cache.",
        "resume_impact": "Engineered high-throughput API gateway sustaining 25k RPS with token-bucket rate limiting and <4ms routing overhead.",
        "interview_talking_points": [
            "Implemented token bucket rate limiter in Redis using atomic Lua scripts.",
            "Applied circuit breaker pattern to prevent cascading failures across downstream microservices."
        ],
        "is_iot": False
    },
    {
        "id": "proj-smart-home-gateway",
        "title": "Smart Home IoT Edge Controller",
        "category": "Embedded / IoT",
        "difficulty": "Advanced",
        "estimated_hours": 25,
        "tech_stack": ["C++", "ESP32", "Zigbee/BLE", "MQTT", "Python", "SQLite"],
        "target_skills": ["C++", "ESP32", "IoT", "BLE", "MQTT", "Python"],
        "description": "Edge IoT gateway bridging BLE/Zigbee sensor beacons to cloud dashboards via local MQTT broker with offline automation rules.",
        "architecture": "ESP32 BLE scanner decoding peripheral GATT advertisements and forwarding normalized telemetry over MQTT.",
        "resume_impact": "Designed embedded IoT gateway collecting 12+ sensor streams simultaneously with automatic mesh re-routing.",
        "interview_talking_points": [
            "Managed BLE scan duty cycles to balance detection latency against power consumption.",
            "Implemented localized rule engine executing automations without internet connectivity."
        ],
        "is_iot": True,
        "hardware_target": "ESP32-S3"
    },
    {
        "id": "proj-event-driven-analytics",
        "title": "Event-Driven Real-Time Data Pipeline",
        "category": "Data Science",
        "difficulty": "Intermediate",
        "estimated_hours": 24,
        "tech_stack": ["Python", "Apache Kafka", "PostgreSQL", "Docker", "Pandas"],
        "target_skills": ["Python", "Kafka", "Data Engineering", "SQL", "Docker"],
        "description": "Real-time clickstream analytics engine consuming event streams from Kafka, running streaming aggregations, and updating live analytical materialized views.",
        "architecture": "Event producer emitting telemetry to Kafka partitions with consumer groups streaming into analytical store.",
        "resume_impact": "Constructed event-driven data pipeline handling 2M+ daily events with exactly-once processing semantics.",
        "interview_talking_points": [
            "Tuned consumer group partition assignments to avoid consumer lag spikes.",
            "Enforced schema validation using Avro / JSON schemas on ingress."
        ],
        "is_iot": False
    }
]


def recommend_projects_for_skill_gaps(
    skill_gaps: List[str],
    user_skills: Optional[List[str]] = None,
    target_role: Optional[str] = None,
    limit: int = 4
) -> List[Dict[str, Any]]:
    """
    Intelligently ranks and tailors projects from the catalog that bridge identified skill gaps.
    Scores each candidate project based on:
    1. Coverage of missing skills (primary)
    2. Role relevance (secondary)
    3. Feasibility given user's existing skillset
    """
    skill_gaps_lower = {s.lower() for s in skill_gaps}
    user_skills_lower = {s.lower() for s in (user_skills or [])}

    scored_projects = []

    for proj in PROJECT_CATALOG:
        proj_skills_lower = {s.lower() for s in proj["target_skills"]}

        # Count how many missing skills this project directly covers
        bridged_gaps = [
            skill for skill in skill_gaps
            if any(proj_s == skill.lower() or proj_s in skill.lower() or skill.lower() in proj_s for proj_s in proj_skills_lower)
        ]

        # Calculate overlap with user's existing skills for familiarity
        familiar_skills = [
            s for s in proj["target_skills"]
            if s.lower() in user_skills_lower
        ]

        # Score formulation:
        # +30 per bridged gap
        # +10 if project category aligns with target role
        # +5 per familiar skill (to make completion realistic)
        score = len(bridged_gaps) * 30.0 + len(familiar_skills) * 5.0

        if target_role:
            role_lower = target_role.lower()
            cat_lower = proj["category"].lower()
            if ("backend" in role_lower and "backend" in cat_lower) or \
               ("data" in role_lower and "data" in cat_lower) or \
               ("ai" in role_lower and "ai" in cat_lower) or \
               ("iot" in role_lower or "embedded" in role_lower and "embedded" in cat_lower) or \
               ("devops" in role_lower or "cloud" in role_lower and "devops" in cat_lower) or \
               ("full" in role_lower and "full" in cat_lower):
                score += 15.0

        # Create tailored recommendation object
        scored_projects.append({
            "id": proj["id"],
            "title": proj["title"],
            "category": proj["category"],
            "difficulty": proj["difficulty"],
            "estimated_hours": proj["estimated_hours"],
            "tech_stack": proj["tech_stack"],
            "skills_covered": bridged_gaps or proj["target_skills"][:3],
            "description": proj["description"],
            "architecture": proj["architecture"],
            "resume_value": proj["resume_impact"],
            "interview_talking_points": proj["interview_talking_points"],
            "is_iot": proj.get("is_iot", False),
            "hardware_target": proj.get("hardware_target"),
            "bridge_score": round(score, 1)
        })

    # Sort descending by bridge score
    scored_projects.sort(key=lambda x: x["bridge_score"], reverse=True)

    return scored_projects[:limit]


def get_curated_project_library(
    category: Optional[str] = None,
    difficulty: Optional[str] = None,
    search: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Returns curated project library items with optional filtering.
    """
    results = []
    for item in PROJECT_CATALOG:
        if category and category.lower() != "all" and category.lower() not in item["category"].lower():
            continue
        if difficulty and difficulty.lower() != "all" and difficulty.lower() != item["difficulty"].lower():
            continue
        if search:
            q = search.lower()
            match = (
                q in item["title"].lower()
                or q in item["description"].lower()
                or any(q in s.lower() for s in item["tech_stack"])
            )
            if not match:
                continue

        results.append({
            "id": item["id"],
            "title": item["title"],
            "category": item["category"],
            "difficulty": item["difficulty"],
            "estimated_hours": item["estimated_hours"],
            "tech_stack": item["tech_stack"],
            "description": item["description"],
            "resume_value": item["resume_impact"],
            "interview_value": item["interview_talking_points"][0] if item["interview_talking_points"] else "",
            "is_iot": item.get("is_iot", False)
        })

    return results
