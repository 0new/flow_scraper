import sqlite3
import json
from typing import List, Optional, Dict, Any
from pathlib import Path
import aiosqlite
from core.models import Person, ProcessingStatus, AggregatedResult, EmailResult, SocialProfileResult


class Database:
    """SQLite database operations for enrichment state tracking"""
    
    def __init__(self, db_path: str = "enrichment.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    async def init(self):
        """Initialize database schema"""
        async with aiosqlite.connect(str(self.db_path)) as db:
            await db.execute('''
                CREATE TABLE IF NOT EXISTS persons (
                    id TEXT PRIMARY KEY,
                    linkedin_url TEXT,
                    name TEXT,
                    company TEXT,
                    title TEXT,
                    location TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            await db.execute('''
                CREATE TABLE IF NOT EXISTS enrichment_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    person_id TEXT NOT NULL,
                    provider_name TEXT NOT NULL,
                    emails TEXT,
                    social_profiles TEXT,
                    websites TEXT,
                    confidence FLOAT,
                    execution_time FLOAT,
                    error TEXT,
                    raw_data TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(person_id) REFERENCES persons(id)
                )
            ''')
            
            await db.execute('''
                CREATE TABLE IF NOT EXISTS enriched_emails (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    person_id TEXT NOT NULL,
                    email TEXT NOT NULL,
                    source TEXT,
                    confidence FLOAT,
                    verified BOOLEAN,
                    is_catch_all BOOLEAN,
                    metadata TEXT,
                    FOREIGN KEY(person_id) REFERENCES persons(id)
                )
            ''')
            
            await db.execute('''
                CREATE TABLE IF NOT EXISTS enriched_social_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    person_id TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    handle TEXT NOT NULL,
                    source TEXT,
                    confidence FLOAT,
                    url TEXT,
                    name TEXT,
                    bio TEXT,
                    metadata TEXT,
                    FOREIGN KEY(person_id) REFERENCES persons(id)
                )
            ''')
            
            await db.commit()
    
    async def upsert_person(self, person: Person) -> str:
        """Insert or update person. Returns person_id"""
        async with aiosqlite.connect(str(self.db_path)) as db:
            # Check if person exists
            cursor = await db.execute(
                'SELECT id FROM persons WHERE id = ?',
                (person.id,)
            )
            existing = await cursor.fetchone()
            
            # Convert empty strings to None for database NULL
            linkedin_url = person.linkedin_url if person.linkedin_url else None
            
            if existing:
                # Update existing person - only update non-empty fields
                update_fields = []
                update_values = []
                
                if person.name:
                    update_fields.append("name = ?")
                    update_values.append(person.name)
                if person.company:
                    update_fields.append("company = ?")
                    update_values.append(person.company)
                if person.title:
                    update_fields.append("title = ?")
                    update_values.append(person.title)
                if person.location:
                    update_fields.append("location = ?")
                    update_values.append(person.location)
                if linkedin_url:
                    update_fields.append("linkedin_url = ?")
                    update_values.append(linkedin_url)
                
                # Always update timestamp and status
                update_fields.append("updated_at = CURRENT_TIMESTAMP")
                update_fields.append("status = ?")
                update_values.append(person.status.value if hasattr(person, 'status') else 'pending')
                
                if update_fields:
                    update_values.append(person.id)
                    await db.execute(
                        f'UPDATE persons SET {", ".join(update_fields)} WHERE id = ?',
                        update_values
                    )
            else:
                # Insert new person
                await db.execute('''
                    INSERT INTO persons 
                    (id, linkedin_url, name, company, title, location, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    person.id, linkedin_url, person.name,
                    person.company, person.title, person.location,
                    person.status.value if hasattr(person, 'status') else 'pending'
                ))
            
            await db.commit()
            return person.id
    
    async def insert_persons(self, persons: List[Person]) -> None:
        """Insert new persons to process (kept for backwards compatibility)"""
        for person in persons:
            await self.upsert_person(person)
    
    async def get_pending_persons(self, limit: int = 100) -> List[Person]:
        """Get next batch of pending persons to process"""
        async with aiosqlite.connect(str(self.db_path)) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute('''
                SELECT id, linkedin_url, name, company, title, location, status
                FROM persons
                WHERE status = 'pending'
                LIMIT ?
            ''', (limit,))
            
            rows = await cursor.fetchall()
            
            persons = []
            for row in rows:
                person = Person(
                    id=row['id'],
                    linkedin_url=row['linkedin_url'],
                    name=row['name'],
                    company=row['company'],
                    title=row['title'],
                    location=row['location'],
                    status=ProcessingStatus(row['status'])
                )
                persons.append(person)
            
            return persons
    
    async def update_person_status(self, person_id: str, status: ProcessingStatus) -> None:
        """Update person processing status"""
        async with aiosqlite.connect(str(self.db_path)) as db:
            await db.execute('''
                UPDATE persons SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (status.value, person_id))
            await db.commit()
    
    async def save_enrichment_log(
        self,
        person_id: str,
        provider_name: str,
        result: 'EnrichmentResult'
    ) -> None:
        """Save enrichment result log"""
        async with aiosqlite.connect(str(self.db_path)) as db:
            emails_json = json.dumps([
                {
                    'email': e.email,
                    'confidence': e.confidence,
                    'verified': e.verified
                } for e in result.emails
            ])
            
            social_profiles_json = json.dumps([
                {
                    'platform': s.platform,
                    'handle': s.handle,
                    'confidence': s.confidence,
                    'url': s.url
                } for s in result.social_profiles
            ])
            
            websites_json = json.dumps(result.websites)
            
            # Convert raw_data to JSON-serializable format
            raw_data_serializable = self._make_json_serializable(result.raw_data, set())
            
            await db.execute('''
                INSERT INTO enrichment_log
                (person_id, provider_name, emails, social_profiles, websites,
                 confidence, execution_time, error, raw_data)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                person_id, provider_name, emails_json, social_profiles_json, websites_json,
                result.confidence, result.execution_time, result.error,
                json.dumps(raw_data_serializable)
            ))
            
            await db.commit()
    
    def _make_json_serializable(self, obj: Any, visited: set) -> Any:
        """Convert any object to JSON-serializable format with cycle detection"""
        # Check for circular references using object id
        obj_id = id(obj)
        if obj_id in visited:
            return "<circular reference>"
        
        # Handle basic JSON-serializable types first
        if isinstance(obj, (str, int, float, bool, type(None))):
            return obj
        
        # Add to visited set for complex types
        if isinstance(obj, (dict, list, tuple)) or hasattr(obj, '__dict__'):
            visited.add(obj_id)
        
        try:
            if hasattr(obj, '__dict__'):
                # Convert dataclass or object with __dict__ to dict
                return {k: self._make_json_serializable(v, visited) for k, v in obj.__dict__.items()}
            elif isinstance(obj, dict):
                return {k: self._make_json_serializable(v, visited) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [self._make_json_serializable(item, visited) for item in obj]
            else:
                # For any other type, convert to string
                return str(obj)
        finally:
            # Remove from visited set when done processing
            if obj_id in visited:
                visited.discard(obj_id)
    
    async def save_aggregated_result(self, result: AggregatedResult) -> None:
        """Save final aggregated enrichment result with upsert logic"""
        async with aiosqlite.connect(str(self.db_path)) as db:
            person_id = result.person.id
            
            # Save/update emails (avoid duplicates)
            for email in result.emails:
                # Check if email already exists
                cursor = await db.execute(
                    'SELECT id, confidence FROM enriched_emails WHERE person_id = ? AND email = ?',
                    (person_id, email.email)
                )
                existing = await cursor.fetchone()
                
                if existing:
                    # Update if new confidence is higher
                    if email.confidence > existing[1]:
                        await db.execute('''
                            UPDATE enriched_emails 
                            SET source = ?, confidence = ?, verified = ?, is_catch_all = ?, metadata = ?
                            WHERE id = ?
                        ''', (
                            email.source, email.confidence, email.verified, 
                            email.is_catch_all, json.dumps(email.metadata), existing[0]
                        ))
                else:
                    # Insert new email
                    await db.execute('''
                        INSERT INTO enriched_emails
                        (person_id, email, source, confidence, verified, is_catch_all, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        person_id, email.email, email.source, email.confidence,
                        email.verified, email.is_catch_all, json.dumps(email.metadata)
                    ))
            
            # Save/update social profiles (avoid duplicates)
            for social in result.social_profiles:
                # Check if profile already exists
                cursor = await db.execute(
                    'SELECT id, confidence FROM enriched_social_profiles WHERE person_id = ? AND platform = ? AND handle = ?',
                    (person_id, social.platform, social.handle)
                )
                existing = await cursor.fetchone()
                
                if existing:
                    # Update if new confidence is higher or data is more complete
                    if social.confidence > existing[1] or social.url or social.bio:
                        await db.execute('''
                            UPDATE enriched_social_profiles 
                            SET source = ?, confidence = ?, url = ?, name = ?, bio = ?, metadata = ?
                            WHERE id = ?
                        ''', (
                            social.source, social.confidence, social.url, 
                            social.name, social.bio, json.dumps(social.metadata), existing[0]
                        ))
                else:
                    # Insert new social profile
                    await db.execute('''
                        INSERT INTO enriched_social_profiles
                        (person_id, platform, handle, source, confidence, url, name, bio, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        person_id, social.platform, social.handle, social.source, social.confidence,
                        social.url, social.name, social.bio, json.dumps(social.metadata)
                    ))
            
            await db.commit()
    
    async def get_aggregated_results(self) -> List[AggregatedResult]:
        """Get all enriched results"""
        async with aiosqlite.connect(str(self.db_path)) as db:
            db.row_factory = aiosqlite.Row
            
            # Get persons with enriched data
            cursor = await db.execute('''
                SELECT DISTINCT p.id, p.linkedin_url, p.name, p.company, p.title
                FROM persons p
                WHERE EXISTS (
                    SELECT 1 FROM enriched_emails e WHERE e.person_id = p.id
                ) OR EXISTS (
                    SELECT 1 FROM enriched_social_profiles s WHERE s.person_id = p.id
                )
            ''')
            
            person_rows = await cursor.fetchall()
            results = []
            
            for person_row in person_rows:
                person_id = person_row['id']
                person = Person(
                    id=person_id,
                    linkedin_url=person_row['linkedin_url'],
                    name=person_row['name'],
                    company=person_row['company'],
                    title=person_row['title']
                )
                
                # Get emails
                cursor = await db.execute(
                    'SELECT email, source, confidence, verified, is_catch_all, metadata '
                    'FROM enriched_emails WHERE person_id = ?',
                    (person_id,)
                )
                email_rows = await cursor.fetchall()
                emails = [
                    EmailResult(
                        email=row['email'],
                        source=row['source'],
                        confidence=row['confidence'],
                        verified=row['verified'],
                        is_catch_all=row['is_catch_all'],
                        metadata=json.loads(row['metadata'] or '{}')
                    ) for row in email_rows
                ]
                
                # Get social profiles
                cursor = await db.execute(
                    'SELECT platform, handle, source, confidence, url, name, bio, metadata '
                    'FROM enriched_social_profiles WHERE person_id = ?',
                    (person_id,)
                )
                social_rows = await cursor.fetchall()
                social_profiles = [
                    SocialProfileResult(
                        platform=row['platform'],
                        handle=row['handle'],
                        source=row['source'],
                        confidence=row['confidence'],
                        url=row['url'],
                        name=row['name'],
                        bio=row['bio'],
                        metadata=json.loads(row['metadata'] or '{}')
                    ) for row in social_rows
                ]
                
                result = AggregatedResult(
                    person=person,
                    emails=emails,
                    social_profiles=social_profiles
                )
                results.append(result)
            
            return results
    
    async def clear_database(self) -> None:
        """Clear all data (for testing)"""
        async with aiosqlite.connect(str(self.db_path)) as db:
            await db.execute('DELETE FROM enrichment_log')
            await db.execute('DELETE FROM enriched_emails')
            await db.execute('DELETE FROM enriched_social_profiles')
            await db.execute('DELETE FROM persons')
            await db.commit()
