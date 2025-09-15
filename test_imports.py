"""
Test script to verify that all imports in database.py work correctly.
"""

try:
    print("Testing imports...")
    
    # Test config import
    from config import settings
    print("✓ Config import successful")
    
    # Test error handling imports
    from error_handling import (
        DatabaseError,
        NotFoundError,
        ValidationError,
        handle_errors,
        ErrorResponse
    )
    print("✓ Error handling imports successful")
    
    # Test SQLAlchemy imports
    from sqlalchemy import (
        Column,
        DateTime,
        Integer,
        String,
        Text,
        create_engine,
        select,
        update,
        delete,
        func,
        exc as sa_exc
    )
    print("✓ SQLAlchemy imports successful")
    
    # Test async SQLAlchemy imports
    from sqlalchemy.ext.asyncio import (
        AsyncSession,
        create_async_engine,
        async_sessionmaker,
        AsyncEngine,
    )
    print("✓ Async SQLAlchemy imports successful")
    
    # Test other SQLAlchemy imports
    from sqlalchemy.orm import declarative_base, sessionmaker, Session
    from sqlalchemy.exc import SQLAlchemyError
    from sqlalchemy.ext.declarative import declared_attr
    from sqlalchemy.sql.expression import Select
    print("✓ Other SQLAlchemy imports successful")
    
    print("\n🎉 All imports successful! The database.py file should work now.")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
except Exception as e:
    print(f"❌ Unexpected error: {e}")