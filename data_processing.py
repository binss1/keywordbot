"""
Data processing and URL deduplication for Keyword Bot Project
키워드봇 프로젝트의 데이터 처리 및 URL 중복 제거 모듈
"""

import logging
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

from pyairtable import Api
from pyairtable.exceptions import PyAirtableError

from config import Config
from utils import generate_url_hash, clean_text, categorize_by_domain, handle_api_error
from airtable_service import get_airtable_service

logger = logging.getLogger(__name__)


class AirtableManager:
    """Airtable API 관리 클래스"""
    
    def __init__(self):
        """Airtable API 초기화"""
        self.config = Config.get_airtable_config()
        self.api_key = self.config.get('api_key', '').strip()
        self.base_id = self.config.get('base_id', '').strip()
        
        if not self.api_key or not self.base_id:
            logger.warning("Airtable API credentials not configured")
            self.api = None
        else:
            try:
                self.api = Api(self.api_key)
                logger.info("Airtable API initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Airtable API: {e}")
                self.api = None
    
    def check_url_exists(self, url: str, table_name: str = "SearchResults") -> bool:
        """
        URL이 Airtable에 이미 존재하는지 확인
        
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
    
    def save_search_result(self, result: Dict[str, Any], table_name: str = "SearchResults") -> bool:
        """
        검색 결과를 Airtable에 저장
        
        Args:
            result: 저장할 검색 결과
            table_name: Airtable 테이블 이름
            
        Returns:
            bool: 저장 성공 여부
        """
        if not self.api:
            logger.warning("Airtable API not available, skipping save")
            return False
        
        try:
            # Airtable 레코드 형식으로 변환
            record_data = {
                "Title": result.get('title', ''),
                "URL": result.get('url', ''),
                "Snippet": result.get('snippet', ''),
                "Category": result.get('category', '기타'),
                "Domain": result.get('domain', ''),
                "URL_Hash": result.get('url_hash', ''),
                "Search_Time": result.get('search_time', datetime.now().isoformat()),
                "Keyword": result.get('keyword', ''),
                "Date_Range": result.get('date_range', '')
            }
            
            # Airtable에 레코드 생성
            self.api.table(self.base_id, table_name).create(record_data)
            logger.info(f"Search result saved to Airtable: {result.get('title', 'Unknown')[:50]}...")
            return True
            
        except PyAirtableError as e:
            logger.error(f"Airtable API error saving result: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error saving result: {e}")
            return False
    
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


def filter_duplicate_urls(search_results: List[Dict[str, Any]], 
                         airtable_manager: Optional[AirtableManager] = None) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    검색 결과에서 중복 URL을 필터링
    
    Args:
        search_results: 검색 결과 리스트
        airtable_manager: Airtable 매니저 인스턴스
        
    Returns:
        Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]: (신규 결과, 중복 결과)
    """
    if not search_results:
        return [], []
    
    # Airtable 매니저 초기화
    if airtable_manager is None:
        airtable_manager = AirtableManager()
    
    new_results = []
    duplicate_results = []
    
    logger.info(f"Filtering {len(search_results)} search results for duplicates")
    
    for result in search_results:
        url = result.get('url', '')
        if not url:
            logger.warning("Result without URL found, skipping")
            continue
        
        # URL 중복 확인
        if airtable_manager.check_url_exists(url):
            duplicate_results.append(result)
            logger.debug(f"Duplicate URL found: {url}")
        else:
            new_results.append(result)
            logger.debug(f"New URL found: {url}")
    
    logger.info(f"Filtering complete: {len(new_results)} new, {len(duplicate_results)} duplicates")
    return new_results, duplicate_results


async def process_search_results(search_results: List[Dict[str, Any]], 
                                keyword: str = "", 
                                date_range: str = "",
                                save_to_airtable: bool = True) -> Dict[str, Any]:
    """
    검색 결과를 처리하고 중복을 제거한 후 Airtable에 저장
    
    Args:
        search_results: 검색 결과 리스트
        keyword: 검색 키워드
        date_range: 검색 날짜 범위
        save_to_airtable: Airtable에 저장할지 여부
        
    Returns:
        Dict[str, Any]: 처리된 결과
    """
    try:
        if not search_results:
            return {
                'success': True,
                'total_results': 0,
                'new_results': [],
                'duplicate_results': [],
                'saved_count': 0,
                'processing_time': datetime.now().isoformat()
            }
        
        # 개선된 Airtable 서비스 사용
        airtable_service = get_airtable_service()
        
        if save_to_airtable:
            # Airtable 서비스를 통한 처리 및 저장
            result = await airtable_service.process_and_save_search_results(
                search_results, keyword, date_range
            )
            return result
        else:
            # 저장 없이 중복 체크만 수행
            new_results = []
            duplicate_results = []
            
            for result in search_results:
                if airtable_service.check_url_exists(result.get('url', '')):
                    duplicate_results.append(result)
                else:
                    # 신규 결과에 메타데이터 추가
                    result['keyword'] = keyword
                    result['date_range'] = date_range
                    result['search_time'] = datetime.now().isoformat()
                    result['url_hash'] = generate_url_hash(result.get('url', ''))
                    result['category'] = categorize_by_domain(result.get('url', ''))
                    new_results.append(result)
        
        return {
            'success': True,
            'total_results': len(search_results),
            'new_results': new_results,
            'duplicate_results': duplicate_results,
            'saved_count': saved_count,
            'processing_time': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error processing search results: {e}")
        return handle_api_error(e, "search results processing")


def validate_search_result(result: Dict[str, Any]) -> bool:
    """
    검색 결과 유효성 검사
    
    Args:
        result: 검색 결과 딕셔너리
        
    Returns:
        bool: 유효한 결과인지 여부
    """
    required_fields = ['title', 'url', 'snippet']
    
    for field in required_fields:
        if not result.get(field):
            logger.warning(f"Search result missing required field: {field}")
            return False
    
    # URL 형식 검사
    url = result.get('url', '')
    if not url.startswith(('http://', 'https://')):
        logger.warning(f"Invalid URL format: {url}")
        return False
    
    return True


def clean_search_results(search_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    검색 결과 정리 및 유효성 검사
    
    Args:
        search_results: 원본 검색 결과 리스트
        
    Returns:
        List[Dict[str, Any]]: 정리된 검색 결과 리스트
    """
    cleaned_results = []
    
    for result in search_results:
        if not validate_search_result(result):
            continue
        
        # 텍스트 정리
        cleaned_result = {
            'title': clean_text(result.get('title', ''), 100),
            'snippet': clean_text(result.get('snippet', ''), 200),
            'url': result.get('url', '').strip(),
            'domain': result.get('domain', ''),
            'category': categorize_by_domain(result.get('url', '')),
            'search_time': result.get('search_time', datetime.now().isoformat())
        }
        
        cleaned_results.append(cleaned_result)
    
    logger.info(f"Cleaned {len(cleaned_results)} out of {len(search_results)} search results")
    return cleaned_results


# 전역 Airtable 매니저 인스턴스
airtable_manager = AirtableManager()


def get_airtable_manager() -> AirtableManager:
    """
    전역 Airtable 매니저 인스턴스 반환
    
    Returns:
        AirtableManager: Airtable 매니저 인스턴스
    """
    return airtable_manager


if __name__ == "__main__":
    # 테스트 실행
    print("Testing data processing module...")
    
    # 샘플 검색 결과
    sample_results = [
        {
            'title': 'AI 기술 동향',
            'snippet': '인공지능 기술의 최신 동향에 대해 알아보세요.',
            'url': 'https://example.com/ai-trends',
            'domain': 'example.com',
            'search_time': datetime.now().isoformat()
        },
        {
            'title': '머신러닝 가이드',
            'snippet': '머신러닝을 시작하는 방법을 설명합니다.',
            'url': 'https://example.com/ml-guide',
            'domain': 'example.com',
            'search_time': datetime.now().isoformat()
        }
    ]
    
    # 검색 결과 처리 테스트
    processed = process_search_results(sample_results, "AI", "7일", save_to_airtable=False)
    print(f"Processing result: {processed}")
    
    # URL 중복 확인 테스트
    test_url = "https://example.com/test"
    exists = airtable_manager.check_url_exists(test_url)
    print(f"URL exists check: {test_url} -> {exists}")
