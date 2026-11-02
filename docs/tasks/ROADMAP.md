# Project Roadmap: E-Commerce Architecture Comparison

This roadmap outlines the complete development lifecycle for comparing Monolithic and Microservice architectures within the e-commerce domain, based on the shared domain entity model:
- **Auth / User**: `User`
- **Catalog**: `Category`, `Product` (with JSONB attributes)
- **Order / Cart**: `Cart`, `CartItem`, `Order`, `OrderItem`
- **Payment**: `Payment` (transaction lifecycle)

---

## Phase 1: Monolithic Architecture (Django + Django REST Framework)

- [ ] **[EPIC-01: Authentication & User Management](epics/EPIC-01-auth-and-users.md)** *(Planned / In Progress)*
  - Dual authentication (Web HttpOnly Cookies vs Mobile Bearer Tokens), token rotation with database blacklist, unified registration, profile endpoint, OpenAPI schema synchronization.
- [ ] **EPIC-02: Product Catalog & Category Management** *(Planned)*
  - Category hierarchy, Product CRUD, JSONB dynamic attributes, stock inventory tracking, filtering, sorting, and pagination.
- [ ] **EPIC-03: Shopping Cart Management** *(Planned)*
  - User cart lifecycle, adding/updating/removing `CartItem` entries, stock availability checks, atomic quantity adjustments.
- [ ] **EPIC-04: Order Processing & Checkout Lifecycle** *(Planned)*
  - Checkout from cart, Order creation, `OrderItem` snapshot with locked price, order status state machine (Pending, Paid, Shipped, Cancelled).
- [ ] **EPIC-05: Payment Integration & Processing** *(Planned)*
  - Payment records, transaction simulation / mock provider integration, idempotency, order status synchronization upon successful payment.
- [ ] **EPIC-06: Monolith Containerization & Realistic Data Seeding** *(Planned)*
  - Docker Compose setup (PostgreSQL + Django/Gunicorn), database migrations, seeding realistic e-commerce datasets (10k+ products, categories, users) for benchmark readiness.

---

## Phase 2: Microservices Architecture (FastAPI + AsyncIO)

- [ ] **EPIC-07: Microservices Infrastructure & Shared Contracts** *(Planned)*
  - Docker Compose / Kubernetes local cluster, API Gateway routing, shared OpenAPI validation against existing contracts.
- [ ] **EPIC-08: Auth Microservice** *(Planned)*
  - Isolated User database, JWT token issuance matching Monolith contracts.
- [ ] **EPIC-09: Catalog Microservice** *(Planned)*
  - High-performance asynchronous read/write endpoints for Categories and Products.
- [ ] **EPIC-10: Cart & Order Microservice** *(Planned)*
  - Independent database per service pattern, distributed state management.
- [ ] **EPIC-11: Payment Microservice & Event-Driven Communication** *(Planned)*
  - Asynchronous event bus (Redis Streams / RabbitMQ) for inter-service communication (`OrderPlaced`, `PaymentProcessed`, `StockDeducted`).

---

## Phase 3: Benchmarking & Comparative Evaluation

- [ ] **EPIC-12: Automated Load Testing Scenarios** *(Planned)*
  - Load testing scripts (k6 or Locust) simulating realistic user journeys: browsing catalog, cart updates, concurrent checkout spikes.
- [ ] **EPIC-13: Comprehensive Architectural Metrics & Analysis** *(Planned)*
  - Comparative analysis of Latency (p50, p95, p99), Throughput (RPS), Resource Consumption (CPU/RAM per RPS), and Developer Experience / Maintenance Complexity Report.
