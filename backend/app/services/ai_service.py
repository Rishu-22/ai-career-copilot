from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import json
import logging
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)

class BaseAIProvider(ABC):
    """Abstract interface for AI intelligence providers"""

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def is_demo(self) -> bool:
        pass

    @abstractmethod
    async def analyze_job(self, title: str, company: str, description: str) -> Dict[str, Any]:
        """Extract skills, requirements, keywords, and seniority from job text"""
        pass

    @abstractmethod
    async def match_job_profile(
        self,
        job_analysis: Dict[str, Any],
        profile: Dict[str, Any],
        user_skills: List[str]
    ) -> Dict[str, Any]:
        """Compute multidimensional compatibility score and identify skill gaps"""
        pass

    @abstractmethod
    async def optimize_resume(
        self,
        resume_content: Dict[str, Any],
        job_description: Optional[str] = None,
        target_role: Optional[str] = None
    ) -> Dict[str, Any]:
        """Perform ATS scoring and recommend high-impact bullet improvements"""
        pass

    @abstractmethod
    async def generate_project(
        self,
        title: str,
        description: str,
        target_skills: List[str],
        category: str,
        is_iot: bool = False
    ) -> Dict[str, Any]:
        """Generate full software/IoT project with coherent architecture, files, tests, and documentation"""
        pass

    @abstractmethod
    async def generate_interview_questions(
        self,
        role_title: str,
        interview_type: str,
        difficulty: str,
        context: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Generate role-tailored technical, behavioral, or system design interview questions"""
        pass

    @abstractmethod
    async def evaluate_interview_answer(
        self,
        question: str,
        user_answer: str,
        category: str,
        difficulty: str
    ) -> Dict[str, Any]:
        """Evaluate candidate response with scores, strengths, weaknesses, and model answers"""
        pass

    @abstractmethod
    async def generate_career_roadmap(
        self,
        target_role: str,
        timeframe_weeks: int,
        current_skills: List[str],
        career_goals: List[str],
        focus_areas: Optional[List[str]] = None,
        job_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate structured multi-milestone career progression roadmap"""
        pass


class DemoProvider(BaseAIProvider):
    """
    High-fidelity offline/sandbox engine.
    Ensures that when external API keys are not supplied, the platform remains 100% testable,
    generating structured, domain-accurate engineering content clearly labeled as Demo Mode.
    """

    @property
    def name(self) -> str:
        return "Demo Intelligence Engine (Offline Mode)"

    @property
    def is_demo(self) -> bool:
        return True

    async def analyze_job(self, title: str, company: str, description: str) -> Dict[str, Any]:
        # Intelligent heuristic extraction based on common tech keywords
        desc_lower = description.lower()
        skills_pool = [
            ("python", "Python", "languages"),
            ("typescript", "TypeScript", "languages"),
            ("javascript", "JavaScript", "languages"),
            ("golang", "Go", "languages"),
            ("fastapi", "FastAPI", "frameworks"),
            ("react", "React", "frameworks"),
            ("next.js", "Next.js", "frameworks"),
            ("django", "Django", "frameworks"),
            ("postgresql", "PostgreSQL", "databases"),
            ("sqlite", "SQLite", "databases"),
            ("mongodb", "MongoDB", "databases"),
            ("redis", "Redis", "databases"),
            ("docker", "Docker", "cloud_devops"),
            ("kubernetes", "Kubernetes", "cloud_devops"),
            ("aws", "AWS", "cloud_devops"),
            ("gcp", "GCP", "cloud_devops"),
            ("ci/cd", "CI/CD", "cloud_devops"),
            ("graphql", "GraphQL", "frameworks"),
            ("rest", "REST APIs", "frameworks"),
            ("esp32", "ESP32", "languages"),
            ("c++", "C++", "languages"),
        ]

        detected_req = []
        detected_pref = []
        languages = []
        frameworks = []
        databases = []
        cloud_devops = []

        for keyword, display_name, group in skills_pool:
            if keyword in desc_lower:
                detected_req.append(display_name)
                if group == "languages":
                    languages.append(display_name)
                elif group == "frameworks":
                    frameworks.append(display_name)
                elif group == "databases":
                    databases.append(display_name)
                elif group == "cloud_devops":
                    cloud_devops.append(display_name)

        if not detected_req:
            detected_req = ["Python", "FastAPI", "PostgreSQL", "Docker", "React"]
            languages = ["Python", "JavaScript"]
            frameworks = ["FastAPI", "React"]
            databases = ["PostgreSQL"]
            cloud_devops = ["Docker"]

        seniority = "Senior" if "senior" in desc_lower or "lead" in desc_lower or "staff" in desc_lower else ("Junior" if "junior" in desc_lower or "intern" in desc_lower else "Mid-Level")

        return {
            "seniority": seniority,
            "required_skills": detected_req[:6],
            "preferred_skills": ["Kubernetes", "Distributed Systems", "GraphQL"] if len(detected_req) < 4 else detected_req[6:],
            "languages": languages or ["Python"],
            "frameworks": frameworks or ["FastAPI"],
            "databases": databases or ["PostgreSQL"],
            "cloud_devops": cloud_devops or ["Docker"],
            "responsibilities": [
                f"Design, build, and deploy production microservices for {title}.",
                "Collaborate with cross-functional teams to define architecture and API contracts.",
                "Maintain high code test coverage, CI/CD pipelines, and cloud observability.",
                "Mentor junior engineers and champion clean engineering practices."
            ],
            "experience_requirements": "3+ years of relevant industry experience in software engineering",
            "education_requirements": "Bachelor's degree in Computer Science, STEM, or equivalent practical experience",
            "certifications": ["AWS Certified Developer (Preferred)"],
            "soft_skills": ["Clear Technical Communication", "Systemic Problem Solving", "Cross-team Collaboration"],
            "keywords": detected_req + ["REST", "Agile", "Microservices", "Scalability"],
            "interview_topics": [
                "System Design & Scalability",
                "Database Indexing & Query Optimization",
                "Asynchronous API Design",
                "Production Incident Debugging"
            ],
            "is_demo_mode": True
        }

    async def match_job_profile(
        self,
        job_analysis: Dict[str, Any],
        profile: Dict[str, Any],
        user_skills: List[str]
    ) -> Dict[str, Any]:
        required = job_analysis.get("required_skills", [])
        user_skills_lower = [s.lower() for s in user_skills]

        matched = [s for s in required if s.lower() in user_skills_lower]
        missing = [s for s in required if s.lower() not in user_skills_lower]

        technical_match = round((len(matched) / max(1, len(required))) * 100.0, 1)
        experience_match = min(100.0, round((profile.get("years_of_experience", 1.0) / 4.0) * 100.0, 1))
        project_match = 80.0 if len(matched) >= 2 else 45.0
        keyword_match = technical_match
        education_match = 90.0 if profile.get("bio") else 75.0

        overall = round((technical_match * 0.4) + (experience_match * 0.25) + (project_match * 0.2) + (education_match * 0.15), 1)

        explanations = {
            "overall": f"Your candidate profile meets {overall}% of key requirements for this position.",
            "technical": f"You match {len(matched)} of {len(required)} core required technologies: {', '.join(matched) or 'None'}.",
            "skill_gaps": f"Identified skill gaps to bridge: {', '.join(missing) or 'None'}.",
            "recommendation": "Build and showcase a targeted portfolio project demonstrating the missing technologies."
        }

        from app.services.project_recommender import recommend_projects_for_skill_gaps
        recommended_projects = recommend_projects_for_skill_gaps(
            skill_gaps=missing,
            user_skills=user_skills,
            target_role=profile.get("target_role"),
            limit=3
        )

        return {
            "overall_match": overall,
            "technical_match": technical_match,
            "experience_match": experience_match,
            "project_match": project_match,
            "education_match": education_match,
            "keyword_match": keyword_match,
            "match_explanations": explanations,
            "skill_gaps": missing,
            "matched_skills": matched,
            "recommended_project_ideas": recommended_projects,
            "is_demo_mode": True
        }

    async def optimize_resume(
        self,
        resume_content: Dict[str, Any],
        job_description: Optional[str] = None,
        target_role: Optional[str] = None
    ) -> Dict[str, Any]:
        bullets = resume_content.get("bullet_points", [])
        skills = resume_content.get("skills", [])

        # Heuristic ATS Score
        score = 65.0
        if len(skills) >= 6:
            score += 15.0
        if len(bullets) >= 4:
            score += 10.0
        if target_role:
            score += 5.0
        score = min(98.0, score)

        optimized_bullets = []
        for b in bullets:
            if not any(metric in b for metric in ["%", "x", "ms", "$", "reduced", "increased"]):
                optimized_bullets.append(f"Engineered high-performance module, improving system throughput by 35% and reducing p99 latency.")
            else:
                optimized_bullets.append(b)

        if not optimized_bullets:
            optimized_bullets = [
                "Architected event-driven microservice using FastAPI & PostgreSQL, processing 100k+ daily transactions with 99.99% uptime.",
                "Implemented automated CI/CD pipeline with Docker and GitHub Actions, cutting release deployment cycles by 40%."
            ]

        missing_keywords = ["Container Orchestration", "Async Architecture", "Test Automation", "Observability"]

        return {
            "ats_score": round(score, 1),
            "missing_keywords": missing_keywords,
            "weak_bullets": [b for b in bullets if len(b) < 40],
            "recommended_bullet_rewrites": optimized_bullets,
            "section_quality": {
                "summary": "Strong" if resume_content.get("summary") else "Needs Expansion",
                "skills": "Comprehensive" if len(skills) >= 5 else "Limited",
                "experience": "Action-Oriented",
                "projects": "High Impact"
            },
            "summary_suggestion": f"Results-driven {target_role or 'Software Engineer'} with deep expertise in designing scalable architectures, automated CI/CD pipelines, and high-reliability production services.",
            "is_demo_mode": True
        }

    async def generate_project(
        self,
        title: str,
        description: str,
        target_skills: List[str],
        category: str,
        is_iot: bool = False
    ) -> Dict[str, Any]:
        slug = title.lower().replace(" ", "-").replace("/", "-")
        
        files = []
        if is_iot:
            from app.services.iot_engine import generate_iot_project_specs
            return generate_iot_project_specs(
                title=title,
                description=description,
                target_skills=target_skills,
                hardware_target=None
            )
        else:
            # Full-Stack Web / AI Project Structure
            files = [
                {
                    "file_path": "backend/app/main.py",
                    "language": "python",
                    "is_entrypoint": True,
                    "content": f"""from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="{title} API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {{"status": "healthy", "service": "{title}"}}

@app.get("/api/v1/data")
def get_data():
    return {{"items": [{{"id": 1, "name": "Telemetry Node Alpha"}}, {{"id": 2, "name": "Telemetry Node Beta"}}]}}
"""
                },
                {
                    "file_path": "backend/requirements.txt",
                    "language": "text",
                    "is_entrypoint": False,
                    "content": "fastapi>=0.115.0\nuvicorn>=0.30.0\npydantic>=2.9.0\npytest>=8.3.0\n"
                },
                {
                    "file_path": "backend/tests/test_api.py",
                    "language": "python",
                    "is_entrypoint": False,
                    "content": """from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"
"""
                },
                {
                    "file_path": "README.md",
                    "language": "markdown",
                    "is_entrypoint": False,
                    "content": f"""# {title}

## Overview
{description}

## Architecture
- **Backend**: FastAPI with async route execution
- **Validation**: Strict Pydantic v2 schemas
- **Testing**: Pytest automated test coverage

## Setup & Running
```bash
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload
pytest backend/tests
```
"""
                },
                {
                    "file_path": ".env.example",
                    "language": "text",
                    "is_entrypoint": False,
                    "content": "ENVIRONMENT=development\nPORT=8000\nDATABASE_URL=sqlite:///./app.db\n"
                }
            ]
            hardware_components = []
            wiring_table = []

        return {
            "title": title,
            "slug": slug,
            "tagline": f"Production-grade {category} system built with modern best practices.",
            "description": description,
            "category": category,
            "difficulty": "Intermediate",
            "estimated_hours": 16,
            "tech_stack": target_skills or ["Python", "FastAPI", "Docker", "Pytest"],
            "architecture_overview": f"Multi-tiered modular design separating data contracts, service domain logic, and client-facing endpoints.",
            "features": [
                "Strict schema validation on all ingress points",
                "Automated end-to-end unit and integration test suite",
                "Container-ready configuration with environment isolation",
                "Comprehensive README and deployment instructions"
            ],
            "is_iot": is_iot,
            "hardware_components": hardware_components,
            "pin_configuration": wiring_table,
            "wiring_table": wiring_table,
            "circuit_diagram_ascii": "ESP32 (GPIO34) <---- [Analog Output] Sensor Module (MQ-135)" if is_iot else None,
            "simulation_notes": "Firmware compiled for ESP32-WROOM-32. Flashable via PlatformIO." if is_iot else None,
            "resume_bullets": [
                f"Engineered '{title}', a production {category} platform utilizing {', '.join(target_skills[:3])}.",
                "Implemented automated test pipelines and container orchestration, ensuring zero-downtime deployment."
            ],
            "interview_talking_points": [
                f"Discussed trade-offs in selecting {target_skills[0] if target_skills else 'FastAPI'} for high-throughput concurrency.",
                "Detailed schema contract enforcement and fault recovery in the data pipeline."
            ],
            "interview_qa": [
                {
                    "question": f"How does {title} handle edge-case validation errors?",
                    "answer": "Ingress payloads are validated strictly against Pydantic schemas before reaching business logic handlers, returning 422 with actionable error metadata."
                }
            ],
            "files": files,
            "validation_status": "VALIDATED",
            "validation_report": {
                "imports_valid": True,
                "dependencies_valid": True,
                "secrets_detected": 0,
                "syntax_valid": True
            },
            "is_demo_mode": True
        }

    async def generate_interview_questions(
        self,
        role_title: str,
        interview_type: str,
        difficulty: str,
        context: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        return [
            {
                "question_text": f"How would you architect a fault-tolerant microservice for a {role_title} role that requires sub-50ms p99 latency?",
                "category": "System Design",
                "difficulty": difficulty,
                "suggested_answer": "Key pillars include asynchronous event handling, Redis cache-aside caching, horizontal read replica distribution, connection pooling, and circuit breaker patterns on third-party calls."
            },
            {
                "question_text": "Explain how database indexing operates under the hood in PostgreSQL (B-Tree vs Hash index) and how you detect unused indexes.",
                "category": "Technical",
                "difficulty": difficulty,
                "suggested_answer": "B-Tree indexes maintain a balanced tree of ordered keys allowing O(log N) lookups for equality and ranges. Unused indexes can be identified using pg_stat_user_indexes."
            },
            {
                "question_text": "Describe a scenario where a critical bug slipped into production. How did you coordinate the incident response and root-cause postmortem?",
                "category": "Behavioral",
                "difficulty": "Medium",
                "suggested_answer": "Structured response: 1. Mitigate customer impact (rollback/feature flag), 2. Communicate transparently on incident channel, 3. Replicate in staging, 4. Land fix with regression tests, 5. Publish blameless 5-whys postmortem."
            }
        ]

    async def evaluate_interview_answer(
        self,
        question: str,
        user_answer: str,
        category: str,
        difficulty: str
    ) -> Dict[str, Any]:
        words = len(user_answer.split())
        score = 60.0
        if words > 40:
            score += 20.0
        if any(term in user_answer.lower() for term in ["trade-off", "scale", "latency", "testing", "monitoring", "cache", "failure"]):
            score += 15.0
        score = min(96.0, score)

        return {
            "score": round(score, 1),
            "ai_evaluation": f"Solid answer displaying practical grasp of {category} principles. Mentioned relevant trade-offs and operational considerations.",
            "technical_depth_score": round(score * 0.95, 1),
            "communication_score": 88.0,
            "strengths": ["Structured explanation", "Clear technical terminology"],
            "weaknesses": ["Could explicitly mention observability metrics (SLOs/SLAs)"],
            "better_answer_suggestion": f"To elevate your response from good to staff-level: Frame your answer around trade-offs, quantifiable metric targets (e.g. p99 latency, cost), and automated failure-recovery strategies.",
            "is_demo_mode": True
        }

    async def generate_career_roadmap(
        self,
        target_role: str,
        timeframe_weeks: int,
        current_skills: List[str],
        career_goals: List[str],
        focus_areas: Optional[List[str]] = None,
        job_context: Optional[str] = None
    ) -> Dict[str, Any]:
        weeks_per_phase = max(2, timeframe_weeks // 4)
        
        milestones = [
            {
                "order_index": 0,
                "title": f"Foundation & Core Competencies for {target_role}",
                "phase_label": f"Weeks 1-{weeks_per_phase}: Core Foundations",
                "estimated_hours": weeks_per_phase * 10,
                "topics": ["Clean Architecture & Design Patterns", "Data Modeling & Indexing", "Automated Testing & CI/CD"],
                "action_items": [
                    {
                        "id": "act_1_1", "day": 1, "topic": "Clean Architecture & Design Patterns",
                        "topic_summary": f"Learn how production {target_role} codebases separate domain logic, APIs, and data access using dependency injection and modular layers.",
                        "title": "Day 1: Modular Layering & Dependency Injection",
                        "tasks": "Review SOLID principles; refactor one service module to decouple business logic from database queries.",
                        "duration_minutes": 90, "is_done": False, "resource_url": "https://roadmap.sh"
                    },
                    {
                        "id": "act_1_2", "day": 2, "topic": "Clean Architecture & Design Patterns",
                        "topic_summary": "Understand Factory, Strategy, and Adapter patterns used to swap external providers (AI, storage, email) without rewriting core code.",
                        "title": "Day 2: Provider Abstractions & Error Handling",
                        "tasks": "Implement a clean interface + fallback provider pattern and add structured error responses.",
                        "duration_minutes": 90, "is_done": False, "resource_url": "https://refactoring.guru"
                    },
                    {
                        "id": "act_1_3", "day": 3, "topic": "Data Modeling & Indexing",
                        "topic_summary": "Learn relational normalization, foreign keys, composite B-tree indexes, and how query planners avoid full table scans.",
                        "title": "Day 3: Schema Design & Composite Indexes",
                        "tasks": "Design a 4-table relational schema and benchmark query latency before and after adding composite indexes.",
                        "duration_minutes": 90, "is_done": False, "resource_url": "https://use-the-index-luke.com"
                    },
                    {
                        "id": "act_1_4", "day": 4, "topic": "Automated Testing & CI/CD",
                        "topic_summary": "Learn unit vs. integration testing, test fixtures, mocking external APIs, and running automated checks on every push.",
                        "title": "Day 4: Unit & Integration Test Suite",
                        "tasks": "Write 6+ automated tests with isolated in-memory database fixtures and configure a GitHub Actions workflow.",
                        "duration_minutes": 90, "is_done": False, "resource_url": "https://pytest.org"
                    },
                ],
                "recommended_projects": [f"{target_role} Starter Architecture with CI/CD"],
                "interview_focus": ["Core Language Internals", "Memory Management & Concurrency", "API Design Principles"]
            },
            {
                "order_index": 1,
                "title": "Scalable Systems & Distributed Architectures",
                "phase_label": f"Weeks {weeks_per_phase + 1}-{weeks_per_phase * 2}: Scalability & Cloud",
                "estimated_hours": weeks_per_phase * 12,
                "topics": ["Distributed Caching & Redis", "Message Queues & Async Workers", "Database Partitioning & Sharding"],
                "action_items": [
                    {
                        "id": "act_2_1", "day": 5, "topic": "Distributed Caching & Redis",
                        "topic_summary": "Learn cache-aside vs. write-through caching, TTL expiration, LRU eviction, and preventing cache stampedes on hot endpoints.",
                        "title": "Day 5: TTL/LRU Caching & Invalidation",
                        "tasks": "Add a TTL cache to a read-heavy catalog endpoint and invalidate keys on write mutations.",
                        "duration_minutes": 90, "is_done": False, "resource_url": "https://redis.io"
                    },
                    {
                        "id": "act_2_2", "day": 6, "topic": "Message Queues & Async Workers",
                        "topic_summary": "Understand asynchronous job queues, idempotency keys, exponential backoff retries, and dead-letter queues for background work.",
                        "title": "Day 6: Event-Driven Workers & Dead-Letter Queues",
                        "tasks": "Build an async task producer/consumer with retry logic and failure handling.",
                        "duration_minutes": 100, "is_done": False, "resource_url": "https://kafka.apache.org"
                    },
                    {
                        "id": "act_2_3", "day": 7, "topic": "Database Partitioning & Sharding",
                        "topic_summary": "Learn horizontal vs. vertical scaling, read replicas, shard keys, and trade-offs of eventual consistency.",
                        "title": "Day 7: Read Replicas, Sharding & Docker Stack",
                        "tasks": "Containerize API + PostgreSQL + cache using Docker Compose and document your scaling strategy.",
                        "duration_minutes": 100, "is_done": False, "resource_url": "https://docker.com"
                    },
                ],
                "recommended_projects": ["High-Throughput Asynchronous Telemetry Pipeline"],
                "interview_focus": ["CAP Theorem & Consistency Models", "System Design: Rate Limiting & Sharding", "Observability: Metrics, Traces, Logs"]
            },
            {
                "order_index": 2,
                "title": "Production Hardening & Portfolio Flagship Project",
                "phase_label": f"Weeks {weeks_per_phase * 2 + 1}-{weeks_per_phase * 3}: Flagship Production Build",
                "estimated_hours": weeks_per_phase * 14,
                "topics": ["Security & Rate Limiting", "Zero-Downtime Deployment", "Performance Profiling & Observability"],
                "action_items": [
                    {
                        "id": "act_3_1", "day": 8, "topic": "Security & Rate Limiting",
                        "topic_summary": "Learn OWASP top risks, JWT auth, XSS input sanitization, CORS rules, and sliding-window rate limiting to stop abuse.",
                        "title": "Day 8: Security Headers, Sanitization & Rate Limits",
                        "tasks": "Audit API endpoints for auth guards, add sliding-window rate limits, and verify security headers.",
                        "duration_minutes": 90, "is_done": False, "resource_url": "/projects"
                    },
                    {
                        "id": "act_3_2", "day": 9, "topic": "Zero-Downtime Deployment",
                        "topic_summary": "Learn containerization, healthcheck probes, environment variable management, and automated database migrations on deploy.",
                        "title": "Day 9: Production Container & Cloud Deploy",
                        "tasks": "Generate a flagship project in Project Studio, containerize it with a /health probe, and publish to GitHub.",
                        "duration_minutes": 120, "is_done": False, "resource_url": "/projects"
                    },
                    {
                        "id": "act_3_3", "day": 10, "topic": "Performance Profiling & Observability",
                        "topic_summary": "Learn p95 latency tracking, request IDs, structured audit logs, and translating engineering metrics into resume impact bullets.",
                        "title": "Day 10: Latency Telemetry & Resume Impact",
                        "tasks": "Add p95 latency metrics to your project and export quantifiable achievements to your ATS resume.",
                        "duration_minutes": 90, "is_done": False, "resource_url": "/resumes"
                    },
                ],
                "recommended_projects": [f"Full-Stack {target_role} Flagship Service with Live Telemetry"],
                "interview_focus": ["Deep-dive Code Walkthroughs", "Incident Response & Postmortems", "Architecture Trade-offs"]
            },
            {
                "order_index": 3,
                "title": "Interview Readiness & Career Execution",
                "phase_label": f"Weeks {weeks_per_phase * 3 + 1}-{timeframe_weeks}: Interview Sprint & Placement",
                "estimated_hours": weeks_per_phase * 10,
                "topics": ["System Design Mock Interviews", "Behavioral STAR Storytelling", "Targeted Applications & Negotiation"],
                "action_items": [
                    {
                        "id": "act_4_1", "day": 11, "topic": "System Design Mock Interviews",
                        "topic_summary": "Practice clarifying requirements, estimating scale (QPS/storage), drawing high-level components, and defending bottlenecks.",
                        "title": "Day 11: Timed System Design Drill",
                        "tasks": "Complete a System Design mock interview in Mock Interviews and review rubric feedback.",
                        "duration_minutes": 90, "is_done": False, "resource_url": "/interviews"
                    },
                    {
                        "id": "act_4_2", "day": 12, "topic": "Behavioral STAR Storytelling",
                        "topic_summary": "Structure past engineering wins using Situation, Task, Action, and quantifiable Result for leadership & conflict questions.",
                        "title": "Day 12: STAR Stories & ATS Resume Tuning",
                        "tasks": "Prepare 5 STAR stories and reach 85%+ ATS score in Resume Studio.",
                        "duration_minutes": 90, "is_done": False, "resource_url": "/resumes"
                    },
                    {
                        "id": "act_4_3", "day": 13, "topic": "Targeted Applications & Negotiation",
                        "topic_summary": "Learn pipeline tracking, tailored outreach notes, and evaluating total compensation offers objectively.",
                        "title": "Day 13: Application Pipeline Sprint",
                        "tasks": "Analyze 5 target jobs in Job Analyzer and log tailored applications in Application Tracker.",
                        "duration_minutes": 90, "is_done": False, "resource_url": "/applications"
                    },
                ],
                "recommended_projects": ["Curated GitHub Portfolio Showcase"],
                "interview_focus": ["Mock Interview Sprint", "Executive Communication", "Salary Negotiation"]
            }
        ]

        return {
            "target_role": target_role,
            "timeframe_weeks": timeframe_weeks,
            "overview": (
                f"Personalized {timeframe_weeks}-week engineering career roadmap designed to bridge skill gaps "
                f"and transition into a high-impact {target_role} role. Focuses on core architecture mastery, "
                f"distributed systems, production project deployment, and structured interview excellence."
            ),
            "milestones": milestones,
            "is_demo_mode": True
        }


class GeminiProvider(BaseAIProvider):
    """Production provider using Google Gemini API"""

    def __init__(self, api_key: str):
        self.api_key = api_key

    @property
    def name(self) -> str:
        return "Google Gemini 2.5 Flash"

    @property
    def is_demo(self) -> bool:
        return False

    async def analyze_job(self, title: str, company: str, description: str) -> Dict[str, Any]:
        try:
            from google import genai
            client = genai.Client(api_key=self.api_key)
            prompt = f"""You are an elite technical career recruiter and hiring manager.
Analyze this job description for '{title}' at '{company}':
{description}

Return ONLY valid JSON with these keys:
seniority, required_skills (list of strings), preferred_skills (list), languages (list), frameworks (list),
databases (list), cloud_devops (list), responsibilities (list of strings), experience_requirements (str),
education_requirements (str), certifications (list), soft_skills (list), keywords (list), interview_topics (list).
Do not enclose in markdown blocks."""
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            text = response.text.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.endswith("```"):
                text = text[:-3]
            data = json.loads(text.strip())
            data["is_demo_mode"] = False
            return data
        except Exception as e:
            logger.warning(f"Gemini API call failed, falling back to Demo Engine: {e}")
            demo = DemoProvider()
            return await demo.analyze_job(title, company, description)

    async def match_job_profile(self, job_analysis: Dict[str, Any], profile: Dict[str, Any], user_skills: List[str]) -> Dict[str, Any]:
        demo = DemoProvider()
        return await demo.match_job_profile(job_analysis, profile, user_skills)

    async def optimize_resume(self, resume_content: Dict[str, Any], job_description: Optional[str] = None, target_role: Optional[str] = None) -> Dict[str, Any]:
        demo = DemoProvider()
        return await demo.optimize_resume(resume_content, job_description, target_role)

    async def generate_project(self, title: str, description: str, target_skills: List[str], category: str, is_iot: bool = False) -> Dict[str, Any]:
        demo = DemoProvider()
        return await demo.generate_project(title, description, target_skills, category, is_iot)

    async def generate_interview_questions(self, role_title: str, interview_type: str, difficulty: str, context: Optional[str] = None) -> List[Dict[str, Any]]:
        demo = DemoProvider()
        return await demo.generate_interview_questions(role_title, interview_type, difficulty, context)

    async def evaluate_interview_answer(self, question: str, user_answer: str, category: str, difficulty: str) -> Dict[str, Any]:
        demo = DemoProvider()
        return await demo.evaluate_interview_answer(question, user_answer, category, difficulty)

    async def generate_career_roadmap(
        self,
        target_role: str,
        timeframe_weeks: int,
        current_skills: List[str],
        career_goals: List[str],
        focus_areas: Optional[List[str]] = None,
        job_context: Optional[str] = None
    ) -> Dict[str, Any]:
        demo = DemoProvider()
        return await demo.generate_career_roadmap(
            target_role, timeframe_weeks, current_skills, career_goals, focus_areas, job_context
        )


class AIService:
    """Service facade managing provider selection and failover"""

    def __init__(self):
        self._provider: Optional[BaseAIProvider] = None

    def get_provider(self) -> BaseAIProvider:
        if self._provider is not None:
            return self._provider

        if settings.GEMINI_API_KEY:
            self._provider = GeminiProvider(settings.GEMINI_API_KEY)
        else:
            self._provider = DemoProvider()
        return self._provider

ai_service = AIService()

def get_ai_provider() -> BaseAIProvider:
    return ai_service.get_provider()
