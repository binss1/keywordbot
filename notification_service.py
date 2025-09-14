"""
Telegram 실시간 알림 전송 서비스
T-006 작업: 신규 검색 결과를 실시간으로 Telegram 전송
"""

import asyncio
import logging
import time
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from telegram import Bot
from telegram.error import TelegramError, RetryAfter, NetworkError, TimedOut

from config import Config
from utils import format_search_result_for_telegram, format_telegram_message
from security import secure_api_call, retry_manager, monitoring_manager

logger = logging.getLogger(__name__)


class NotificationStatus(Enum):
    """알림 전송 상태"""
    PENDING = "pending"
    SENDING = "sending"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class NotificationTask:
    """알림 전송 작업"""
    chat_id: str
    message: str
    parse_mode: Optional[str] = None
    disable_web_page_preview: bool = True
    retry_count: int = 0
    max_retries: int = 3
    status: NotificationStatus = NotificationStatus.PENDING
    created_at: datetime = None
    sent_at: Optional[datetime] = None
    error_message: Optional[str] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()


class TelegramNotificationService:
    """Telegram 실시간 알림 전송 서비스"""
    
    def __init__(self):
        """알림 서비스 초기화"""
        self.config = Config.get_telegram_config()
        self.bot_token = self.config.get('bot_token', '').strip()
        
        if not self.bot_token:
            logger.warning("Telegram bot token not configured")
            self.bot = None
        else:
            try:
                self.bot = Bot(token=self.bot_token)
                logger.info("Telegram notification service initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Telegram bot: {e}")
                self.bot = None
        
        # 전송 통계
        self.stats = {
            'total_sent': 0,
            'total_failed': 0,
            'total_retries': 0,
            'avg_delay': 0.0,
            'last_send_time': None
        }
        
        # 전송 큐
        self.notification_queue = asyncio.Queue()
        self.is_processing = False
    
    @secure_api_call('telegram')
    async def send_notification(self, chat_id: str, message: str, 
                              parse_mode: str = 'Markdown',
                              disable_web_page_preview: bool = True) -> bool:
        """
        단일 알림 전송 (보안 및 재시도 로직 적용)
        
        Args:
            chat_id: 채팅 ID
            message: 전송할 메시지
            parse_mode: 파싱 모드
            disable_web_page_preview: 웹 페이지 미리보기 비활성화
            
        Returns:
            bool: 전송 성공 여부
        """
        if not self.bot:
            logger.error("Telegram bot not available")
            return False
        
        task = NotificationTask(
            chat_id=chat_id,
            message=message,
            parse_mode=parse_mode,
            disable_web_page_preview=disable_web_page_preview
        )
        
        return await self._send_notification_task(task)
    
    async def send_bulk_notifications(self, notifications: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        대량 알림 전송
        
        Args:
            notifications: 알림 리스트 [{'chat_id': str, 'message': str, ...}]
            
        Returns:
            Dict[str, Any]: 전송 결과 통계
        """
        if not self.bot:
            logger.error("Telegram bot not available")
            return {'success': False, 'error': 'Bot not available'}
        
        start_time = time.time()
        tasks = []
        
        # 알림 작업 생성
        for notification in notifications:
            task = NotificationTask(
                chat_id=notification.get('chat_id', ''),
                message=notification.get('message', ''),
                parse_mode=notification.get('parse_mode', 'Markdown'),
                disable_web_page_preview=notification.get('disable_web_page_preview', True)
            )
            tasks.append(task)
        
        # 병렬 전송 실행
        results = await self._send_notifications_parallel(tasks)
        
        # 통계 계산
        end_time = time.time()
        total_time = end_time - start_time
        
        success_count = sum(1 for result in results if result['success'])
        failed_count = len(results) - success_count
        
        # 통계 업데이트
        self.stats['total_sent'] += success_count
        self.stats['total_failed'] += failed_count
        self.stats['avg_delay'] = total_time / len(notifications) if notifications else 0
        self.stats['last_send_time'] = datetime.now()
        
        return {
            'success': True,
            'total_notifications': len(notifications),
            'success_count': success_count,
            'failed_count': failed_count,
            'total_time': total_time,
            'avg_delay_per_message': total_time / len(notifications) if notifications else 0,
            'results': results
        }
    
    async def send_search_results(self, chat_id: str, search_results: List[Dict[str, Any]], 
                                keyword: str, date_range: str = "") -> Dict[str, Any]:
        """
        검색 결과 알림 전송
        
        Args:
            chat_id: 채팅 ID
            search_results: 검색 결과 리스트
            keyword: 검색 키워드
            date_range: 검색 날짜 범위
            
        Returns:
            Dict[str, Any]: 전송 결과
        """
        if not search_results:
            return {'success': True, 'message': 'No results to send', 'sent_count': 0}
        
        start_time = time.time()
        
        # 검색 완료 메시지 생성
        completion_message = f"""
✅ **검색 완료**

**키워드:** {keyword}
**기간:** {date_range if date_range else '최근 7일'}
**신규 정보:** {len(search_results)}건

새로운 정보를 전송합니다...
        """
        
        notifications = [{
            'chat_id': chat_id,
            'message': completion_message,
            'parse_mode': 'Markdown',
            'disable_web_page_preview': True
        }]
        
        # 검색 결과 메시지 생성
        for result in search_results[:5]:  # 최대 5개 결과만 전송
            try:
                formatted_message = format_search_result_for_telegram(result)
                notifications.append({
                    'chat_id': chat_id,
                    'message': formatted_message,
                    'parse_mode': 'Markdown',
                    'disable_web_page_preview': True
                })
            except Exception as e:
                logger.error(f"Error formatting search result: {e}")
                # 폴백으로 기본 포맷팅 사용
                try:
                    fallback_message = format_telegram_message(
                        result.get('title', '제목 없음'),
                        result.get('snippet', '내용 없음'),
                        result.get('url', ''),
                        result.get('category', '기타')
                    )
                    notifications.append({
                        'chat_id': chat_id,
                        'message': fallback_message,
                        'parse_mode': None,
                        'disable_web_page_preview': True
                    })
                except Exception as fallback_error:
                    logger.error(f"Fallback formatting also failed: {fallback_error}")
                    continue
        
        # 대량 알림 전송
        result = await self.send_bulk_notifications(notifications)
        
        # 추가 결과 안내
        if len(search_results) > 5:
            more_message = f"""
📊 **추가 결과**

신규 정보 {len(search_results)}건 중 5건을 표시했습니다.
더 많은 결과를 원하시면 키워드를 구체적으로 입력해주세요.
            """
            
            await self.send_notification(
                chat_id=chat_id,
                message=more_message,
                parse_mode='Markdown'
            )
        
        end_time = time.time()
        total_time = end_time - start_time
        
        return {
            'success': True,
            'sent_count': result.get('success_count', 0),
            'total_time': total_time,
            'avg_delay_per_message': total_time / len(notifications) if notifications else 0,
            'meets_5min_target': total_time <= 300  # 5분 = 300초
        }
    
    async def _send_notification_task(self, task: NotificationTask) -> bool:
        """
        개별 알림 작업 전송
        
        Args:
            task: 알림 작업
            
        Returns:
            bool: 전송 성공 여부
        """
        if not self.bot:
            return False
        
        task.status = NotificationStatus.SENDING
        
        try:
            await self.bot.send_message(
                chat_id=task.chat_id,
                text=task.message,
                parse_mode=task.parse_mode,
                disable_web_page_preview=task.disable_web_page_preview
            )
            
            task.status = NotificationStatus.SUCCESS
            task.sent_at = datetime.now()
            
            logger.info(f"Notification sent successfully to {task.chat_id}")
            return True
            
        except RetryAfter as e:
            # API 제한 - 재시도 대기
            wait_time = e.retry_after
            logger.warning(f"Rate limited, waiting {wait_time} seconds")
            
            task.status = NotificationStatus.RETRYING
            task.retry_count += 1
            
            if task.retry_count <= task.max_retries:
                await asyncio.sleep(wait_time)
                return await self._send_notification_task(task)
            else:
                task.status = NotificationStatus.FAILED
                task.error_message = f"Rate limited after {task.max_retries} retries"
                logger.error(task.error_message)
                return False
                
        except (NetworkError, TimedOut) as e:
            # 네트워크 오류 - 재시도
            task.status = NotificationStatus.RETRYING
            task.retry_count += 1
            
            if task.retry_count <= task.max_retries:
                wait_time = min(2 ** task.retry_count, 60)  # 지수 백오프, 최대 60초
                logger.warning(f"Network error, retrying in {wait_time} seconds (attempt {task.retry_count})")
                await asyncio.sleep(wait_time)
                return await self._send_notification_task(task)
            else:
                task.status = NotificationStatus.FAILED
                task.error_message = f"Network error after {task.max_retries} retries: {e}"
                logger.error(task.error_message)
                return False
                
        except TelegramError as e:
            # 기타 Telegram 오류
            task.status = NotificationStatus.FAILED
            task.error_message = f"Telegram error: {e}"
            logger.error(task.error_message)
            return False
            
        except Exception as e:
            # 예상치 못한 오류
            task.status = NotificationStatus.FAILED
            task.error_message = f"Unexpected error: {e}"
            logger.error(task.error_message)
            return False
    
    async def _send_notifications_parallel(self, tasks: List[NotificationTask]) -> List[Dict[str, Any]]:
        """
        병렬 알림 전송
        
        Args:
            tasks: 알림 작업 리스트
            
        Returns:
            List[Dict[str, Any]]: 전송 결과 리스트
        """
        # 세마포어로 동시 전송 수 제한 (Telegram API 제한 고려)
        semaphore = asyncio.Semaphore(5)  # 최대 5개 동시 전송
        
        async def send_with_semaphore(task):
            async with semaphore:
                success = await self._send_notification_task(task)
                return {
                    'success': success,
                    'chat_id': task.chat_id,
                    'status': task.status.value,
                    'retry_count': task.retry_count,
                    'error_message': task.error_message
                }
        
        # 병렬 실행
        results = await asyncio.gather(*[send_with_semaphore(task) for task in tasks], return_exceptions=True)
        
        # 예외 처리
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    'success': False,
                    'chat_id': tasks[i].chat_id,
                    'status': 'failed',
                    'retry_count': 0,
                    'error_message': str(result)
                })
            else:
                processed_results.append(result)
        
        return processed_results
    
    def get_stats(self) -> Dict[str, Any]:
        """
        전송 통계 조회
        
        Returns:
            Dict[str, Any]: 전송 통계
        """
        return self.stats.copy()
    
    def reset_stats(self):
        """통계 초기화"""
        self.stats = {
            'total_sent': 0,
            'total_failed': 0,
            'total_retries': 0,
            'avg_delay': 0.0,
            'last_send_time': None
        }


# 전역 알림 서비스 인스턴스
notification_service = TelegramNotificationService()


def get_notification_service() -> TelegramNotificationService:
    """
    전역 알림 서비스 인스턴스 반환
    
    Returns:
        TelegramNotificationService: 알림 서비스 인스턴스
    """
    return notification_service


if __name__ == "__main__":
    # 테스트 실행
    async def test_notification_service():
        print("Testing Telegram notification service...")
        
        service = get_notification_service()
        
        # 단일 알림 테스트
        test_message = "🧪 테스트 알림입니다."
        success = await service.send_notification(
            chat_id="test_chat_id",
            message=test_message
        )
        print(f"Single notification test: {success}")
        
        # 통계 조회
        stats = service.get_stats()
        print(f"Service stats: {stats}")
    
    # asyncio.run(test_notification_service())
