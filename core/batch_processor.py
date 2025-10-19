"""
Batch processor for handling database operations, batch execution, and retry logic.

This replaces the orchestrator's non-enrichment duties, focusing purely on
batch processing, database management, and retry mechanisms.
"""

import asyncio
import time
from typing import List, Dict, Any, Optional, Callable
import logging

from .models import Person, AggregatedResult, ProcessingStatus

logger = logging.getLogger(__name__)


class BatchProcessor:
    """
    Lightweight batch processor for database operations and batch execution.
    
    This handles only the non-enrichment aspects of batch processing:
    - Database operations (insert, update, query)
    - Batch execution with concurrency control
    - Retry logic for failed operations
    - Progress tracking and statistics
    """
    
    def __init__(self, db, config: Optional[Dict[str, Any]] = None):
        """
        Initialize batch processor.
        
        Args:
            db: Database instance for persistence
            config: Configuration dictionary
        """
        self.db = db
        self.config = config or {}
        
        # Processing configuration
        self.batch_size = self.config.get('batch_size', 10)
        self.max_retries = self.config.get('max_retries', 3)
        self.retry_delay = self.config.get('retry_delay', 1.0)
        self.timeout_per_item = self.config.get('timeout_per_item', 30)
        
        # Statistics
        self.stats = {
            'total_items': 0,
            'processed': 0,
            'successful': 0,
            'failed': 0,
            'retries': 0,
            'total_time': 0.0
        }
    
    async def process_batch(
        self,
        items: List[Person],
        processor_func: Callable[[Person], Any],
        save_results: bool = True
    ) -> List[Any]:
        """
        Process a batch of items with concurrency control and retry logic.
        
        Args:
            items: List of Person objects to process
            processor_func: Async function that processes a single Person
            save_results: Whether to save results to database
            
        Returns:
            List of results from processor_func
        """
        start_time = time.time()
        self.stats['total_items'] += len(items)
        
        # Insert items into database
        await self.db.insert_persons(items)
        
        # Process in batches
        results = []
        for i in range(0, len(items), self.batch_size):
            batch = items[i:i + self.batch_size]
            batch_results = await self._process_batch_chunk(batch, processor_func)
            results.extend(batch_results)
        
        # Update statistics
        self.stats['total_time'] = time.time() - start_time
        self.stats['processed'] += len(items)
        
        # Save results if requested
        if save_results and results:
            await self._save_batch_results(results)
        
        return results
    
    async def _process_batch_chunk(
        self,
        batch: List[Person],
        processor_func: Callable[[Person], Any]
    ) -> List[Any]:
        """Process a single batch chunk with concurrency"""
        tasks = []
        for person in batch:
            task = self._process_single_item(person, processor_func)
            tasks.append(task)
        
        # Execute with timeout
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle results
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Error processing {batch[i].name}: {result}")
                self.stats['failed'] += 1
                processed_results.append(None)
            else:
                self.stats['successful'] += 1
                processed_results.append(result)
        
        return processed_results
    
    async def _process_single_item(
        self,
        person: Person,
        processor_func: Callable[[Person], Any]
    ) -> Any:
        """Process a single item with retry logic"""
        for attempt in range(self.max_retries + 1):
            try:
                # Mark as in progress
                await self.db.update_person_status(
                    person.id,
                    ProcessingStatus.IN_PROGRESS
                )
                
                # Process with timeout
                result = await asyncio.wait_for(
                    processor_func(person),
                    timeout=self.timeout_per_item
                )
                
                # Mark as completed
                await self.db.update_person_status(
                    person.id,
                    ProcessingStatus.COMPLETED
                )
                
                return result
                
            except asyncio.TimeoutError:
                logger.warning(f"Timeout processing {person.name} (attempt {attempt + 1})")
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay * (2 ** attempt))
                    self.stats['retries'] += 1
                else:
                    await self.db.update_person_status(
                        person.id,
                        ProcessingStatus.FAILED
                    )
                    raise
                    
            except Exception as e:
                logger.error(f"Error processing {person.name} (attempt {attempt + 1}): {e}")
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay * (2 ** attempt))
                    self.stats['retries'] += 1
                else:
                    await self.db.update_person_status(
                        person.id,
                        ProcessingStatus.FAILED
                    )
                    raise
    
    async def _save_batch_results(self, results: List[Any]):
        """Save batch results to database"""
        for result in results:
            if result is None:
                continue
                
            try:
                if isinstance(result, AggregatedResult):
                    await self.db.save_aggregated_result(result)
                elif hasattr(result, 'person') and hasattr(result, 'emails'):
                    # Assume it's an EnrichmentResult
                    await self.db.save_enrichment_log(
                        result.person.id,
                        result.source,
                        result
                    )
            except Exception as e:
                logger.error(f"Error saving result: {e}")
    
    async def get_pending_items(self, limit: int = 100) -> List[Person]:
        """Get pending items from database"""
        return await self.db.get_pending_persons(limit)
    
    async def get_results(self) -> List[Any]:
        """Get all results from database"""
        return await self.db.get_aggregated_results()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get processing statistics"""
        return {
            **self.stats,
            'success_rate': (
                self.stats['successful'] / self.stats['processed']
                if self.stats['processed'] > 0 else 0
            ),
            'avg_time_per_item': (
                self.stats['total_time'] / self.stats['processed']
                if self.stats['processed'] > 0 else 0
            )
        }
    
    def reset_stats(self):
        """Reset processing statistics"""
        self.stats = {
            'total_items': 0,
            'processed': 0,
            'successful': 0,
            'failed': 0,
            'retries': 0,
            'total_time': 0.0
        }
