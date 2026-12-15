"""
Seed demo data: 1 admin, 1 customer, 3 categories, 6 products.

Run once after setup:
    python seed.py

Safe to run again: existing rows are skipped (checked by email/name).
Demo logins (change/delete before any real deployment):
    admin@example.com    / admin123     (role: admin)
    customer@example.com / customer123  (role: customer)
"""

from sqlalchemy import select

from app.auth import hash_password
from app.database import Base, SessionLocal, engine, verify_db_connection
from app.models import Category, Product, User, UserRole

verify_db_connection()
Base.metadata.create_all(bind=engine)


def seed() -> None:
    db = SessionLocal()
    try:
        # ------------------------------------------------------------- users
        for name, email, password, role in [
            ("Admin", "admin@example.com", "admin123", UserRole.ADMIN),
            ("Demo Customer", "customer@example.com", "customer123", UserRole.CUSTOMER),
        ]:
            if db.scalar(select(User).where(User.email == email)) is None:
                db.add(
                    User(
                        name=name,
                        email=email,
                        hashed_password=hash_password(password),
                        role=role,
                    )
                )
                print(f"Created user: {email} ({role.value})")

        # -------------------------------------------------------- categories
        category_data = [
            ("Electronics", "Phones, laptops and gadgets"),
            ("Fashion", "Clothing and accessories"),
            ("Home & Kitchen", "Everyday home essentials"),
        ]
        categories: dict[str, Category] = {}
        for name, description in category_data:
            category = db.scalar(select(Category).where(Category.name == name))
            if category is None:
                category = Category(name=name, description=description)
                db.add(category)
                db.flush()
                print(f"Created category: {name}")
            categories[name] = category

        # ---------------------------------------------------------- products
        product_data = [
            ("Wireless Headphones", "Bluetooth over-ear headphones", 1999.0, 50, "Electronics"),
            ("Smartphone Stand", "Adjustable aluminium phone stand", 499.0, 100, "Electronics"),
            ("Cotton T-Shirt", "Plain cotton t-shirt, regular fit", 599.0, 200, "Fashion"),
            ("Running Shoes", "Lightweight daily running shoes", 2499.0, 75, "Fashion"),
            ("Steel Water Bottle", "1 litre insulated steel bottle", 799.0, 150, "Home & Kitchen"),
            ("Ceramic Mug Set", "Set of 4 ceramic coffee mugs", 999.0, 60, "Home & Kitchen"),
        ]
        for name, description, price, stock, category_name in product_data:
            if db.scalar(select(Product).where(Product.name == name)) is None:
                db.add(
                    Product(
                        name=name,
                        description=description,
                        price=price,
                        stock=stock,
                        category_id=categories[category_name].id,
                    )
                )
                print(f"Created product: {name} (₹{price:.0f})")

        db.commit()
        print("\nSeed complete. Login with admin@example.com / admin123")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
