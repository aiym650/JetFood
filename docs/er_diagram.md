# ER Diagram — JetFood

Core entities (10 entities with primary keys `PK`, foreign keys `FK`, and unique keys `UK`).

```mermaid
erDiagram
    USER ||--o{ ORDER : places
    USER ||--o{ DELIVERY_ADDRESS : saves
    USER ||--o| WALLET : owns
    RESTAURANT ||--o{ MENU_ITEM : offers
    ORDER ||--|{ ORDER_ITEM : contains
    MENU_ITEM ||--o{ ORDER_ITEM : referenced_in
    ORDER ||--o| PAYMENT : paid_by
    ORDER ||--o| DELIVERY_ROUTE : tracked_by
    ORDER ||--o| REVIEW : reviewed_by
    WALLET ||--o{ LEDGER_ENTRY : records

    USER {
        int id PK
        string username UK
        string email UK
        string role
    }
    RESTAURANT {
        int id PK
        string name
        string cuisine
        int owner_id FK
    }
    MENU_ITEM {
        int id PK
        int restaurant_id FK
        string name
        decimal price
    }
    ORDER {
        int id PK
        string order_number UK
        int customer_id FK
        int delivery_person_id FK
        string status
        decimal total_amount
    }
    ORDER_ITEM {
        int id PK
        int order_id FK
        int menu_item_id FK
        int quantity
        decimal subtotal
    }
    PAYMENT {
        int id PK
        int order_id FK
        string method
        string status
        decimal amount
    }
    DELIVERY_ROUTE {
        int id PK
        int order_id FK
        float origin_latitude
        float destination_latitude
    }
    REVIEW {
        int id PK
        int order_id FK
        int user_id FK
        int restaurant_id FK
        decimal overall_rating
        string status
    }
    WALLET {
        int id PK
        int user_id FK
        int available
        int reserved
    }
    LEDGER_ENTRY {
        int id PK
        int wallet_id FK
        int order_id FK
        string kind
        int available_delta
    }
```
