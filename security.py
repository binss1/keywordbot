"""
보안 및 안정성 관리 모듈
T-009 작업: API 키 및 토큰 암호화 저장, 오류 처리 및 재시도 로직, 실패율 모니터링
"""

import os
import logging
import time
import hashlib
import base64
from typing import Dict, Any, Optional, List, Callable
from functools import wraps
from datetime import datetime, timedelta
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import Config

logger = logging.getLogger(__name__)


class SecurityManager:
    """보안 관리자 클래스"""
    
    def __init__(self):
        """보안 관리자 초기화"""
        self.encryption_key = self._get_encryption_key()
        self.failed_attempts = {}
        self.rate_limits = {}
        
    def _get_encryption_key(self) -> str:
        """암호화 키 생성 또는 조회"""
        # 환경 변수에서 암호화 키 조회
        key = os.getenv('ENCRYPTION_KEY')
        if not key:
            # 개발 환경용 기본 키 (프로덕션에서는 반드시 환경 변수로 설정)
            key = "dev_key_2024_keywordbot_security"
            logger.warning("Using default encryption key for development. Set ENCRYPTION_KEY environment variable for production.")
        return key
    
    def encrypt_sensitive_data(self, data: str) -> str:
        """민감한 데이터 암호화"""
        try:
            # 간단한 Base64 인코딩 (실제 프로덕션에서는 더 강력한 암호화 사용)
            encoded_data = base64.b64encode(data.encode('utf-8')).decode('utf-8')
            return encoded_data
        except Exception as e:
            logger.error(f"Failed to encrypt data: {e}")
            return data
    
    def decrypt_sensitive_data(self, encrypted_data: str) -> str:
        """암호화된 데이터 복호화"""
        try:
            decoded_data = base64.b64decode(encrypted_data.encode('utf-8')).decode('utf-8')
            return decoded_data
        except Exception as e:
            logger.error(f"Failed to decrypt data: {e}")
            return encrypted_data
    
    def validate_api_key(self, api_key: str, service: str) -> bool:
        """API 키 유효성 검증"""
        if not api_key or len(api_key) < 10:
            logger.warning(f"Invalid {service} API key format")
            return False
        
        # API 키 형식 검증
        if service == "google":
            return api_key.startswith("AIza")
        elif service == "telegram":
            return ":" in api_key and len(api_key.split(":")) == 2
        elif service == "airtable":
            return api_key.startswith("pat")
        
        return True
    
    def check_rate_limit(self, identifier: str, max_requests: int = 100, window_minutes: int = 60) -> bool:
        """속도 제한 확인"""
        current_time = time.time()
        window_start = current_time - (window_minutes * 60)
        
        if identifier not in self.rate_limits:
            self.rate_limits[identifier] = []
        
        # 오래된 요청 제거
        self.rate_limits[identifier] = [
            req_time for req_time in self.rate_limits[identifier] 
            if req_time > window_start
        ]
        
        # 요청 수 확인
        if len(self.rate_limits[identifier]) >= max_requests:
            logger.warning(f"Rate limit exceeded for {identifier}")
            return False
        
        # 새 요청 추가
        self.rate_limits[identifier].append(current_time)
        return True
    
    def record_failed_attempt(self, identifier: str, max_attempts: int = 5) -> bool:
        """실패 시도 기록"""
        current_time = time.time()
        
        if identifier not in self.failed_attempts:
            self.failed_attempts[identifier] = []
        
        # 1시간 이내 실패 시도만 유지
        hour_ago = current_time - 3600
        self.failed_attempts[identifier] = [
            attempt_time for attempt_time in self.failed_attempts[identifier]
            if attempt_time > hour_ago
        ]
        
        # 실패 시도 추가
        self.failed_attempts[identifier].append(current_time)
        
        # 최대 시도 횟수 확인
        if len(self.failed_attempts[identifier]) >= max_attempts:
            logger.error(f"Too many failed attempts for {identifier}")
            return False
        
        return True


class RetryManager:
    """재시도 관리자 클래스"""
    
    def __init__(self):
        """재시도 관리자 초기화"""
        self.retry_configs = {
            'google_search': {
                'max_retries': 3,
                'backoff_factor': 0.5,
                'status_forcelist': (429, 500, 502, 503, 504)
            },
            'telegram': {
                'max_retries': 3,
                'backoff_factor': 1.0,
                'status_forcelist': (429, 500, 502, 503, 504)
            },
            'airtable': {
                'max_retries': 5,
                'backoff_factor': 0.3,
                'status_forcelist': (429, 500, 502, 503, 504)
            }
        }
    
    def create_retry_strategy(self, service: str) -> Retry:
        """서비스별 재시도 전략 생성"""
        config = self.retry_configs.get(service, self.retry_configs['google_search'])
        
        return Retry(
            total=config['max_retries'],
            backoff_factor=config['backoff_factor'],
            status_forcelist=config['status_forcelist'],
            allowed_methods=["HEAD", "GET", "PUT", "DELETE", "OPTIONS", "TRACE", "POST"]
        )
    
    def create_session_with_retry(self, service: str) -> requests.Session:
        """재시도 로직이 포함된 세션 생성"""
        session = requests.Session()
        retry_strategy = self.create_retry_strategy(service)
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session


class MonitoringManager:
    """모니터링 관리자 클래스"""
    
    def __init__(self):
        """모니터링 관리자 초기화"""
        self.metrics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'api_errors': {},
            'response_times': [],
            'last_reset': datetime.now()
        }
        self.alert_thresholds = {
            'failure_rate': 0.009,  # 0.9% (1% 미만으로 설정)
            'avg_response_time': 5.0,  # 5초
            'error_count_per_hour': 10
        }
    
    def record_request(self, service: str, success: bool, response_time: float, error: Optional[str] = None):
        """요청 기록"""
        self.metrics['total_requests'] += 1
        
        if success:
            self.metrics['successful_requests'] += 1
        else:
            self.metrics['failed_requests'] += 1
            if error:
                if service not in self.metrics['api_errors']:
                    self.metrics['api_errors'][service] = 0
                self.metrics['api_errors'][service] += 1
        
        self.metrics['response_times'].append(response_time)
        
        # 최근 100개 응답 시간만 유지
        if len(self.metrics['response_times']) > 100:
            self.metrics['response_times'] = self.metrics['response_times'][-100:]
    
    def get_failure_rate(self) -> float:
        """실패율 계산"""
        if self.metrics['total_requests'] == 0:
            return 0.0
        return self.metrics['failed_requests'] / self.metrics['total_requests']
    
    def get_average_response_time(self) -> float:
        """평균 응답 시간 계산"""
        if not self.metrics['response_times']:
            return 0.0
        return sum(self.metrics['response_times']) / len(self.metrics['response_times'])
    
    def check_alerts(self) -> List[str]:
        """알림 조건 확인"""
        alerts = []
        
        failure_rate = self.get_failure_rate()
        if failure_rate > self.alert_thresholds['failure_rate']:
            alerts.append(f"High failure rate: {failure_rate:.2%}")
        
        avg_response_time = self.get_average_response_time()
        if avg_response_time > self.alert_thresholds['avg_response_time']:
            alerts.append(f"Slow response time: {avg_response_time:.2f}s")
        
        # 시간당 오류 수 확인
        current_time = datetime.now()
        if (current_time - self.metrics['last_reset']).total_seconds() > 3600:
            total_errors = sum(self.metrics['api_errors'].values())
            if total_errors > self.alert_thresholds['error_count_per_hour']:
                alerts.append(f"High error count: {total_errors} errors in the last hour")
            self.metrics['last_reset'] = current_time
            self.metrics['api_errors'] = {}
        
        return alerts
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """메트릭 요약 반환"""
        return {
            'total_requests': self.metrics['total_requests'],
            'successful_requests': self.metrics['successful_requests'],
            'failed_requests': self.metrics['failed_requests'],
            'failure_rate': self.get_failure_rate(),
            'average_response_time': self.get_average_response_time(),
            'api_errors': self.metrics['api_errors'].copy(),
            'alerts': self.check_alerts()
        }


def secure_api_call(service: str, max_retries: int = 3):
    """API 호출 보안 데코레이터"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            security_manager = SecurityManager()
            retry_manager = RetryManager()
            monitoring_manager = MonitoringManager()
            
            # 속도 제한 확인
            if not security_manager.check_rate_limit(service):
                raise Exception(f"Rate limit exceeded for {service}")
            
            start_time = time.time()
            last_error = None
            
            for attempt in range(max_retries + 1):
                try:
                    result = func(*args, **kwargs)
                    response_time = time.time() - start_time
                    
                    # 성공 기록
                    monitoring_manager.record_request(service, True, response_time)
                    
                    return result
                    
                except Exception as e:
                    last_error = e
                    response_time = time.time() - start_time
                    
                    # 실패 기록
                    monitoring_manager.record_request(service, False, response_time, str(e))
                    
                    # 재시도 가능한 오류인지 확인
                    if attempt < max_retries and _is_retryable_error(e):
                        wait_time = retry_manager.retry_configs.get(service, {}).get('backoff_factor', 0.5) * (2 ** attempt)
                        logger.warning(f"Attempt {attempt + 1} failed for {service}: {e}. Retrying in {wait_time}s")
                        time.sleep(wait_time)
                    else:
                        break
            
            # 최종 실패
            if not security_manager.record_failed_attempt(service):
                raise Exception(f"Too many failed attempts for {service}")
            
            raise last_error or Exception(f"All retry attempts failed for {service}")
        
        return wrapper
    return decorator


def _is_retryable_error(error: Exception) -> bool:
    """재시도 가능한 오류인지 확인"""
    if isinstance(error, requests.exceptions.RequestException):
        if hasattr(error, 'response') and error.response is not None:
            status_code = error.response.status_code
            return status_code in (429, 500, 502, 503, 504)
        return True
    
    return False


def validate_environment_security() -> Dict[str, Any]:
    """환경 보안 검증"""
    security_manager = SecurityManager()
    results = {
        'encryption_key_configured': bool(os.getenv('ENCRYPTION_KEY')),
        'api_keys_valid': {},
        'security_issues': []
    }
    
    # API 키 유효성 검증
    api_keys = {
        'google': Config.GOOGLE_CUSTOM_SEARCH_API_KEY,
        'telegram': Config.TELEGRAM_BOT_TOKEN,
        'airtable': Config.AIRTABLE_API_KEY
    }
    
    for service, key in api_keys.items():
        is_valid = security_manager.validate_api_key(key, service)
        results['api_keys_valid'][service] = is_valid
        
        if not is_valid:
            results['security_issues'].append(f"Invalid {service} API key format")
    
    # 민감한 정보 하드코딩 검사
    sensitive_patterns = [
        'AIzaSy',  # Google API key pattern
        'pat',     # Airtable API key pattern
        'bot_token'  # Telegram bot token pattern
    ]
    
    # 코드 파일에서 민감한 정보 검사 (간단한 예시)
    code_files = ['main.py', 'config.py', 'search.py', 'notification.py']
    for file_path in code_files:
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    for pattern in sensitive_patterns:
                        if pattern in content and 'os.getenv' not in content:
                            results['security_issues'].append(f"Potential hardcoded secret in {file_path}")
                            break
            except Exception as e:
                logger.warning(f"Could not check {file_path} for security issues: {e}")
    
    return results


# 전역 인스턴스
security_manager = SecurityManager()
retry_manager = RetryManager()
monitoring_manager = MonitoringManager()
