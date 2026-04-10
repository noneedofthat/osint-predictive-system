"""
Ingestion Agent - Extracts repository data using PyDriller

This agent is responsible for:
1. Cloning/pulling repository data via GitHub/GitLab API
2. Extracting commit history using PyDriller
3. Identifying file changes, authors, timestamps
4. Storing raw metrics in PostgreSQL
5. Handling incremental updates (only new commits)
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
import logging

from pydriller import Repository
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.repository import Repository as RepoModel
from app.models.commit import Commit

logger = logging.getLogger(__name__)


class IngestionInput:
    """Input data for ingestion agent"""
    def __init__(
        self,
        repo_id: UUID,
        repo_url: str,
        access_token: str,
        since_date: Optional[datetime] = None
    ):
        self.repo_id = repo_id
        self.repo_url = repo_url
        self.access_token = access_token
        self.since_date = since_date


class IngestionOutput:
    """Output data from ingestion agent"""
    def __init__(
        self,
        repo_id: UUID,
        commits_processed: int,
        files_analyzed: int,
        date_range: tuple[datetime, datetime],
        authors: list[str]
    ):
        self.repo_id = repo_id
        self.commits_processed = commits_processed
        self.files_analyzed = files_analyzed
        self.date_range = date_range
        self.authors = authors


class IngestionAgent:
    """
    Agent for ingesting repository data using PyDriller
    
    This agent extracts commit history and file changes from Git repositories
    and stores them in the database for further analysis.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.name = "Ingestion Agent"
    
    def run(self, input_data: IngestionInput) -> IngestionOutput:
        """
        Execute the ingestion process
        
        Args:
            input_data: IngestionInput with repo details
            
        Returns:
            IngestionOutput with processing statistics
        """
        logger.info(f"Starting ingestion for repo {input_data.repo_id}")
        
        # Get repository record
        repo = self.db.query(RepoModel).filter(
            RepoModel.id == input_data.repo_id
        ).first()
        
        if not repo:
            raise ValueError(f"Repository {input_data.repo_id} not found")
        
        # Determine if this is incremental or full scan
        since_date = input_data.since_date or repo.last_analyzed_at
        
        # Extract commits using PyDriller
        commits_data = self._extract_commits(
            input_data.repo_url,
            since_date
        )
        
        # Store commits in database
        stored_commits = self._store_commits(
            input_data.repo_id,
            commits_data
        )
        
        # Calculate statistics
        files_analyzed = self._count_unique_files(commits_data)
        authors = self._extract_unique_authors(commits_data)
        date_range = self._get_date_range(commits_data)
        
        # Update repository last_analyzed_at
        repo.last_analyzed_at = datetime.utcnow()
        self.db.commit()
        
        logger.info(
            f"Ingestion complete: {len(stored_commits)} commits, "
            f"{files_analyzed} files, {len(authors)} authors"
        )
        
        return IngestionOutput(
            repo_id=input_data.repo_id,
            commits_processed=len(stored_commits),
            files_analyzed=files_analyzed,
            date_range=date_range,
            authors=authors
        )
    
    def _extract_commits(
        self,
        repo_url: str,
        since_date: Optional[datetime]
    ) -> list[dict]:
        """
        Extract commits from repository using PyDriller
        
        Args:
            repo_url: Git repository URL
            since_date: Only extract commits after this date (None for all)
            
        Returns:
            List of commit data dictionaries
        """
        commits_data = []
        
        try:
            # PyDriller parameters
            kwargs = {}
            if since_date:
                kwargs['since'] = since_date
            
            # Traverse repository
            for commit in Repository(repo_url, **kwargs).traverse_commits():
                # Count file changes
                files_changed = len(commit.modified_files)
                insertions = sum(m.added_lines for m in commit.modified_files)
                deletions = sum(m.deleted_lines for m in commit.modified_files)
                
                commit_data = {
                    'commit_hash': commit.hash,
                    'author_name': commit.author.name,
                    'author_email': commit.author.email,
                    'commit_date': commit.author_date,
                    'message': commit.msg,
                    'files_changed': files_changed,
                    'insertions': insertions,
                    'deletions': deletions,
                    'modified_files': [
                        {
                            'filename': m.filename,
                            'old_path': m.old_path,
                            'new_path': m.new_path,
                            'added_lines': m.added_lines,
                            'deleted_lines': m.deleted_lines,
                            'change_type': m.change_type.name
                        }
                        for m in commit.modified_files
                    ]
                }
                
                commits_data.append(commit_data)
        
        except Exception as e:
            logger.error(f"Error extracting commits: {str(e)}")
            raise
        
        return commits_data
    
    def _store_commits(
        self,
        repo_id: UUID,
        commits_data: list[dict]
    ) -> list[Commit]:
        """
        Store commits in database, handling duplicates gracefully
        
        Args:
            repo_id: Repository UUID
            commits_data: List of commit data dictionaries
            
        Returns:
            List of stored Commit objects
        """
        stored_commits = []
        
        for commit_data in commits_data:
            # Check if commit already exists
            existing = self.db.query(Commit).filter(
                and_(
                    Commit.repo_id == repo_id,
                    Commit.commit_hash == commit_data['commit_hash']
                )
            ).first()
            
            if existing:
                # Skip duplicate
                continue
            
            # Create new commit record
            commit = Commit(
                repo_id=repo_id,
                commit_hash=commit_data['commit_hash'],
                author_name=commit_data['author_name'],
                author_email=commit_data['author_email'],
                commit_date=commit_data['commit_date'],
                message=commit_data['message'],
                files_changed=commit_data['files_changed'],
                insertions=commit_data['insertions'],
                deletions=commit_data['deletions']
            )
            
            self.db.add(commit)
            stored_commits.append(commit)
        
        # Commit all at once
        if stored_commits:
            self.db.commit()
        
        return stored_commits
    
    def _count_unique_files(self, commits_data: list[dict]) -> int:
        """Count unique files across all commits"""
        unique_files = set()
        for commit in commits_data:
            for file in commit.get('modified_files', []):
                if file['new_path']:
                    unique_files.add(file['new_path'])
        return len(unique_files)
    
    def _extract_unique_authors(self, commits_data: list[dict]) -> list[str]:
        """Extract unique author names"""
        authors = set()
        for commit in commits_data:
            authors.add(commit['author_name'])
        return sorted(list(authors))
    
    def _get_date_range(
        self,
        commits_data: list[dict]
    ) -> tuple[datetime, datetime]:
        """Get earliest and latest commit dates"""
        if not commits_data:
            now = datetime.utcnow()
            return (now, now)
        
        dates = [c['commit_date'] for c in commits_data]
        return (min(dates), max(dates))
