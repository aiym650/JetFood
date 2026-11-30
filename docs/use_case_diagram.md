# Use-Case Diagram — JetFood

Actors: **Customer**, **Restaurant Manager**, **Courier (`delivery`)**, **Admin / Analyst** (4 actors, 9 core use cases).

```mermaid
flowchart LR
    Customer(["Customer"])
    Manager(["Restaurant Manager"])
    Courier(["Courier (delivery)"])
    Admin(["Admin / Analyst"])

    UC1(["Browse Restaurants, Search & Filter"])
    UC2(["Place Order with Promo & JetPoints"])
    UC3(["Pay Online or Cash & View Receipts"])
    UC4(["Track Order & A-to-B Delivery Map"])
    UC5(["Submit & Edit Moderated Review"])
    UC6(["Ask AI Support & Escalate to Operator"])
    UC7(["Manage Menu, Confirm Orders & Assign Courier"])
    UC8(["Save A-to-B Route & Complete Delivery"])
    UC9(["View Analytics, Export Reports & Moderate Reviews"])

    Customer --> UC1
    Customer --> UC2
    Customer --> UC3
    Customer --> UC4
    Customer --> UC5
    Customer --> UC6

    Manager --> UC7
    Courier --> UC8
    Admin --> UC9
```
