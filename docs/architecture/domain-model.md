# Domain Model & Cross-Architecture Type Mapping

This document is the **Single Source of Truth** for all database entities, column types, constraints, enums, and relationships shared across the **Django Monolith** (`monolith/`) and the planned **FastAPI Microservices** (`microservices/`).

---

## 1. Bounded Contexts

The e-commerce domain is organized into four bounded contexts:

1. **Auth / User:** `User`
2. **Catalog:** `Category`, `Product`
3. **Order / Cart:** `Cart`, `CartItem`, `Order`, `OrderItem`
4. **Payment:** `Payment`

![Domain ER Diagram & Microservice Boundaries](./assets/domain-er-diagram.png)

> [!NOTE]
> - **Logical Service Boundaries:** The diagram above visually groups the 8 domain tables into the **4 planned microservice bounded contexts** (`Auth / User`, `Catalog`, `Order / Cart`, `Payment`), clarifying service count and table ownership for Phase 2 (`microservices/`).
> - **Type Naming Equivalence:** The column types shown in the screenshot (`bigint`, `varchar`, `text?`, `numeric(10, 2)`, `int`, `jsonb`, `boolean`, `timestamp`) represent diagramming-tool / PostgreSQL types. While their class/type names differ in **Django ORM** (`monolith/`) and **FastAPI / SQLAlchemy + Pydantic** (`microservices/`), they map to the exact same underlying database types and semantics (see **Section 2: Canonical Type Mapping** below).

---

## 2. Canonical Type Mapping (PostgreSQL $\leftrightarrow$ Django $\leftrightarrow$ FastAPI)

To prevent type drift between Django ORM and FastAPI (SQLAlchemy + Pydantic), all schemas must strictly follow this mapping:

| ER Diagram Type | PostgreSQL Type | Django ORM (`monolith/`) | FastAPI / SQLAlchemy + Pydantic (`microservices/`) | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `bigint` (PK) | `BIGINT` (Identity) | `BigAutoField` (`DEFAULT_AUTO_FIELD`) | `BigInteger(primary_key=True)` / `int` | 64-bit auto-incrementing primary key |
| `bigint` (FK / Ref) | `BIGINT` | `ForeignKey` / `OneToOneField` | `BigInteger` (`ForeignKey` intra-service; indexed `BigInteger` cross-service) | See Section 5 for FK vs logical ID rules |
| `varchar` | `VARCHAR(N)` | `CharField(max_length=N)` | `String(N)` / `str` | Bounded strings with explicit `max_length` |
| `varchar?` / `text?` | `VARCHAR(N) NULL` / `TEXT NULL` | `CharField(null=True, blank=True)` / `TextField(null=True, blank=True)` | `String(N, nullable=True)` / `Text(nullable=True)` / `str \| None` | Explicitly use SQL `NULL` (not `""`) for cross-service parity |
| `numeric(10, 2)` | `NUMERIC(10, 2)` | `DecimalField(max_digits=10, decimal_places=2)` | `Numeric(10, 2)` / `Decimal` | Monetary values; serialized cleanly as decimal strings in JSON |
| `int` (`stock`, `quantity`) | `INTEGER` | `PositiveIntegerField` + `CheckConstraint` | `Integer` + `CheckConstraint` / `int` | Non-negative constraints (`stock >= 0`, `quantity >= 1`) |
| `jsonb` | `JSONB` | `JSONField(default=dict, blank=True)` | `postgresql.JSONB` (`server_default="{}"`) / `dict[str, Any]` | Dynamic product specifications |
| `boolean` | `BOOLEAN` | `BooleanField` | `Boolean` / `bool` | Explicit default value required |
| `timestamp` | `TIMESTAMPTZ` | `DateTimeField` (`USE_TZ=True`) | `DateTime(timezone=True)` / `datetime` | Always UTC timezone-aware (ISO-8601 in API responses) |

---

## 3. Entity Specifications & Constraints

### 3.1. Auth / User
#### `User`
| Column | Type | Null | Constraints / Notes |
| :--- | :--- | :--- | :--- |
| `id` | `bigint` | No | Primary key |
| `username` | `varchar(150)` | No | Unique, min 5 chars, ASCII (`a-z`, `A-Z`, `0-9`, `@`, `.`, `+`, `-`, `_`) |
| `email` | `varchar(255)` | No | Unique, `USERNAME_FIELD = "email"` |
| `password` | `varchar(128)` | No | Hashed via `Argon2PasswordHasher` (PBKDF2 fallback) |
| `is_staff` | `boolean` | No | Default `False` |
| `is_active` | `boolean` | No | Default `True` |
| `is_superuser` | `boolean` | No | Default `False` |
| `date_joined` | `timestamp` | No | Default `timezone.now` |
| `last_login` | `timestamp` | Yes | Nullable; updated on login (`UPDATE_LAST_LOGIN = True`) |

### 3.2. Catalog
#### `Category`
| Column | Type | Null | Constraints / Notes |
| :--- | :--- | :--- | :--- |
| `id` | `bigint` | No | Primary key |
| `title` | `varchar(255)` | No | Category display name |
| `created_at` | `timestamp` | No | Auto-set on creation |
| `updated_at` | `timestamp` | No | Auto-updated on save |

#### `Product`
| Column | Type | Null | Constraints / Notes |
| :--- | :--- | :--- | :--- |
| `id` | `bigint` | No | Primary key |
| `category_id` | `bigint` | No | FK $\rightarrow$ `Category.id` |
| `title` | `varchar(255)` | No | Product name |
| `price` | `numeric(10, 2)` | No | `CheckConstraint(price >= 0)` |
| `stock` | `int` | No | `CheckConstraint(stock >= 0)`, default `0` |
| `description` | `text` | Yes | Nullable (`null=True, blank=True`) |
| `attributes` | `jsonb` | No | Default `{}` (`dict`) |
| `created_at` | `timestamp` | No | Auto-set on creation |
| `updated_at` | `timestamp` | No | Auto-updated on save |

### 3.3. Order / Cart
#### `Cart`
| Column | Type | Null | Constraints / Notes |
| :--- | :--- | :--- | :--- |
| `id` | `bigint` | No | Primary key |
| `user_id` | `bigint` | No | Unique `1:1` reference $\rightarrow$ `User.id` |
| `created_at` | `timestamp` | No | Auto-set on creation |
| `updated_at` | `timestamp` | No | Auto-updated on save |

#### `CartItem`
| Column | Type | Null | Constraints / Notes |
| :--- | :--- | :--- | :--- |
| `id` | `bigint` | No | Primary key |
| `cart_id` | `bigint` | No | FK $\rightarrow$ `Cart.id` |
| `product_id` | `bigint` | No | FK / Ref $\rightarrow$ `Product.id` |
| `quantity` | `int` | No | `CheckConstraint(quantity >= 1)` |
| — | — | — | `UniqueConstraint(fields=["cart", "product"])` |

#### `Order`
| Column | Type | Null | Constraints / Notes |
| :--- | :--- | :--- | :--- |
| `id` | `bigint` | No | Primary key |
| `user_id` | `bigint` | No | FK / Ref $\rightarrow$ `User.id` |
| `status` | `varchar(32)` | No | Enum (see Section 4), default `"pending"` |
| `total_price` | `numeric(10, 2)` | No | `CheckConstraint(total_price >= 0)` |
| `created_at` | `timestamp` | No | Auto-set on creation |
| `updated_at` | `timestamp` | No | Auto-updated on save |

#### `OrderItem`
| Column | Type | Null | Constraints / Notes |
| :--- | :--- | :--- | :--- |
| `id` | `bigint` | No | Primary key |
| `order_id` | `bigint` | No | FK $\rightarrow$ `Order.id` |
| `product_id` | `bigint` | No | FK / Ref $\rightarrow$ `Product.id` |
| `quantity` | `int` | No | `CheckConstraint(quantity >= 1)` |
| `price` | `numeric(10, 2)` | No | Immutable snapshot of `Product.price` at checkout time; `>= 0` |

### 3.4. Payment
#### `Payment`
| Column | Type | Null | Constraints / Notes |
| :--- | :--- | :--- | :--- |
| `id` | `bigint` | No | Primary key |
| `order_id` | `bigint` | No | FK / Ref $\rightarrow$ `Order.id` |
| `amount` | `numeric(10, 2)` | No | `CheckConstraint(amount >= 0)` |
| `status` | `varchar(32)` | No | Enum (see Section 4), default `"pending"` |
| `payment_method` | `varchar(32)` | No | Enum (see Section 4) |
| `transaction_id` | `varchar(255)` | Yes | Nullable (`null=True, blank=True`); unique when not null |
| `created_at` | `timestamp` | No | Auto-set on creation |
| `updated_at` | `timestamp` | No | Auto-updated on save |

---

## 4. Canonical Enum Values

All status and method columns use `varchar` backed by application-level enums (`models.TextChoices` in Django, `class ...(str, Enum)` in FastAPI/Pydantic) rather than native PostgreSQL `ENUM` types, avoiding rigid database enum migrations across architectures:

- **`Order.status`:**
  - `pending` (initial state on checkout)
  - `paid`
  - `shipped`
  - `delivered`
  - `cancelled`
- **`Payment.status`:**
  - `pending`
  - `completed`
  - `failed`
  - `refunded`
- **`Payment.payment_method`:**
  - `card`
  - `bank_transfer`
  - `cash_on_delivery`

---

## 5. Monolith vs. Microservices Relationship Rules

- **Django Monolith (`monolith/`):**
  - All 4 domains live in a single PostgreSQL database.
  - All relationships (`Cart.user`, `CartItem.product`, `Order.user`, `OrderItem.product`, `Payment.order`, etc.) use real database-level `ForeignKey` / `OneToOneField` constraints.
- **FastAPI Microservices (`microservices/`):**
  - Each service owns an isolated database (Database-per-Service pattern).
  - Real database `ForeignKey` constraints apply **only within the same service boundary** (`Category` $\leftrightarrow$ `Product`, `Cart` $\leftrightarrow$ `CartItem`, `Order` $\leftrightarrow$ `OrderItem`).
  - Cross-service references (`Cart.user_id`, `CartItem.product_id`, `Order.user_id`, `OrderItem.product_id`, `Payment.order_id`) are stored as plain indexed `BigInteger` logical IDs without cross-database foreign keys.
