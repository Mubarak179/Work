from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from datetime import datetime

app = FastAPI(title="TechStore API", version="1.0.0")

# CORS middleware для GitHub Codespaces
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"], 
    allow_headers=["*"],
)

# Модели Pydantic
class ProductBase(BaseModel):
    name: str
    price: float
    category: str
    description: Optional[str] = None

class ProductCreate(ProductBase):
    pass

class Product(ProductBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# Зависимость для получения соединения с БД (адаптировано для Codespaces)
def get_db_connection():
    conn = psycopg2.connect(
        host="localhost",  # В Codespaces используем localhost
        database="techstore", 
        user="postgres",
        password="postgres",
        cursor_factory=RealDictCursor
    )
    return conn

# Безопасная сортировка
def get_safe_sort_expression(sort_by: str) -> str:
    allowed_columns = {'id', 'name', 'price', 'category', 'created_at'}
    
    parts = sort_by.split('_')
    field = parts[0]
    direction = 'DESC' if len(parts) > 1 and parts[1].lower() == 'desc' else 'ASC'
    
    if field not in allowed_columns:
        field = 'id'
        direction = 'ASC'
    
    return f"{field} {direction}"

# Ручки CRUD операций
@app.get("/")
async def root():
    return {"message": "TechStore API", "version": "1.0.0"}

@app.get("/products/", response_model=List[Product])
async def get_products(
    sort_by: str = "id",
    category: Optional[str] = None,
    conn = Depends(get_db_connection)
):
    sort_expression = get_safe_sort_expression(sort_by)
    
    with conn.cursor() as cur:
        if category:
            cur.execute(f"""
                SELECT id, name, price, category, description, created_at  
                FROM products  
                WHERE category = %s
                ORDER BY {sort_expression}
            """, (category,))
        else:
            cur.execute(f"""
                SELECT id, name, price, category, description, created_at  
                FROM products  
                ORDER BY {sort_expression}
            """)
        
        products = cur.fetchall()
    return products

@app.post("/products/", response_model=Product)
async def create_product(product: ProductCreate, conn = Depends(get_db_connection)):
    with conn.cursor() as cur:
        cur.execute(""" 
            INSERT INTO products (name, price, category, description)
            VALUES (%s, %s, %s, %s)
            RETURNING id, name, price, category, description, created_at
        """, (product.name, product.price, product.category, product.description))
        
        new_product = cur.fetchone()
        conn.commit()
    
    return new_product

@app.get("/products/{product_id}", response_model=Product)   
async def get_product(product_id: int, conn = Depends(get_db_connection)):
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        product = cur.fetchone()
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return product

@app.put("/products/{product_id}", response_model=Product)
async def update_product(product_id: int, product: ProductCreate, conn = Depends(get_db_connection)):
    with conn.cursor() as cur:
        cur.execute(""" 
            UPDATE products SET name = %s, price = %s, category = %s, description = %s
            WHERE id = %s
            RETURNING id, name, price, category, description, created_at
        """, (product.name, product.price, product.category, product.description, product_id))
        
        updated_product = cur.fetchone()
        conn.commit()
    
    if not updated_product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return updated_product

@app.delete("/products/{product_id}")
async def delete_product(product_id: int, conn = Depends(get_db_connection)):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM products WHERE id = %s", (product_id,))
        conn.commit()
    
    return {"message": "Product deleted successfully"}

if __name__ == "__main__": 
    import uvicorn 
    uvicorn.run(app, host="0.0.0.0", port=8000)