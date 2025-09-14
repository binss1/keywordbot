"""
Google Custom Search API integration for Keyword Bot Project
키워드봇 프로젝트의 구글 커스텀 검색 API 연동 모듈
"""

import logging
import time
import requests
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from urllib.parse import urlencode

from config import Config
from utils import (
    clean_text, categorize_by_domain, generate_url_hash,
    handle_api_error, log_function_call
)
from security import secure_api_call, retry_manager, monitoring_manager

logger = logging.getLogger(__name__)


class GoogleCustomSearch:
    """Google Custom Search API 클래스"""
    
    def __init__(self):
        """Google Custom Search API 초기화"""
        self.config = Config.get_google_search_config()
        self.api_key = self.config.get('api_key', '').strip()
        self.engine_id = self.config.get('engine_id', '').strip()
        self.base_url = "https://www.googleapis.com/customsearch/v1"
        
        # API 제한 설정
        self.daily_quota = 100  # 일일 쿼터 (무료)
        self.requests_per_second = 1  # 초당 요청 수 제한
        self.last_request_time = 0
        
        if not self.api_key or not self.engine_id:
            logger.warning("Google Custom Search API credentials not configured")
    
    def _rate_limit(self) -> None:
        """API 요청 속도 제한"""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        
        if time_since_last_request < (1.0 / self.requests_per_second):
            sleep_time = (1.0 / self.requests_per_second) - time_since_last_request
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _build_search_url(self, query: str, **kwargs) -> str:
        """
        검색 URL 구성
        
        Args:
            query: 검색 쿼리
            **kwargs: 추가 검색 파라미터
            
        Returns:
            str: 완성된 검색 URL
        """
        params = {
            'key': self.api_key,
            'cx': self.engine_id,
            'q': query,
            'num': kwargs.get('num', Config.MAX_SEARCH_RESULTS),
            'start': kwargs.get('start', 1),
            'safe': 'off',
            'lr': 'lang_ko',  # 한국어 검색
            'gl': 'kr',  # 한국 지역
        }
        
        # 날짜 범위 설정
        if 'date_restrict' in kwargs:
            params['dateRestrict'] = kwargs['date_restrict']
        
        # 사이트 제한
        if 'site_search' in kwargs:
            params['siteSearch'] = kwargs['site_search']
        
        # 파일 타입 제한
        if 'file_type' in kwargs:
            params['fileType'] = kwargs['file_type']
        
        query_string = urlencode(params)
        return f"{self.base_url}?{query_string}"
    
    def _parse_search_response(self, response_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        검색 응답 파싱
        
        Args:
            response_data: API 응답 데이터
            
        Returns:
            List[Dict[str, Any]]: 파싱된 검색 결과
        """
        results = []
        
        if 'items' not in response_data:
            logger.info("No search results found")
            return results
        
        for item in response_data['items']:
            try:
                # 기본 정보 추출
                title = item.get('title', '')
                snippet = item.get('snippet', '')
                url = item.get('link', '')
                
                # URL 해시 생성 (중복 확인용)
                url_hash = generate_url_hash(url)
                
                # 도메인 추출 및 카테고리 분류
                domain = item.get('displayLink', '')
                category = categorize_by_domain(url)
                
                # 텍스트 정리
                clean_title = clean_text(title, 100)
                clean_snippet = clean_text(snippet, 200)
                
                result = {
                    'title': clean_title,
                    'snippet': clean_snippet,
                    'url': url,
                    'url_hash': url_hash,
                    'domain': domain,
                    'category': category,
                    'search_time': datetime.now().isoformat(),
                    'original_title': title,
                    'original_snippet': snippet
                }
                
                results.append(result)
                
            except Exception as e:
                logger.error(f"Error parsing search result item: {e}")
                continue
        
        return results
    
    def search(self, keyword: str, date_range: str = "", max_results: int = None) -> Dict[str, Any]:
        """
        키워드 검색 실행
        
        Args:
            keyword: 검색 키워드
            date_range: 날짜 범위 (YYYYMMDD~YYYYMMDD 또는 N일)
            max_results: 최대 결과 수
            
        Returns:
            Dict[str, Any]: 검색 결과
        """
        log_function_call('search', keyword=keyword, date_range=date_range, max_results=max_results)
        
        if not self.api_key or not self.engine_id:
            return handle_api_error(
                Exception("Google Custom Search API credentials not configured"),
                "search initialization"
            )
        
        try:
            # 검색 쿼리 구성
            search_query = self._build_search_query(keyword, date_range)
            
            # 검색 파라미터 설정
            search_params = {
                'num': max_results or Config.MAX_SEARCH_RESULTS,
                'start': 1
            }
            
            # 날짜 제한 설정
            if date_range:
                date_restrict = self._parse_date_restrict(date_range)
                if date_restrict:
                    search_params['dateRestrict'] = date_restrict
            
            # API 요청 실행
            results = self._execute_search(search_query, search_params)
            
            return {
                'success': True,
                'keyword': keyword,
                'date_range': date_range,
                'total_results': len(results),
                'results': results,
                'search_time': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Search failed for keyword '{keyword}': {e}")
            return handle_api_error(e, f"search for keyword '{keyword}'")
    
    def _build_search_query(self, keyword: str, date_range: str) -> str:
        """
        검색 쿼리 구성
        
        Args:
            keyword: 검색 키워드
            date_range: 날짜 범위
            
        Returns:
            str: 구성된 검색 쿼리
        """
        # 키워드 정리
        clean_keyword = keyword.strip()
        
        # 간단한 쿼리로 시작 (복잡한 사이트 필터 제거)
        # 필요시 나중에 사이트 필터를 추가할 수 있음
        return clean_keyword
    
    def _parse_date_restrict(self, date_range: str) -> Optional[str]:
        """
        날짜 범위를 Google Custom Search API 형식으로 변환
        
        Args:
            date_range: 날짜 범위 문자열
            
        Returns:
            Optional[str]: API 형식의 날짜 제한
        """
        if not date_range:
            return None
        
        try:
            # N일 형식 처리
            if date_range.endswith('일'):
                days = int(date_range[:-1])
                return f'd{days}'
            
            # YYYYMMDD~YYYYMMDD 형식 처리
            if '~' in date_range:
                start_str, end_str = date_range.split('~', 1)
                start_date = datetime.strptime(start_str.strip(), '%Y%m%d')
                end_date = datetime.strptime(end_str.strip(), '%Y%m%d')
                
                # Google Custom Search API는 날짜 범위를 직접 지원하지 않으므로
                # 최근 날짜로 제한
                days_diff = (datetime.now() - start_date).days
                return f'd{days_diff}' if days_diff > 0 else 'd1'
            
            return None
            
        except Exception as e:
            logger.error(f"Error parsing date range '{date_range}': {e}")
            return None
    
    @secure_api_call('google_search')
    def _execute_search(self, query: str, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        실제 검색 API 호출 실행 (보안 및 재시도 로직 적용)
        
        Args:
            query: 검색 쿼리
            params: 검색 파라미터
            
        Returns:
            List[Dict[str, Any]]: 검색 결과
        """
        # 속도 제한 적용
        self._rate_limit()
        
        # 검색 URL 구성
        search_url = self._build_search_url(query, **params)
        
        logger.info(f"Executing search: {query}")
        
        # 재시도 로직이 포함된 세션 사용
        session = retry_manager.create_session_with_retry('google_search')
        
        try:
            # API 요청 실행
            response = session.get(
                search_url,
                timeout=Config.SEARCH_TIMEOUT,
                headers={
                    'User-Agent': 'KeywordBot/1.0 (https://github.com/keywordbot)'
                }
            )
            
            response.raise_for_status()
            response_data = response.json()
            
            # 응답 파싱
            results = self._parse_search_response(response_data)
            
            logger.info(f"Search completed: {len(results)} results found")
            return results
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise Exception(f"Google Custom Search API request failed: {e}")
        
        except Exception as e:
            logger.error(f"Search execution failed: {e}")
            raise
    
    def get_quota_info(self) -> Dict[str, Any]:
        """
        API 쿼터 정보 조회
        
        Returns:
            Dict[str, Any]: 쿼터 정보
        """
        return {
            'daily_quota': self.daily_quota,
            'requests_per_second': self.requests_per_second,
            'last_request_time': self.last_request_time
        }


# 전역 검색 인스턴스
google_search = GoogleCustomSearch()


def search_keyword(keyword: str, date_range: str = "", max_results: int = None) -> Dict[str, Any]:
    """
    키워드 검색 실행 함수
    
    Args:
        keyword: 검색 키워드
        date_range: 날짜 범위
        max_results: 최대 결과 수
        
    Returns:
        Dict[str, Any]: 검색 결과
    """
    return google_search.search(keyword, date_range, max_results)


def get_search_quota_info() -> Dict[str, Any]:
    """
    검색 API 쿼터 정보 조회
    
    Returns:
        Dict[str, Any]: 쿼터 정보
    """
    return google_search.get_quota_info()


if __name__ == "__main__":
    # 검색 테스트
    test_keyword = "AI 신기술"
    test_date_range = "7일"
    
    print(f"Testing search for keyword: {test_keyword}")
    print(f"Date range: {test_date_range}")
    
    result = search_keyword(test_keyword, test_date_range)
    
    if result.get('success'):
        print(f"Search successful: {result['total_results']} results found")
        for i, item in enumerate(result['results'][:3], 1):
            print(f"\n{i}. {item['title']}")
            print(f"   Category: {item['category']}")
            print(f"   URL: {item['url']}")
    else:
        print(f"Search failed: {result.get('message', 'Unknown error')}")
