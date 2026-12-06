"""
Curated System Knowledge Base (Seed Library) for Phase 12.

Provides built-in, production-grade knowledge items:
- Architecture Patterns (CQRS/Event Sourcing, Microservices Gateway, Distributed Caching)
- Interview Guides (STAR Framework, System Design Primer, Whiteboard Approach)
- Skill Benchmarks (Mid -> Senior Backend Engineer, Staff AI/ML Engineer)
- Tech Playbooks (FastAPI Production Checklist, React/Next.js Core Web Vitals)
"""

from typing import List, Dict, Any

SEED_KNOWLEDGE_ITEMS: List[Dict[str, Any]] = [
    {
        "title": "System Design: Microservices API Gateway & Rate Limiting",
        "category": "architecture_pattern",
        "tags": ["system design", "microservices", "api gateway", "rate limiting", "distributed systems"],
        "content": {
            "summary": "Design pattern for centralizing authentication, TLS termination, telemetry, and rate limiting.",
            "principles": [
                "Single point of entry for external traffic to decouple client from internal service topology",
                "Token bucket or sliding window counter for distributed rate limiting using Redis",
                "Circuit breaker integration (e.g. Resilience4j or Envoy) to prevent cascading failures",
                "Idempotency keys on mutating POST requests via Redis TTL"
            ],
            "common_pitfalls": [
                "Gateway as a single point of failure (must run behind L4 load balancer with multi-AZ instances)",
                "Putting business logic into the gateway (keep it strictly for routing and cross-cutting concerns)"
            ],
            "recommended_interview_points": [
                "Mention Redis cluster for centralized rate limit token counters",
                "Discuss SSL termination and mTLS inside the private VPC",
                "Explain latency overhead: sub-5ms SLA through asynchronous reverse proxy"
            ]
        }
    },
    {
        "title": "Behavioral Interview: Mastering the STAR Method",
        "category": "interview_guide",
        "tags": ["behavioral", "interview", "star method", "leadership", "communication"],
        "content": {
            "summary": "Framework for delivering high-impact, quantified answers to behavioral questions.",
            "sections": {
                "Situation": "15-20% of response. Set clear context: company, team size, project, and primary challenge.",
                "Task": "10-15% of response. Specifically outline YOUR personal responsibility, not just the team's role.",
                "Action": "50-60% of response. Walk through technical & leadership actions taken. Focus on why decisions were made.",
                "Result": "15-20% of response. Quantified outcomes: % latency reduction, $ saved, deployment frequency, team adoption."
            },
            "pro_tips": [
                "Never say 'we' for the Action phase—interviewers evaluate your individual ownership.",
                "Prepare 5 pillar stories: conflict resolution, technical failure, high ambiguity, tight deadline, mentorship."
            ]
        }
    },
    {
        "title": "Engineering Benchmark: Mid-Level to Senior Backend Engineer",
        "category": "skill_benchmark",
        "tags": ["career", "benchmark", "backend", "senior engineer", "competency"],
        "content": {
            "summary": "Core technical and behavioral distinctions required to advance from Mid to Senior Engineer.",
            "criteria": [
                {
                    "dimension": "System Design & Scale",
                    "mid_level": "Builds features inside existing architecture; uses ORMs and SQL effectively.",
                    "senior_level": "Architects resilient multi-service workflows; designs DB indexes, partitioning, and caching tiers."
                },
                {
                    "dimension": "Operational Excellence",
                    "mid_level": "Fixes bugs upon alert; writes unit and integration tests for new endpoints.",
                    "senior_level": "Owns observability (OpenTelemetry, Prometheus, Grafana), designs SLOs/SLIs, conducts post-mortems."
                },
                {
                    "dimension": "Team Multiplier",
                    "mid_level": "Participates in code reviews and assists junior peers when asked.",
                    "senior_level": "Drives RFCs/proposals, unblocks peers proactively, establishes architectural conventions across teams."
                }
            ]
        }
    },
    {
        "title": "Production FastAPI Service Checklist",
        "category": "tech_playbook",
        "tags": ["fastapi", "python", "backend", "production", "performance"],
        "content": {
            "summary": "Mandatory architectural standards for shipping FastAPI microservices to high-throughput environments.",
            "checklist": [
                "Use Uvicorn with Gunicorn process workers (workers = 2 * CPU cores + 1)",
                "Avoid CPU-bound tasks in async def endpoints; offload with BackgroundTasks or Celery/RQ",
                "Configure SQLAlchemy connection pool with pool_pre_ping=True and appropriate pool_recycle (e.g. 1800s)",
                "Pydantic v2 model_config = ConfigDict(from_attributes=True) for fast serialization",
                "Explicit CORS origins (never allow-all '*' in production)",
                "Structured JSON logging with request-id correlation middleware"
            ]
        }
    },
    {
        "title": "Staff AI/ML Engineer Competency Matrix",
        "category": "skill_benchmark",
        "tags": ["ai", "machine learning", "llm", "staff engineer", "rag", "evals"],
        "content": {
            "summary": "Technical and strategic capabilities expected for Staff-level applied AI/ML practitioners.",
            "competencies": [
                "Evals First: Automated evaluation harnesses (Ragas, TruLens, custom LLM-as-judge with golden datasets)",
                "Inference Optimization: Quantization (AWQ, GPTQ), vLLM / TensorRT-LLM serving, latency budgeting",
                "Hybrid Retrieval: Dense embeddings combined with BM25 sparse lexical search and cross-encoder re-ranking",
                "Guardrails & Security: Input sanitization, prompt injection defense, PII redacting, semantic cache integration"
            ]
        }
    }
]
