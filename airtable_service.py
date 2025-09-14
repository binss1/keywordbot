"""
Airtable 데이터 저장 및 중복 체크 자동화 서비스
T-007 작업: 검색 결과를 Airtable에 저장하고 저장 전 URL 중복 체크 자동화
"""

import asyncio
import logging
import time
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

from pyairtable import Api
from pyairtable.exceptions import PyAirtableError

from config import Config
from utils import generate_url_hash, clean_text, categorize_by_domain
from security import secure_api_call, retry_manager, monitoring_manager

logger = logging.getLogger(__name__)


class SaveStatus(Enum):
    """저장 상태"""
    PENDING = "pending"
    SAVING = "saving"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"
    DUPLICATE = "duplicate"


@dataclass
class SaveTask:
    """저장 작업"""
    result: Dict[str, Any]
    table_name: str = "SearchResults"
    retry_count: int = 0
    max_retries: int = 3
    status: SaveStatus = SaveStatus.PENDING
    created_at: datetime = None
    saved_at: Optional[datetime] = None
    error_message: Optional[str] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()


class AirtableService:
    """Airtable 데이터 저장 및 중복 체크 자동화 서비스"""
    
    def __init__(self):
        """Airtable 서비스 초기화"""
        self.config = Config.get_airtable_config()
        self.personal_access_token = self.config.get('personal_access_token', '').strip()
        self.base_id = self.config.get('base_id', '').strip()
        
        if not self.personal_access_token or not self.base_id:
            logger.warning("Airtable API credentials not configured")
            self.api = None
        else:
            try:
                self.api = Api(self.personal_access_token)
                logger.info("Airtable service initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Airtable API: {e}")
                self.api = None
        
        # 저장 통계
        self.stats = {
            'total_saved': 0,
            'total_failed': 0,
            'total_duplicates': 0,
            'total_retries': 0,
            'avg_save_time': 0.0,
            'last_save_time': None
        }
    
    def check_url_exists(self, url: str, table_name: str = "SearchResults") -> bool:
        """
        URL이 Airtable에 이미 존재하는지 확인 (개선된 버전)
        
        Args:
            url: 확인할 URL
            table_name: Airtable 테이블 이름
            
        Returns:
            bool: URL이 존재하면 True, 그렇지 않으면 False
        """
        if not self.api:
            logger.warning("Airtable API not available, assuming URL is new")
            return False
        
        try:
            # URL 해시 생성
            url_hash = generate_url_hash(url)
            
            # Airtable에서 URL 해시로 검색
            records = self.api.table(self.base_id, table_name).all(
                formula=f"{{URL_Hash}} = '{url_hash}'"
            )
            
            exists = len(records) > 0
            logger.debug(f"URL existence check: {url} -> {exists}")
            return exists
            
        except PyAirtableError as e:
            logger.error(f"Airtable API error checking URL existence: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error checking URL existence: {e}")
            return False
    
    @secure_api_call('airtable')
    async def save_search_result(self, result: Dict[str, Any], 
                               table_name: str = "SearchResults") -> bool:
        """
        검색 결과를 Airtable에 저장 (보안 및 재시도 로직 적용)
        
        Args:
            result: 저장할 검색 결과
            table_name: Airtable 테이블 이름
            
        Returns:
            bool: 저장 성공 여부
        """
        if not self.api:
            logger.warning("Airtable API not available, skipping save")
            return False
        
        task = SaveTask(result=result, table_name=table_name)
        return await self._save_search_result_task(task)
    
    async def save_bulk_search_results(self, results: List[Dict[str, Any]], 
                                     table_name: str = "SearchResults") -> Dict[str, Any]:
        """
        대량 검색 결과를 Airtable에 저장
        
        Args:
            results: 저장할 검색 결과 리스트
            table_name: Airtable 테이블 이름
            
        Returns:
            Dict[str, Any]: 저장 결과 통계
        """
        if not self.api:
            logger.error("Airtable API not available")
            return {'success': False, 'error': 'API not available'}
        
        if not results:
            return {'success': True, 'message': 'No results to save', 'saved_count': 0}
        
        start_time = time.time()
        tasks = []
        
        # 저장 작업 생성
        for result in results:
            task = SaveTask(result=result, table_name=table_name)
            tasks.append(task)
        
        # 병렬 저장 실행
        results = await self._save_results_parallel(tasks)
        
        # 통계 계산
        end_time = time.time()
        total_time = end_time - start_time
        
        success_count = sum(1 for result in results if result['success'])
        failed_count = sum(1 for result in results if not result['success'])
        duplicate_count = sum(1 for result in results if result.get('status') == 'duplicate')
        
        # 통계 업데이트
        self.stats['total_saved'] += success_count
        self.stats['total_failed'] += failed_count
        self.stats['total_duplicates'] += duplicate_count
        self.stats['avg_save_time'] = total_time / len(results) if results else 0
        self.stats['last_save_time'] = datetime.now()
        
        return {
            'success': True,
            'total_results': len(results),
            'saved_count': success_count,
            'failed_count': failed_count,
            'duplicate_count': duplicate_count,
            'total_time': total_time,
            'avg_save_time_per_result': total_time / len(results) if results else 0,
            'results': results
        }
    
    async def process_and_save_search_results(self, search_results: List[Dict[str, Any]], 
                                            keyword: str, date_range: str = "",
                                            table_name: str = "SearchResults") -> Dict[str, Any]:
        """
        검색 결과를 처리하고 Airtable에 저장 (중복 체크 포함)
        
        Args:
            search_results: 검색 결과 리스트
            keyword: 검색 키워드
            date_range: 검색 날짜 범위
            table_name: Airtable 테이블 이름
            
        Returns:
            Dict[str, Any]: 처리 및 저장 결과
        """
        if not search_results:
            return {'success': True, 'message': 'No results to process', 'new_results': [], 'duplicate_results': []}
        
        start_time = time.time()
        
        # 중복 체크 및 분류
        new_results = []
        duplicate_results = []
        
        for result in search_results:
            # URL 중복 체크
            if self.check_url_exists(result.get('url', ''), table_name):
                duplicate_results.append(result)
                logger.debug(f"Duplicate URL found: {result.get('url', '')}")
            else:
                # 신규 결과에 메타데이터 추가
                result['keyword'] = keyword
                result['date_range'] = date_range
                result['search_time'] = datetime.now().isoformat()
                result['url_hash'] = generate_url_hash(result.get('url', ''))
                result['category'] = categorize_by_domain(result.get('url', ''))
                new_results.append(result)
        
        # 신규 결과 저장
        save_result = None
        if new_results:
            save_result = await self.save_bulk_search_results(new_results, table_name)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        return {
            'success': True,
            'total_results': len(search_results),
            'new_results': new_results,
            'duplicate_results': duplicate_results,
            'saved_count': save_result.get('saved_count', 0) if save_result else 0,
            'processing_time': total_time,
            'duplicate_rate': len(duplicate_results) / len(search_results) * 100 if search_results else 0
        }
    
    async def _save_search_result_task(self, task: SaveTask) -> bool:
        """
        개별 저장 작업 실행
        
        Args:
            task: 저장 작업
            
        Returns:
            bool: 저장 성공 여부
        """
        if not self.api:
            return False
        
        task.status = SaveStatus.SAVING
        
        try:
            # 중복 체크
            if self.check_url_exists(task.result.get('url', ''), task.table_name):
                task.status = SaveStatus.DUPLICATE
                logger.debug(f"Duplicate URL, skipping save: {task.result.get('url', '')}")
                return False
            
            # Airtable 레코드 형식으로 변환
            record_data = self._format_record_data(task.result)
            
            # Airtable에 레코드 생성
            self.api.table(self.base_id, task.table_name).create(record_data)
            
            task.status = SaveStatus.SUCCESS
            task.saved_at = datetime.now()
            
            logger.info(f"Search result saved to Airtable: {task.result.get('title', 'Unknown')[:50]}...")
            return True
            
        except PyAirtableError as e:
            # Airtable API 오류 - 재시도
            task.status = SaveStatus.RETRYING
            task.retry_count += 1
            
            if task.retry_count <= task.max_retries:
                wait_time = min(2 ** task.retry_count, 60)  # 지수 백오프, 최대 60초
                logger.warning(f"Airtable API error, retrying in {wait_time} seconds (attempt {task.retry_count}): {e}")
                await asyncio.sleep(wait_time)
                return await self._save_search_result_task(task)
            else:
                task.status = SaveStatus.FAILED
                task.error_message = f"Airtable API error after {task.max_retries} retries: {e}"
                logger.error(task.error_message)
                return False
                
        except Exception as e:
            # 예상치 못한 오류
            task.status = SaveStatus.FAILED
            task.error_message = f"Unexpected error: {e}"
            logger.error(task.error_message)
            return False
    
    async def _save_results_parallel(self, tasks: List[SaveTask]) -> List[Dict[str, Any]]:
        """
        병렬 저장 실행
        
        Args:
            tasks: 저장 작업 리스트
            
        Returns:
            List[Dict[str, Any]]: 저장 결과 리스트
        """
        # 세마포어로 동시 저장 수 제한 (Airtable API 제한 고려)
        semaphore = asyncio.Semaphore(3)  # 최대 3개 동시 저장
        
        async def save_with_semaphore(task):
            async with semaphore:
                success = await self._save_search_result_task(task)
                return {
                    'success': success,
                    'title': task.result.get('title', 'Unknown'),
                    'url': task.result.get('url', ''),
                    'status': task.status.value,
                    'retry_count': task.retry_count,
                    'error_message': task.error_message
                }
        
        # 병렬 실행
        results = await asyncio.gather(*[save_with_semaphore(task) for task in tasks], return_exceptions=True)
        
        # 예외 처리
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    'success': False,
                    'title': tasks[i].result.get('title', 'Unknown'),
                    'url': tasks[i].result.get('url', ''),
                    'status': 'failed',
                    'retry_count': 0,
                    'error_message': str(result)
                })
            else:
                processed_results.append(result)
        
        return processed_results
    
    def _format_record_data(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        검색 결과를 Airtable 레코드 형식으로 변환
        
        Args:
            result: 검색 결과
            
        Returns:
            Dict[str, Any]: Airtable 레코드 데이터
        """
        return {
            "Title": clean_text(result.get('title', ''), 200),
            "URL": result.get('url', ''),
            "Snippet": clean_text(result.get('snippet', ''), 500),
            "Category": result.get('category', '기타'),
            "Domain": result.get('domain', ''),
            "URL_Hash": result.get('url_hash', ''),
            "Search_Time": result.get('search_time', datetime.now().isoformat()),
            "Keyword": result.get('keyword', ''),
            "Date_Range": result.get('date_range', ''),
            "Created_At": datetime.now().isoformat()
        }
    
    def get_existing_urls(self, table_name: str = "SearchResults", limit: int = 1000) -> List[str]:
        """
        Airtable에서 기존 URL 목록 조회
        
        Args:
            table_name: Airtable 테이블 이름
            limit: 조회할 최대 레코드 수
            
        Returns:
            List[str]: 기존 URL 목록
        """
        if not self.api:
            logger.warning("Airtable API not available, returning empty list")
            return []
        
        try:
            records = self.api.table(self.base_id, table_name).all(max_records=limit)
            urls = [record.get('fields', {}).get('URL', '') for record in records]
            urls = [url for url in urls if url]  # 빈 URL 제거
            
            logger.info(f"Retrieved {len(urls)} existing URLs from Airtable")
            return urls
            
        except PyAirtableError as e:
            logger.error(f"Airtable API error retrieving URLs: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error retrieving URLs: {e}")
            return []
    
    def get_stats(self) -> Dict[str, Any]:
        """
        저장 통계 조회
        
        Returns:
            Dict[str, Any]: 저장 통계
        """
        return self.stats.copy()
    
    def reset_stats(self):
        """통계 초기화"""
        self.stats = {
            'total_saved': 0,
            'total_failed': 0,
            'total_duplicates': 0,
            'total_retries': 0,
            'avg_save_time': 0.0,
            'last_save_time': None
        }


# 전역 Airtable 서비스 인스턴스
airtable_service = AirtableService()


def get_airtable_service() -> AirtableService:
    """
    전역 Airtable 서비스 인스턴스 반환
    
    Returns:
        AirtableService: Airtable 서비스 인스턴스
    """
    return airtable_service


if __name__ == "__main__":
    # 테스트 실행
    async def test_airtable_service():
        print("Testing Airtable service...")
        
        service = get_airtable_service()
        
        # 단일 결과 저장 테스트
        test_result = {
            'title': '테스트 제목',
            'url': 'https://example.com/test',
            'snippet': '테스트 스니펫입니다.',
            'domain': 'example.com'
        }
        
        success = await service.save_search_result(test_result)
        print(f"Single save test: {success}")
        
        # 통계 조회
        stats = service.get_stats()
        print(f"Service stats: {stats}")
    
    # asyncio.run(test_airtable_service())
