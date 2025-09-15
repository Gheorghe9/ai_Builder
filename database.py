"""
Database management for AI Mentor Pro.

Provides an async SQLAlchemy ORM interface for the application's data models.
"""

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional, Type, TypeVar, Union

from sqlalchemy import ( # type: ignore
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
from sqlalchemy.ext.asyncio import ( # pyright: ignore[reportMissingImports]
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
    AsyncEngine,
)
from sqlalchemy.orm import declarative_base, sessionmaker, Session # pyright: ignore[reportMissingImports]
from sqlalchemy.orm import declared_attr # pyright: ignore[reportMissingImports]
from sqlalchemy.sql.expression import Select # pyright: ignore[reportMissingImports]

# Import error handling utilities
from error_handling import (
    DatabaseError,
    NotFoundError,
    ValidationError,
    handle_errors,
    ErrorResponse
)

# Type variables
T = TypeVar('T', bound='BaseModel')

# Configure logging
logger = logging.getLogger(__name__)

from config import settings

# Create base class for models
Base = declarative_base()

# Create async engine and session factory
async_engine = create_async_engine(
    f"sqlite+aiosqlite:///{settings.db_path}",
    echo=settings.debug_mode,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

# Create sync engine for schema creation
sync_engine = create_engine(
    f"sqlite:///{settings.db_path}",
    echo=settings.debug_mode,
)

SyncSessionLocal = sessionmaker(
    bind=sync_engine,
    autoflush=False,
    expire_on_commit=False,
)


class BaseModel:
    """Base model with common functionality for all database models."""

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @declared_attr
    def __tablename__(cls):
        return cls.__name__.lower()

    def to_dict(self) -> Dict[str, Any]:
        """Convert model instance to dictionary."""
        return {
            c.name: getattr(self, c.name).isoformat()
            if isinstance(getattr(self, c.name), datetime)
            else getattr(self, c.name)
            for c in self.__table__.columns
        }

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(id={self.id})>"


class ChatRecord(Base, BaseModel):
    """Model for storing chat history and interactions."""

    __tablename__ = "chat_records"

    user_input = Column(Text, nullable=False)
    ai_response = Column(Text, nullable=False)
    feedback = Column(String(50), nullable=True)
    session_id = Column(String(100), index=True, nullable=False)
    metadata_ = Column("metadata", Text, nullable=True)  # Store additional metadata as JSON

    @property
    def metadata_dict(self) -> Dict[str, Any]:
        """Get metadata as dictionary."""
        return json.loads(self.metadata_) if self.metadata_ else {}

    @metadata_dict.setter
    def metadata_dict(self, value: Dict[str, Any]):
        """Set metadata from dictionary."""
        self.metadata_ = json.dumps(value) if value else None


class KnowledgeItem(Base, BaseModel):
    """Model for storing knowledge base items."""

    __tablename__ = "knowledge_items"

    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    source = Column(String(255), nullable=True)
    tags = Column(Text, nullable=True)  # Comma-separated tags
    embedding = Column(Text, nullable=True)  # JSON-serialized embedding vector

    @property
    def tags_list(self) -> List[str]:
        """Get tags as a list."""
        return self.tags.split(",") if self.tags else []

    @tags_list.setter
    def tags_list(self, value: List[str]):
        """Set tags from a list."""
        self.tags = ",".join(value) if value else None


class DatabaseManager:
    """Async database manager for AI Mentor Pro with comprehensive error handling."""

    def __init__(self, db_url: Optional[str] = None):
        """Initialize the database manager.

        Args:
            db_url: Optional database URL. If not provided, uses the one from settings.
        """
        self.db_url = db_url or f"sqlite+aiosqlite:///{settings.db_path}"
        self.engine: Optional[AsyncEngine] = None
        self.async_session = None
        self._initialized = False

    async def initialize(self):
        """Initialize the database connection and session factory."""
        if self._initialized:
            return
            
        try:
            self.engine = create_async_engine(
                self.db_url,
                echo=settings.debug_mode,
                pool_pre_ping=True,
                pool_recycle=3600,
            )
            self.async_session = async_sessionmaker(
                bind=self.engine,
                expire_on_commit=False,
                class_=AsyncSession,
                autoflush=False
            )
            self._initialized = True
            logger.info("Database manager initialized successfully")
        except Exception as e:
            logger.critical(f"Failed to initialize database: {e}")
            raise DatabaseError(
                "Failed to initialize database connection",
                error_code="db_connection_failed",
                details={"error": str(e)}
            )

    @handle_errors(log_errors=True)
    async def init_db(self):
        """Initialize the database with required tables.
        
        Raises:
            DatabaseError: If database initialization fails
        """
        if not self.engine:
            await self.initialize()
            
        async with self.engine.begin() as conn:
            try:
                await conn.run_sync(Base.metadata.create_all)
                logger.info("Database tables created successfully")
            except Exception as e:
                logger.error(f"Failed to create database tables: {e}")
                raise DatabaseError(
                    "Failed to initialize database tables",
                    error_code="db_init_failed",
                    details={"error": str(e)}
                )

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get an async database session with automatic cleanup.
        
        Yields:
            AsyncSession: An async database session.
            
        Raises:
            DatabaseError: If session creation fails
        """
        if not self._initialized:
            await self.initialize()
            
        session = self.async_session()
        try:
            yield session
        except sa_exc.SQLAlchemyError as e:
            logger.error(f"Database error: {e}")
            await session.rollback()
            raise DatabaseError(
                "A database error occurred",
                error_code="db_operation_failed",
                details={"error": str(e)}
            )
        except Exception as e:
            logger.error(f"Unexpected error in database session: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()

    # Chat Records
    @handle_errors(log_errors=True)
    async def add_chat_record(
        self,
        user_input: str,
        ai_response: str,
        session_id: str,
        feedback: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> int:
        """Add a new chat record to the database.

        Args:
            user_input: The user's input message.
            ai_response: The AI's response.
            session_id: Unique identifier for the chat session.
            feedback: Optional feedback on the AI's response.
            metadata: Additional metadata to store with the record.

        Returns:
            int: The ID of the created record.
            
        Raises:
            DatabaseError: If the operation fails
            ValidationError: If input validation fails
        """
        # Input validation
        if not user_input or not ai_response or not session_id:
            raise ValidationError("Missing required fields", "user_input/ai_response/session_id")
            
        if metadata and not isinstance(metadata, dict):
            raise ValidationError("Metadata must be a dictionary", "metadata")
            
        async with self.get_session() as session:
            try:
                record = ChatRecord(
                    user_input=user_input,
                    ai_response=ai_response,
                    session_id=session_id,
                    feedback=feedback,
                )
                if metadata:
                    record.metadata_dict = metadata
                
                session.add(record)
                await session.commit()
                await session.refresh(record)
                return record.id
            except sa_exc.SQLAlchemyError as e:
                await session.rollback()
                raise e

    async def get_chat_history(
        self, session_id: Optional[str] = None, limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Retrieve chat history, optionally filtered by session_id.

        Args:
            session_id: Optional session ID to filter by.
            limit: Maximum number of records to return.

        Returns:
            List of chat records as dictionaries.
        """
        async with self.async_session() as session:
            try:
                stmt = select(ChatRecord).order_by(ChatRecord.created_at.desc())
                
                if session_id:
                    stmt = stmt.where(ChatRecord.session_id == session_id)
                
                if limit:
                    stmt = stmt.limit(limit)
                
                result = await session.execute(stmt)
                records = result.scalars().all()
                return [record.to_dict() for record in records]
            except sa_exc.SQLAlchemyError as e:
                raise e

    # Knowledge Base Operations
    async def add_knowledge_item(
        self,
        title: str,
        content: str,
        source: Optional[str] = None,
        tags: Optional[List[str]] = None,
        embedding: Optional[List[float]] = None,
    ) -> int:
        """Add a new knowledge item to the database.

        Args:
            title: Title of the knowledge item.
            content: Content of the knowledge item.
            source: Source of the knowledge.
            tags: List of tags for categorization.
            embedding: Optional embedding vector for semantic search.

        Returns:
            int: The ID of the created knowledge item.
        """
        async with self.async_session() as session:
            try:
                item = KnowledgeItem(
                    title=title,
                    content=content,
                    source=source,
                    tags=",".join(tags) if tags else None,
                    embedding=json.dumps(embedding) if embedding else None,
                )
                
                session.add(item)
                await session.commit()
                await session.refresh(item)
                return item.id
            except sa_exc.SQLAlchemyError as e:
                await session.rollback()
                raise e

    async def search_knowledge(
        self, query: str, limit: int = 10, threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """Search knowledge base using semantic similarity.

        Args:
            query: Search query.
            limit: Maximum number of results to return.
            threshold: Minimum similarity score (0-1).

        Returns:
            List of matching knowledge items with scores.
        """
        # This is a placeholder implementation.
        # In a real application, you would use a vector database or similar for semantic search.
        async with self.async_session() as session:
            try:
                stmt = select(KnowledgeItem).limit(limit)
                result = await session.execute(stmt)
                items = result.scalars().all()
                
                # Simple text-based search as fallback
                query_lower = query.lower()
                matches = []
                for item in items:
                    score = 0.0
                    if query_lower in item.title.lower():
                        score += 0.5
                    if query_lower in item.content.lower():
                        score += 0.3
                    if item.tags and query_lower in item.tags.lower():
                        score += 0.2
                    
                    if score >= threshold:
                        item_dict = item.to_dict()
                        item_dict["score"] = score
                        matches.append(item_dict)
                
                # Sort by score in descending order
                return sorted(matches, key=lambda x: x["score"], reverse=True)[:limit]
            except sa_exc.SQLAlchemyError as e:
                raise e

    # Utility Methods
    async def execute_query(self, query: Union[str, Select]) -> List[Any]:
        """Execute a raw SQL query or SQLAlchemy select statement.

        Args:
            query: SQL query string or SQLAlchemy select statement.

        Returns:
            List of result rows.
        """
        async with self.async_session() as session:
            try:
                result = await session.execute(query)
                return result.fetchall()
            except sa_exc.SQLAlchemyError as e:
                raise e

    async def close(self):
        """Close the database connection."""
        await self.engine.dispose()


# Create database tables if they don't exist
async def init_database():
    """Initialize the database with required tables."""
    # Create the database directory if it doesn't exist
    db_path = Path(settings.db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Create tables
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# Database initialization should be called explicitly when needed
# Example usage:
# import asyncio
# asyncio.run(init_database())
