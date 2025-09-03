from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, date, timezone
from enum import Enum

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Enums
class TransactionType(str, Enum):
    INCOME = "income"
    EXPENSE = "expense"

class ExpenseCategory(str, Enum):
    ADMINISTRATION = "Administration"
    FOOD_GROCERIES = "Food & Groceries"
    MISCELLANEOUS = "Miscellaneous"
    MAINTENANCE = "Maintenance"
    TRANSPORTATION = "Transportation"
    UTILITIES = "Utilities"

# Helper functions for MongoDB serialization
def prepare_for_mongo(data):
    if isinstance(data.get('date'), date):
        data['date'] = data['date'].isoformat()
    return data

def parse_from_mongo(item):
    if isinstance(item.get('date'), str):
        item['date'] = datetime.fromisoformat(item['date']).date()
    return item

# Define Models
class Transaction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    date: date
    type: TransactionType
    category: Optional[ExpenseCategory] = None  # Only for expenses
    amount: float
    description: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TransactionCreate(BaseModel):
    date: date
    type: TransactionType
    category: Optional[ExpenseCategory] = None
    amount: float
    description: str

class TransactionUpdate(BaseModel):
    date: Optional[date] = None
    type: Optional[TransactionType] = None
    category: Optional[ExpenseCategory] = None
    amount: Optional[float] = None
    description: Optional[str] = None

class MonthlyStats(BaseModel):
    total_income: float
    total_expenses: float
    net_amount: float
    expense_by_category: dict

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Income & Expenditure Tracker API"}

@api_router.post("/transactions", response_model=Transaction)
async def create_transaction(transaction: TransactionCreate):
    # Validate category for expenses
    if transaction.type == TransactionType.EXPENSE and not transaction.category:
        raise HTTPException(status_code=400, detail="Category is required for expenses")
    
    if transaction.type == TransactionType.INCOME and transaction.category:
        raise HTTPException(status_code=400, detail="Category should not be provided for income")
    
    transaction_dict = transaction.dict()
    transaction_obj = Transaction(**transaction_dict)
    
    # Prepare for MongoDB
    mongo_data = prepare_for_mongo(transaction_obj.dict())
    await db.transactions.insert_one(mongo_data)
    
    return transaction_obj

@api_router.get("/transactions", response_model=List[Transaction])
async def get_transactions(
    year: Optional[int] = None,
    month: Optional[int] = None,
    day: Optional[int] = None,
    type: Optional[TransactionType] = None
):
    query = {}
    
    # Build date filter
    if year and month and day:
        target_date = date(year, month, day)
        query['date'] = target_date.isoformat()
    elif year and month:
        # Get all transactions for the month
        from calendar import monthrange
        start_date = date(year, month, 1)
        end_date = date(year, month, monthrange(year, month)[1])
        query['date'] = {
            '$gte': start_date.isoformat(),
            '$lte': end_date.isoformat()
        }
    
    if type:
        query['type'] = type
    
    transactions = await db.transactions.find(query).sort('date', -1).to_list(1000)
    
    # Parse from MongoDB
    parsed_transactions = [parse_from_mongo(t) for t in transactions]
    return [Transaction(**t) for t in parsed_transactions]

@api_router.get("/transactions/{transaction_id}", response_model=Transaction)
async def get_transaction(transaction_id: str):
    transaction = await db.transactions.find_one({"id": transaction_id})
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    parsed_transaction = parse_from_mongo(transaction)
    return Transaction(**parsed_transaction)

@api_router.put("/transactions/{transaction_id}", response_model=Transaction)
async def update_transaction(transaction_id: str, update_data: TransactionUpdate):
    # Check if transaction exists
    existing = await db.transactions.find_one({"id": transaction_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    # Prepare update data
    update_dict = {k: v for k, v in update_data.dict().items() if v is not None}
    if update_dict:
        update_dict['updated_at'] = datetime.now(timezone.utc)
        
        # Prepare for MongoDB
        if 'date' in update_dict:
            update_dict['date'] = update_dict['date'].isoformat()
        
        await db.transactions.update_one(
            {"id": transaction_id},
            {"$set": update_dict}
        )
    
    # Return updated transaction
    updated_transaction = await db.transactions.find_one({"id": transaction_id})
    parsed_transaction = parse_from_mongo(updated_transaction)
    return Transaction(**parsed_transaction)

@api_router.delete("/transactions/{transaction_id}")
async def delete_transaction(transaction_id: str):
    result = await db.transactions.delete_one({"id": transaction_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return {"message": "Transaction deleted successfully"}

@api_router.get("/statistics/monthly/{year}/{month}", response_model=MonthlyStats)
async def get_monthly_statistics(year: int, month: int):
    from calendar import monthrange
    
    start_date = date(year, month, 1)
    end_date = date(year, month, monthrange(year, month)[1])
    
    query = {
        'date': {
            '$gte': start_date.isoformat(),
            '$lte': end_date.isoformat()
        }
    }
    
    transactions = await db.transactions.find(query).to_list(1000)
    
    total_income = 0
    total_expenses = 0
    expense_by_category = {}
    
    for t in transactions:
        if t['type'] == TransactionType.INCOME:
            total_income += t['amount']
        else:
            total_expenses += t['amount']
            category = t.get('category', 'Uncategorized')
            expense_by_category[category] = expense_by_category.get(category, 0) + t['amount']
    
    return MonthlyStats(
        total_income=total_income,
        total_expenses=total_expenses,
        net_amount=total_income - total_expenses,
        expense_by_category=expense_by_category
    )

@api_router.get("/categories")
async def get_expense_categories():
    return {"categories": [category.value for category in ExpenseCategory]}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()