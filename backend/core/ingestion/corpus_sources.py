"""
core/ingestion/corpus_sources.py

Phase 3 — Corpus Sourcing

Defines the knowledge corpus for the RAG pipeline. Contains curated content
from the AWS Well-Architected Framework (all six pillars) and open-source
system design pattern catalogs.

Each corpus document carries structured metadata so downstream stages
(chunking, embedding, retrieval) can trace provenance back to the source.

Design decisions:
  - Content is embedded directly rather than fetched at runtime to ensure
    deterministic, offline-capable builds and avoid network dependencies.
  - Documents are broken into pillar/topic-level granularity — the chunker
    will further subdivide for optimal retrieval.
  - The CorpusSource enum enables filtering by origin during retrieval.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class CorpusSource(StrEnum):
    """Origin of a corpus document."""

    AWS_WELL_ARCHITECTED = "aws_well_architected"
    SYSTEM_DESIGN_PATTERNS = "system_design_patterns"


# ---------------------------------------------------------------------------
# Corpus Document Model
# ---------------------------------------------------------------------------


class CorpusDocument(BaseModel):
    """
    A single document in the knowledge corpus.

    Represents a logically coherent section of engineering documentation.
    The chunker will subdivide this further, but each chunk retains
    the parent document's metadata.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    source: CorpusSource = Field(
        ...,
        description="Which corpus this document belongs to.",
    )
    title: str = Field(
        ...,
        min_length=1,
        max_length=256,
        description="Document title (e.g., 'AWS WAF — Reliability Pillar').",
    )
    section: str = Field(
        ...,
        min_length=1,
        max_length=256,
        description="Section or chapter within the document.",
    )
    content: str = Field(
        ...,
        min_length=10,
        description="The full text content of this document section.",
    )
    tags: list[str] = Field(
        default_factory=list,
        description="Topical tags for metadata-based filtering.",
    )


# ---------------------------------------------------------------------------
# AWS Well-Architected Framework Corpus
# ---------------------------------------------------------------------------


def get_aws_well_architected_corpus() -> list[CorpusDocument]:
    """
    Return curated content from the AWS Well-Architected Framework.

    Covers all six pillars with actionable engineering guidance that the
    debater agents can reference during argumentation.
    """
    return [
        # ===================================================================
        # PILLAR 1: OPERATIONAL EXCELLENCE
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Operational Excellence Pillar",
            section="Design Principles",
            content=(
                "The Operational Excellence pillar includes the ability to support development "
                "and run workloads effectively, gain insight into their operations, and to "
                "continuously improve supporting processes and procedures to deliver business "
                "value. Key design principles include: Perform operations as code — define your "
                "entire workload (applications, infrastructure) as code and update it with code. "
                "Implement your operations procedures as code and automate their execution by "
                "triggering them in response to events. Make frequent, small, reversible changes "
                "— design workloads to allow components to be updated regularly. Make changes in "
                "small increments that can be reversed if they fail. Refine operations procedures "
                "frequently — as you use operations procedures, look for opportunities to improve "
                "them. As you evolve your workload, evolve your procedures appropriately. Set up "
                "regular game days to review and validate that all procedures are effective and "
                "that teams are familiar with them. Anticipate failure — perform pre-mortem "
                "exercises to identify potential sources of failure so that they can be removed "
                "or mitigated. Test your failure scenarios and validate your understanding of "
                "their impact. Test your response procedures to ensure that they are effective. "
                "Learn from all operational failures — drive improvement through lessons learned "
                "from all operational events and failures."
            ),
            tags=["operational_excellence", "automation", "devops", "observability"],
        ),
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Operational Excellence Pillar",
            section="Observability and Monitoring",
            content=(
                "Implement observability practices to gain actionable insights into your "
                "workloads. Use a combination of logs, metrics, and traces to understand "
                "system behavior. CloudWatch Logs enable centralized log aggregation and "
                "analysis. CloudWatch Metrics provide time-series data for performance "
                "tracking. AWS X-Ray provides distributed tracing to trace request flows "
                "across microservices. Implement structured logging with correlation IDs "
                "to enable end-to-end request tracing. Use anomaly detection on metrics "
                "to proactively identify issues before they impact users. Create dashboards "
                "that provide real-time visibility into operational health. Define and track "
                "Service Level Objectives (SLOs) and Service Level Indicators (SLIs) to "
                "measure service reliability. Implement automated alerting with appropriate "
                "thresholds to reduce noise and alert fatigue. Use runbooks and playbooks "
                "to standardize incident response procedures."
            ),
            tags=["observability", "monitoring", "logging", "tracing", "slo"],
        ),
        # ===================================================================
        # PILLAR 2: SECURITY
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Security Pillar",
            section="Design Principles",
            content=(
                "The Security pillar encompasses the ability to protect data, systems, and "
                "assets to take advantage of cloud technologies to improve your security. "
                "Key design principles: Implement a strong identity foundation — implement "
                "the principle of least privilege and enforce separation of duties with "
                "appropriate authorization for each interaction with your AWS resources. "
                "Centralize identity management and aim to eliminate reliance on long-term "
                "static credentials. Enable traceability — monitor, alert, and audit actions "
                "and changes to your environment in real time. Integrate log and metric "
                "collection with systems to automatically investigate and take action. "
                "Apply security at all layers — apply a defense-in-depth approach with "
                "multiple security controls at every layer (edge of network, VPC, load "
                "balancing, every instance and compute service, operating system, application, "
                "and code). Automate security best practices — automated software-based "
                "security mechanisms improve your ability to securely scale more rapidly and "
                "cost-effectively. Protect data in transit and at rest — classify your data "
                "into sensitivity levels and use mechanisms such as encryption, tokenization, "
                "and access control where appropriate. Keep people away from data — use "
                "mechanisms and tools to reduce or eliminate the need for direct access to data."
            ),
            tags=["security", "iam", "encryption", "zero_trust", "defense_in_depth"],
        ),
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Security Pillar",
            section="Zero Trust Architecture",
            content=(
                "Zero Trust is a security model based on the principle of maintaining strict "
                "access controls and not trusting anyone by default, even those already inside "
                "the network perimeter. Every request must be verified, authenticated, and "
                "authorized. Implement micro-segmentation to create granular security zones "
                "within your network. Use mutual TLS (mTLS) for service-to-service communication "
                "to ensure both client and server identities are verified. Implement short-lived, "
                "dynamically generated credentials rather than static secrets. Use service mesh "
                "technologies like Istio or Envoy to enforce security policies at the network "
                "layer. Deploy Web Application Firewalls (WAF) to protect against common web "
                "exploits. Implement API Gateway authentication and rate limiting to protect "
                "backend services. Use AWS PrivateLink to keep traffic within the AWS network "
                "and avoid exposure to the public internet. Encrypt all data in transit using "
                "TLS 1.2 or later. Implement certificate pinning for critical service-to-service "
                "connections. Regularly rotate encryption keys and certificates. Use hardware "
                "security modules (HSMs) for managing cryptographic keys in high-security "
                "environments."
            ),
            tags=["zero_trust", "mtls", "encryption", "service_mesh", "micro_segmentation"],
        ),
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Security Pillar",
            section="Data Protection",
            content=(
                "Data protection involves implementing controls to protect data at rest and in "
                "transit. Classify data based on sensitivity levels — public, internal, "
                "confidential, restricted. Use AWS Key Management Service (KMS) for encryption "
                "key management. Enable server-side encryption (SSE) for all S3 buckets, EBS "
                "volumes, and RDS instances. Use envelope encryption for application-level "
                "encryption of sensitive fields. Implement column-level encryption for databases "
                "containing PII. Use AWS Secrets Manager or HashiCorp Vault for secrets "
                "management — never store secrets in code, config files, or environment variables "
                "in plain text. Implement data loss prevention (DLP) scanning for outbound data. "
                "Enable versioning and MFA Delete on S3 buckets containing critical data. Use "
                "AWS Backup for automated, policy-driven backup schedules. Implement cross-region "
                "replication for disaster recovery of critical datasets. Define and enforce data "
                "retention policies aligned with compliance requirements (GDPR, HIPAA, SOC 2). "
                "Use VPC endpoints to keep data traffic within the AWS network."
            ),
            tags=["data_protection", "encryption", "kms", "secrets_management", "compliance"],
        ),
        # ===================================================================
        # PILLAR 3: RELIABILITY
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Reliability Pillar",
            section="Design Principles",
            content=(
                "The Reliability pillar encompasses the ability of a workload to perform its "
                "intended function correctly and consistently. Key principles: Automatically "
                "recover from failure — by monitoring a workload for key performance indicators "
                "(KPIs), you can trigger automation when a threshold is breached. This allows "
                "for automatic notification and tracking of failures, and for automated recovery "
                "processes that work around or repair the failure. Test recovery procedures — "
                "in an on-premises environment, testing is often conducted to prove the workload "
                "works in a particular scenario. Testing is not typically used to validate "
                "recovery strategies. In the cloud, you can test how your workload fails. Scale "
                "horizontally to increase aggregate workload availability — replace one large "
                "resource with multiple small resources to reduce the impact of a single failure "
                "on the overall workload. Distribute requests across multiple, smaller resources "
                "to ensure that they don't share a common point of failure. Stop guessing "
                "capacity — monitor demand and workload utilization, and automate the addition "
                "or removal of resources to maintain the optimal level. Manage change in "
                "automation — changes to your infrastructure should be made using automation."
            ),
            tags=["reliability", "high_availability", "fault_tolerance", "auto_scaling"],
        ),
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Reliability Pillar",
            section="Failure Management and Circuit Breakers",
            content=(
                "Design your workload to withstand component failures. Implement circuit breaker "
                "patterns to prevent cascading failures across distributed services. A circuit "
                "breaker monitors for failures and, when the failure rate exceeds a threshold, "
                "trips to an open state that prevents further calls to the failing service. After "
                "a timeout period, the circuit breaker enters a half-open state, allowing a "
                "limited number of test requests to determine if the underlying problem has been "
                "resolved. Use retry with exponential backoff and jitter for transient failures. "
                "Implement bulkhead isolation to limit the blast radius of failures — partition "
                "resources so that a failure in one partition does not cascade to others. Deploy "
                "health checks at multiple levels: shallow (TCP/HTTP), deep (database "
                "connectivity), and dependency checks. Implement graceful degradation strategies: "
                "when a dependent service fails, serve cached or default responses rather than "
                "returning errors. Use dead letter queues (DLQs) for message processing failures "
                "to prevent message loss and enable later reprocessing. Implement idempotent "
                "operations to safely handle retries without side effects."
            ),
            tags=[
                "circuit_breaker",
                "fault_tolerance",
                "bulkhead",
                "retry",
                "graceful_degradation",
            ],
        ),
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Reliability Pillar",
            section="Disaster Recovery Strategies",
            content=(
                "Implement disaster recovery (DR) strategies based on your Recovery Time "
                "Objective (RTO) and Recovery Point Objective (RPO). DR strategies ranked by "
                "cost and recovery speed: Backup and Restore (RPO: hours, RTO: 24h+) — lowest "
                "cost, highest recovery time; suitable for non-critical workloads. Pilot Light "
                "(RPO: minutes, RTO: tens of minutes) — core infrastructure is always running "
                "but at minimal capacity; can be scaled up when needed. Warm Standby (RPO: "
                "seconds, RTO: minutes) — a scaled-down but fully functional copy of the "
                "production environment runs in a secondary region. Multi-Site Active/Active "
                "(RPO: near-zero, RTO: near-zero) — full production capacity in multiple "
                "regions with traffic routed via DNS or global load balancers. Use Route 53 "
                "health checks with failover routing for automatic DNS-level failover. "
                "Implement cross-region database replication using Aurora Global Database or "
                "DynamoDB Global Tables. Test DR procedures regularly through game days and "
                "chaos engineering experiments."
            ),
            tags=["disaster_recovery", "rto", "rpo", "multi_region", "high_availability"],
        ),
        # ===================================================================
        # PILLAR 4: PERFORMANCE EFFICIENCY
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Performance Efficiency Pillar",
            section="Design Principles",
            content=(
                "The Performance Efficiency pillar includes the ability to use computing "
                "resources efficiently to meet system requirements, and to maintain that "
                "efficiency as demand changes and technologies evolve. Key principles: "
                "Democratize advanced technologies — make advanced technology implementation "
                "easier for your team by delegating complex tasks to your cloud vendor. Go "
                "global in minutes — deploy your workload in multiple AWS Regions around the "
                "world with just a few clicks, providing lower latency and a better experience "
                "for your customers at minimal cost. Use serverless architectures — serverless "
                "architectures remove the need for you to run and maintain physical servers. "
                "Experiment more often — with virtual and automatable resources, you can quickly "
                "carry out comparative testing using different types of instances, storage, or "
                "configurations. Use mechanical sympathy — understand how cloud services are "
                "consumed and always use the technology approach that aligns best to your "
                "workload goals."
            ),
            tags=["performance", "serverless", "latency", "caching", "compute_optimization"],
        ),
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Performance Efficiency Pillar",
            section="Caching Strategies",
            content=(
                "Implement caching at multiple layers to reduce latency and decrease load on "
                "backend services. Client-side caching: use HTTP cache headers (Cache-Control, "
                "ETag) to cache responses in browsers and CDN edge locations. CDN caching: use "
                "Amazon CloudFront to cache static assets and API responses at edge locations "
                "globally, reducing origin server load by 60-80%. Application-level caching: "
                "use Amazon ElastiCache (Redis or Memcached) to cache frequently accessed data, "
                "session state, and computed results. Redis supports complex data structures "
                "(sorted sets, hashes, streams) and persistence; Memcached is simpler but "
                "supports multi-threaded architectures. Database query caching: enable query "
                "result caching in your database engine. Use read replicas to offload read "
                "traffic from the primary database. Implement cache-aside (lazy loading) "
                "pattern: read from cache first, on miss fetch from database and populate cache. "
                "Use write-through caching for data that must be immediately consistent. Set "
                "appropriate TTLs (Time-To-Live) based on data volatility — short TTLs for "
                "frequently changing data, longer for static reference data. Implement cache "
                "invalidation strategies to prevent stale data."
            ),
            tags=["caching", "redis", "cdn", "elasticache", "performance"],
        ),
        # ===================================================================
        # PILLAR 5: COST OPTIMIZATION
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Cost Optimization Pillar",
            section="Design Principles",
            content=(
                "The Cost Optimization pillar includes the ability to run systems to deliver "
                "business value at the lowest price point. Key principles: Implement cloud "
                "financial management — dedicate time and resources to build capability in cloud "
                "financial management and cost optimization. Adopt a consumption model — pay "
                "only for the computing resources that you consume. Use detailed monitoring to "
                "understand the cost of services, and attribute spending to specific teams or "
                "projects. Measure overall efficiency — measure the business output of the "
                "workload and the costs associated with delivering it. Use this measure to know "
                "the gains you make from increasing output and reducing costs. Stop spending "
                "money on undifferentiated heavy lifting — AWS does the heavy lifting of data "
                "center operations like racking, stacking, and powering servers. Analyze and "
                "attribute expenditure — the cloud makes it easier to accurately identify the "
                "usage and cost of systems. This allows transparent attribution of IT costs to "
                "individual workload owners, which helps measure return on investment (ROI)."
            ),
            tags=["cost_optimization", "finops", "pricing", "consumption_model"],
        ),
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Cost Optimization Pillar",
            section="Right-Sizing and Pricing Models",
            content=(
                "Right-sizing is the process of matching instance types and sizes to your "
                "workload performance and capacity requirements at the lowest possible cost. "
                "Use AWS Compute Optimizer to analyze historical utilization and recommend "
                "optimal instance types. Pricing models ranked by savings potential: On-Demand "
                "— full price, no commitment, maximum flexibility; use for unpredictable "
                "workloads. Savings Plans — commit to consistent usage ($/hr) for 1 or 3 years; "
                "save up to 72% vs On-Demand. Reserved Instances — commit to specific instance "
                "types for 1 or 3 years; save up to 75%. Spot Instances — bid on spare EC2 "
                "capacity; save up to 90% but instances can be terminated with 2 minutes notice; "
                "ideal for batch processing, CI/CD, and fault-tolerant workloads. Use Auto "
                "Scaling Groups with target tracking policies to automatically scale capacity "
                "based on demand. Implement scheduled scaling for predictable traffic patterns. "
                "Use serverless services (Lambda, Fargate, Aurora Serverless) to eliminate idle "
                "compute costs entirely — pay per invocation or per-second of actual usage. "
                "Consider Graviton (ARM-based) instances for 20-40% better price-performance "
                "for compatible workloads."
            ),
            tags=["right_sizing", "spot_instances", "reserved_instances", "auto_scaling", "cost"],
        ),
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Cost Optimization Pillar",
            section="Cost-Aware Architectures",
            content=(
                "Design architectures with cost efficiency as a first-class concern. Use managed "
                "services to reduce operational overhead — RDS instead of self-managed databases, "
                "SQS/SNS instead of self-hosted message brokers, API Gateway instead of custom "
                "reverse proxies. Evaluate serverless-first: Lambda for event-driven compute, "
                "DynamoDB for key-value workloads, S3 for storage, Step Functions for "
                "orchestration. For containerized workloads, compare ECS/Fargate costs against "
                "EKS/EC2 — Fargate eliminates cluster management but has higher per-vCPU costs. "
                "Implement data lifecycle policies: use S3 Intelligent-Tiering or lifecycle "
                "rules to automatically move infrequently accessed data to cheaper storage "
                "classes (S3 IA, Glacier, Glacier Deep Archive). Use CloudWatch cost anomaly "
                "detection to alert on unexpected spending spikes. Implement tagging strategies "
                "for cost allocation — tag all resources with environment, team, and project "
                "identifiers. Decompose monoliths into microservices to enable independent "
                "scaling — scale only the hot path instead of the entire application."
            ),
            tags=["serverless", "managed_services", "microservices", "cost", "data_lifecycle"],
        ),
        # ===================================================================
        # PILLAR 6: SUSTAINABILITY
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.AWS_WELL_ARCHITECTED,
            title="AWS Well-Architected Framework — Sustainability Pillar",
            section="Design Principles",
            content=(
                "The Sustainability pillar focuses on minimizing the environmental impacts of "
                "running cloud workloads. Key principles: Understand your impact — measure the "
                "impact of your cloud workload and model future impact. Region selection — "
                "choose AWS Regions based on both business requirements and sustainability goals; "
                "some regions run on more renewable energy. User behavior patterns — understand "
                "how users consume your services and optimize for actual usage patterns rather "
                "than peak capacity. Software and architecture patterns — implement patterns "
                "that minimize resource usage: asynchronous processing, queue-based load "
                "leveling, and batch processing to smooth demand curves. Data patterns — "
                "implement data classification and lifecycle policies to minimize storage of "
                "unnecessary data. Hardware patterns — use the most efficient hardware for your "
                "workload; Graviton instances offer better energy efficiency per compute unit. "
                "Reduce downstream impact by minimizing data transferred to clients — compress "
                "responses, use efficient serialization formats (Protocol Buffers, MessagePack), "
                "implement pagination and field filtering on APIs."
            ),
            tags=["sustainability", "green_computing", "efficiency", "graviton"],
        ),
    ]


# ---------------------------------------------------------------------------
# System Design Pattern Catalog
# ---------------------------------------------------------------------------


def get_system_design_patterns_corpus() -> list[CorpusDocument]:
    """
    Return curated content from open-source system design pattern catalogs.

    Covers foundational distributed systems patterns that the debater agents
    need to reference when analyzing architectures.
    """
    return [
        # ===================================================================
        # MICROSERVICES PATTERNS
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Microservices",
            section="Service Decomposition",
            content=(
                "Microservice architecture decomposes a monolithic application into a collection "
                "of loosely coupled, independently deployable services. Each service owns its "
                "data and business logic, communicates via well-defined APIs, and can be scaled, "
                "deployed, and maintained independently. Decomposition strategies: Decompose by "
                "business capability — align services with business domains (e.g., Order Service, "
                "Payment Service, Inventory Service). Decompose by subdomain — use Domain-Driven "
                "Design (DDD) to identify bounded contexts. Strangler Fig pattern — incrementally "
                "migrate from monolith to microservices by routing specific functionality to new "
                "services while keeping the monolith for unchanged features. Key considerations: "
                "Service granularity — too fine-grained leads to network overhead and operational "
                "complexity; too coarse loses the benefits of independent deployment. Data "
                "ownership — each service owns its database (Database per Service pattern), "
                "avoiding shared databases that create coupling. Inter-service communication "
                "patterns: synchronous (REST, gRPC) for real-time needs, asynchronous (message "
                "queues, event streaming) for decoupled, resilient communication."
            ),
            tags=["microservices", "decomposition", "ddd", "bounded_context"],
        ),
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Microservices",
            section="API Gateway Pattern",
            content=(
                "The API Gateway pattern provides a single entry point for all client requests "
                "to a microservices architecture. Benefits: Request routing — routes incoming "
                "requests to the appropriate backend microservice based on URL path, headers, "
                "or other criteria. Protocol translation — translates between external protocols "
                "(REST/HTTP) and internal protocols (gRPC, WebSocket, message queues). "
                "Cross-cutting concerns — centralizes authentication, authorization, rate "
                "limiting, request/response transformation, and logging. Response aggregation — "
                "composes responses from multiple microservices into a single response for the "
                "client, reducing round trips. Load balancing — distributes requests across "
                "service instances. Circuit breaking — protects backend services from being "
                "overwhelmed by implementing circuit breaker logic at the gateway level. "
                "Implementations: AWS API Gateway, Kong, Envoy Proxy, NGINX, Traefik. Consider "
                "the Backend for Frontend (BFF) pattern where different API gateways serve "
                "different client types (mobile, web, IoT) with tailored response formats."
            ),
            tags=["api_gateway", "routing", "rate_limiting", "bff"],
        ),
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Microservices",
            section="Service Mesh",
            content=(
                "A service mesh is a dedicated infrastructure layer for handling service-to-"
                "service communication within a microservices architecture. It uses sidecar "
                "proxies deployed alongside each service instance to manage traffic. Core "
                "capabilities: Traffic management — load balancing, traffic splitting (canary "
                "deployments, A/B testing), retries, timeouts, and circuit breaking. Security — "
                "mutual TLS (mTLS) encryption for all service-to-service communication, "
                "certificate management, and fine-grained access control policies. Observability "
                "— automatic collection of metrics (latency, error rates, request volumes), "
                "distributed tracing (Jaeger, Zipkin integration), and access logging without "
                "code changes. Resilience — automatic retries with exponential backoff, circuit "
                "breakers, outlier detection, and fault injection for chaos engineering. "
                "Implementations: Istio (most feature-rich, uses Envoy proxies), Linkerd "
                "(lightweight, focused on simplicity), Consul Connect (HashiCorp, integrates "
                "with service discovery), AWS App Mesh. Trade-offs: adds operational complexity, "
                "increases resource consumption (CPU/memory for sidecar proxies), and introduces "
                "latency (typically 1-3ms per hop)."
            ),
            tags=["service_mesh", "istio", "envoy", "mtls", "sidecar"],
        ),
        # ===================================================================
        # DATA PATTERNS
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Data",
            section="CQRS and Event Sourcing",
            content=(
                "Command Query Responsibility Segregation (CQRS) separates read and write "
                "operations into different models. The write model (command side) handles "
                "creates, updates, and deletes; the read model (query side) is optimized for "
                "reads with denormalized views. Benefits: independent scaling of read and write "
                "workloads, optimized data models for each use case, improved performance. "
                "Event Sourcing stores state changes as an immutable sequence of events rather "
                "than storing current state directly. The current state is derived by replaying "
                "the event log. Benefits: complete audit trail, ability to reconstruct state at "
                "any point in time, natural fit for event-driven architectures. Challenges: "
                "eventual consistency between command and query sides, increased storage "
                "requirements, complexity of event schema evolution. Implementation: use Apache "
                "Kafka or AWS Kinesis as the event store, materialize read views using stream "
                "processing (Kafka Streams, AWS Lambda + DynamoDB Streams). CQRS is ideal for "
                "systems with heavily asymmetric read/write ratios (e.g., 100:1 reads to writes)."
            ),
            tags=["cqrs", "event_sourcing", "kafka", "eventual_consistency"],
        ),
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Data",
            section="Database Patterns",
            content=(
                "Choosing the right database pattern is critical for system performance and "
                "scalability. Relational databases (PostgreSQL, MySQL, Aurora) — best for "
                "structured data with complex relationships, ACID transactions, and strong "
                "consistency requirements. Use read replicas for read scaling. NoSQL databases: "
                "Document stores (MongoDB, DynamoDB) — flexible schema, good for hierarchical "
                "data and high write throughput. Key-value stores (Redis, Memcached) — "
                "sub-millisecond latency for simple lookups, caching, and session storage. "
                "Wide-column stores (Cassandra, ScyllaDB) — massive write throughput, linear "
                "horizontal scaling, tunable consistency. Graph databases (Neo4j, Amazon Neptune) "
                "— optimal for highly connected data with complex traversal queries (social "
                "networks, recommendation engines, fraud detection). Sharding strategies: "
                "hash-based sharding distributes data evenly but makes range queries difficult; "
                "range-based sharding supports range queries but risks hotspots. Use consistent "
                "hashing to minimize data movement during resharding. The CAP theorem states "
                "that in a distributed system, you can only guarantee two of three: Consistency, "
                "Availability, Partition tolerance. Most systems choose AP (available + partition "
                "tolerant) with eventual consistency."
            ),
            tags=["database", "sql", "nosql", "sharding", "cap_theorem"],
        ),
        # ===================================================================
        # RESILIENCE PATTERNS
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Resilience",
            section="Circuit Breaker Pattern",
            content=(
                "The Circuit Breaker pattern prevents an application from repeatedly trying to "
                "execute an operation that is likely to fail. It wraps calls to external "
                "services in a circuit breaker object that monitors for failures. Three states: "
                "Closed (normal operation) — requests pass through; failures are counted. When "
                "the failure threshold is reached, the breaker trips to Open. Open (fail-fast) — "
                "all requests immediately fail without attempting the call; a timer runs. When "
                "the timer expires, the breaker moves to Half-Open. Half-Open (testing) — a "
                "limited number of requests are allowed through. If they succeed, the breaker "
                "returns to Closed. If they fail, it returns to Open. Configuration parameters: "
                "failure threshold (e.g., 5 failures in 60 seconds), recovery timeout (e.g., "
                "30 seconds), half-open request limit (e.g., 3 test requests). Implementation "
                "considerations: use per-service circuit breakers to isolate failures. Combine "
                "with retry logic (retry inside the closed state, not across states). Expose "
                "circuit breaker state via health endpoints for observability. Use libraries "
                "like resilience4j (Java), Polly (.NET), or tenacity (Python). In service mesh "
                "architectures, circuit breakers can be configured at the proxy level (Envoy, "
                "Istio) without application code changes."
            ),
            tags=["circuit_breaker", "resilience", "fault_tolerance", "envoy", "istio"],
        ),
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Resilience",
            section="Bulkhead and Rate Limiting",
            content=(
                "The Bulkhead pattern isolates elements of an application into pools so that "
                "if one fails, the others will continue to function. Named after ship bulkheads "
                "that prevent a hull breach from flooding the entire vessel. Implementation: "
                "Thread pool isolation — assign each downstream dependency its own thread pool "
                "with a fixed maximum. If service A's pool is exhausted, calls to service B "
                "are unaffected. Connection pool isolation — separate database connection pools "
                "per service or per query type. Process isolation — run critical paths in "
                "separate processes or containers. Partition isolation — deploy services in "
                "separate availability zones or failure domains. Rate limiting controls the "
                "number of requests a client can make in a given time period. Algorithms: "
                "Token Bucket — tokens are added at a fixed rate; each request consumes a "
                "token; requests are rejected when the bucket is empty. Sliding Window — "
                "counts requests in a rolling time window; provides smoother rate limiting than "
                "fixed windows. Leaky Bucket — requests are processed at a constant rate; "
                "excess requests are queued (up to a limit) or rejected. Apply rate limits at "
                "multiple levels: per-user, per-API-key, per-IP, and global. Use response "
                "headers (X-RateLimit-Limit, X-RateLimit-Remaining, Retry-After) to communicate "
                "limits to clients."
            ),
            tags=["bulkhead", "rate_limiting", "token_bucket", "resilience", "isolation"],
        ),
        # ===================================================================
        # SCALING PATTERNS
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Scaling",
            section="Horizontal and Vertical Scaling",
            content=(
                "Vertical scaling (scale up) increases the resources (CPU, RAM, storage) of a "
                "single server. Advantages: simplicity — no application changes needed; strong "
                "consistency is maintained. Disadvantages: hardware limits — there is a maximum "
                "instance size; single point of failure; cost scales super-linearly at the high "
                "end. Horizontal scaling (scale out) adds more servers to distribute the load. "
                "Advantages: near-infinite scalability; improved fault tolerance through "
                "redundancy; cost-effective with commodity hardware. Disadvantages: application "
                "must be stateless or use external state management; data consistency becomes "
                "challenging; operational complexity increases. Hybrid approaches: scale "
                "vertically first until limits are reached, then scale horizontally. Use auto-"
                "scaling groups with target tracking policies based on CPU utilization, request "
                "count, or custom metrics. Pre-warming: for predictable spikes (e.g., daily "
                "peaks, marketing campaigns), schedule scaling actions in advance. For databases, "
                "use read replicas for read scaling and sharding for write scaling. Stateless "
                "services are easier to scale horizontally — externalize session state to Redis "
                "or DynamoDB."
            ),
            tags=["scaling", "horizontal", "vertical", "auto_scaling", "stateless"],
        ),
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Scaling",
            section="Load Balancing Strategies",
            content=(
                "Load balancing distributes incoming traffic across multiple backend servers to "
                "ensure no single server is overwhelmed. Layer 4 (Transport) load balancing — "
                "routes traffic based on IP address and TCP port; fastest but no application-"
                "layer awareness. Layer 7 (Application) load balancing — routes based on HTTP "
                "headers, URL paths, cookies, or request content; enables content-based routing, "
                "SSL termination, and header manipulation. Algorithms: Round Robin — distributes "
                "requests sequentially; simple but doesn't account for server capacity. Weighted "
                "Round Robin — assigns weights based on server capacity. Least Connections — "
                "routes to the server with the fewest active connections; best for long-lived "
                "connections. IP Hash — routes based on client IP; ensures session affinity "
                "without cookies. Random with Two Choices — randomly selects two servers and "
                "routes to the one with fewer connections; provides near-optimal distribution "
                "with minimal overhead. Health checks: configure active health checks that "
                "probe server endpoints at regular intervals. Remove unhealthy servers from the "
                "pool automatically. Use connection draining to gracefully handle in-flight "
                "requests during server removal. AWS implementations: Application Load Balancer "
                "(ALB) for Layer 7, Network Load Balancer (NLB) for Layer 4, Global Accelerator "
                "for global traffic distribution."
            ),
            tags=["load_balancing", "alb", "nlb", "round_robin", "health_checks"],
        ),
        # ===================================================================
        # MESSAGING PATTERNS
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Messaging",
            section="Event-Driven Architecture",
            content=(
                "Event-driven architecture (EDA) is a design paradigm in which the flow of the "
                "program is determined by events — significant changes in state. Components "
                "communicate by producing and consuming events rather than making direct API "
                "calls. Core concepts: Event producers generate events when state changes occur. "
                "Event channels (brokers) transport events between producers and consumers. "
                "Event consumers react to events and perform appropriate actions. Patterns: "
                "Event Notification — lightweight events signal that something happened; the "
                "consumer fetches additional data if needed. Event-Carried State Transfer — "
                "events contain all the data the consumer needs, eliminating callback queries. "
                "Benefits: loose coupling between services, improved scalability (consumers can "
                "be scaled independently), natural support for eventual consistency, excellent "
                "audit trail. Challenges: debugging distributed event flows is harder than "
                "tracing synchronous calls; event ordering must be carefully managed; idempotent "
                "consumers are required to handle duplicate delivery. Technologies: Apache Kafka "
                "(high-throughput, persistent, ordered), Amazon SNS/SQS (managed, simple), "
                "RabbitMQ (flexible routing, AMQP), Amazon EventBridge (serverless, schema "
                "registry)."
            ),
            tags=["event_driven", "kafka", "sqs", "sns", "messaging", "pub_sub"],
        ),
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Messaging",
            section="Saga Pattern for Distributed Transactions",
            content=(
                "The Saga pattern manages distributed transactions across multiple microservices "
                "without using two-phase commit (2PC). Instead, a saga is a sequence of local "
                "transactions where each step publishes an event or sends a command to trigger "
                "the next step. If a step fails, compensating transactions are executed to undo "
                "the changes made by preceding steps. Two coordination approaches: Choreography "
                "— each service listens for events and decides what action to take next. Simpler "
                "to implement but harder to trace and debug as the number of services grows. "
                "Orchestration — a central Saga Orchestrator coordinates the steps, telling each "
                "service what to do. Easier to understand and debug but introduces a single "
                "point of coordination. Example: Order Saga — 1) Create Order (Order Service), "
                "2) Reserve Inventory (Inventory Service), 3) Process Payment (Payment Service), "
                "4) Confirm Order. If Payment fails, compensating transactions: Cancel Inventory "
                "Reservation, Cancel Order. Design considerations: ensure all steps are "
                "idempotent; implement timeouts for each step; use dead letter queues for failed "
                "compensations; consider semantic locks to manage concurrent sagas affecting the "
                "same data."
            ),
            tags=["saga", "distributed_transactions", "choreography", "orchestration"],
        ),
        # ===================================================================
        # OBSERVABILITY PATTERNS
        # ===================================================================
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Observability",
            section="The Three Pillars of Observability",
            content=(
                "Observability is the ability to understand the internal state of a system by "
                "examining its external outputs. The three pillars: Logs — timestamped records "
                "of discrete events. Best practices: use structured logging (JSON format) with "
                "consistent fields; include correlation IDs for request tracing; aggregate logs "
                "centrally (ELK Stack, CloudWatch Logs, Datadog). Log levels: DEBUG for "
                "development, INFO for normal operations, WARN for recoverable issues, ERROR "
                "for failures requiring attention. Metrics — numerical measurements collected "
                "at regular intervals. Types: counters (monotonically increasing, e.g., request "
                "count), gauges (point-in-time values, e.g., CPU utilization), histograms "
                "(distributions, e.g., request latency). The RED method for services: Rate "
                "(requests/sec), Errors (error rate), Duration (latency distribution). The USE "
                "method for resources: Utilization, Saturation, Errors. Traces — records of "
                "the path a request takes through a distributed system. A trace consists of "
                "spans, each representing a unit of work. Spans are connected in a directed "
                "acyclic graph (DAG) showing parent-child relationships. Use OpenTelemetry for "
                "vendor-neutral instrumentation."
            ),
            tags=["observability", "logging", "metrics", "tracing", "opentelemetry"],
        ),
        CorpusDocument(
            source=CorpusSource.SYSTEM_DESIGN_PATTERNS,
            title="System Design Patterns — Observability",
            section="Anomaly Detection and Automated Remediation",
            content=(
                "Anomaly detection identifies patterns in data that do not conform to expected "
                "behavior. In distributed systems, anomalies may indicate failures, performance "
                "degradation, or security breaches. Approaches: Statistical methods — z-score, "
                "moving averages, and standard deviation thresholds for time-series metrics. "
                "Machine learning — isolation forests, autoencoders, and LSTM networks for "
                "complex, multi-dimensional anomaly detection. Graph-based detection — model "
                "the system as a graph and detect anomalous subgraph patterns when metrics "
                "deviate from historical norms. Automated remediation takes action without "
                "human intervention when an anomaly is detected. Common remediation actions: "
                "auto-scaling — increase capacity when load exceeds thresholds. Auto-restart — "
                "restart failing containers or instances. Circuit breaking — dynamically inject "
                "circuit breakers (via service mesh rules) to isolate failing services. Traffic "
                "shifting — redirect traffic away from degraded regions or instances. Rollback — "
                "automatically revert to the previous deployment if error rates spike. "
                "Quarantine — isolate the anomalous component and its blast radius using dynamic "
                "network policies. Safety constraints: implement guardrails to prevent automated "
                "systems from making changes that could cause wider outages. Use a deterministic "
                "state machine to bound the actions the automation can take."
            ),
            tags=[
                "anomaly_detection",
                "automated_remediation",
                "circuit_breaker",
                "graph_analysis",
                "quarantine",
            ],
        ),
    ]


# ---------------------------------------------------------------------------
# Aggregation Utility
# ---------------------------------------------------------------------------


def get_all_corpus_documents() -> list[CorpusDocument]:
    """Return the complete knowledge corpus from all sources."""
    return get_aws_well_architected_corpus() + get_system_design_patterns_corpus()
