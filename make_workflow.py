"""
Make 기반 자동화 워크플로우 관리 모듈
T-008 작업: Telegram 입력→Google Search→데이터 처리→Airtable 저장→Telegram 알림 전체 플로우 자동화
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional, List, TYPE_CHECKING

if TYPE_CHECKING:
    from airtable_service import AirtableService
    from notification_service import NotificationService
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

from flask import request, jsonify

from config import Config
from search import search_keyword
from data_processing import clean_search_results, process_search_results
from airtable_service import get_airtable_service
from notification_service import get_notification_service

logger = logging.getLogger(__name__)


class WorkflowStatus(Enum):
    """워크플로우 상태"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class WorkflowStep:
    """워크플로우 단계"""
    name: str
    status: WorkflowStatus = WorkflowStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration: Optional[float] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    
    def start(self):
        """단계 시작"""
        self.status = WorkflowStatus.RUNNING
        self.start_time = datetime.now()
    
    def complete(self):
        """단계 완료"""
        self.status = WorkflowStatus.COMPLETED
        self.end_time = datetime.now()
        if self.start_time:
            self.duration = (self.end_time - self.start_time).total_seconds()
    
    def fail(self, error_message: str):
        """단계 실패"""
        self.status = WorkflowStatus.FAILED
        self.end_time = datetime.now()
        self.error_message = error_message
        if self.start_time:
            self.duration = (self.end_time - self.start_time).total_seconds()
    
    def retry(self):
        """단계 재시도"""
        self.status = WorkflowStatus.RETRYING
        self.retry_count += 1
        self.start_time = datetime.now()
        self.end_time = None
        self.duration = None
        self.error_message = None


@dataclass
class WorkflowExecution:
    """워크플로우 실행"""
    execution_id: str
    keyword: str
    date_range: str
    max_results: int
    chat_id: str
    steps: List[WorkflowStep]
    status: WorkflowStatus = WorkflowStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    total_duration: Optional[float] = None
    results: Dict[str, Any] = None
    
    def start(self):
        """워크플로우 시작"""
        self.status = WorkflowStatus.RUNNING
        self.start_time = datetime.now()
    
    def complete(self, results: Dict[str, Any]):
        """워크플로우 완료"""
        self.status = WorkflowStatus.COMPLETED
        self.end_time = datetime.now()
        self.results = results
        if self.start_time:
            self.total_duration = (self.end_time - self.start_time).total_seconds()
    
    def fail(self):
        """워크플로우 실패"""
        self.status = WorkflowStatus.FAILED
        self.end_time = datetime.now()
        if self.start_time:
            self.total_duration = (self.end_time - self.start_time).total_seconds()


class MakeWorkflowManager:
    """Make 워크플로우 관리자"""
    
    def __init__(self):
        """워크플로우 관리자 초기화"""
        self.airtable_service = get_airtable_service()
        self.notification_service = get_notification_service()
        
        # 실행 중인 워크플로우 추적
        self.active_executions: Dict[str, WorkflowExecution] = {}
        
        # 통계
        self.stats = {
            'total_executions': 0,
            'successful_executions': 0,
            'failed_executions': 0,
            'avg_execution_time': 0.0,
            'last_execution_time': None
        }
    
    async def execute_full_workflow(self, keyword: str, date_range: str = "", 
                                  max_results: int = 10, chat_id: str = "") -> Dict[str, Any]:
        """
        전체 워크플로우 실행: Telegram 입력→Google Search→데이터 처리→Airtable 저장→Telegram 알림
        
        Args:
            keyword: 검색 키워드
            date_range: 검색 날짜 범위
            max_results: 최대 결과 수
            chat_id: Telegram 채팅 ID
            
        Returns:
            Dict[str, Any]: 워크플로우 실행 결과
        """
        execution_id = f"workflow_{int(time.time())}_{keyword[:10]}"
        
        # 워크플로우 단계 정의
        steps = [
            WorkflowStep("search", max_retries=3),
            WorkflowStep("data_processing", max_retries=3),
            WorkflowStep("airtable_save", max_retries=3),
            WorkflowStep("telegram_notification", max_retries=3)
        ]
        
        execution = WorkflowExecution(
            execution_id=execution_id,
            keyword=keyword,
            date_range=date_range,
            max_results=max_results,
            chat_id=chat_id,
            steps=steps
        )
        
        self.active_executions[execution_id] = execution
        execution.start()
        
        try:
            logger.info(f"Starting workflow execution: {execution_id}")
            
            # 1단계: Google Search
            search_result = await self._execute_search_step(execution, steps[0])
            if not search_result.get('success'):
                execution.fail()
                return self._create_failure_response(execution, "Search step failed")
            
            # 2단계: 데이터 처리
            processed_result = await self._execute_data_processing_step(
                execution, steps[1], search_result
            )
            if not processed_result.get('success'):
                execution.fail()
                return self._create_failure_response(execution, "Data processing step failed")
            
            # 3단계: Airtable 저장
            save_result = await self._execute_airtable_save_step(
                execution, steps[2], processed_result
            )
            if not save_result.get('success'):
                execution.fail()
                return self._create_failure_response(execution, "Airtable save step failed")
            
            # 4단계: Telegram 알림
            notification_result = await self._execute_telegram_notification_step(
                execution, steps[3], processed_result, chat_id
            )
            if not notification_result.get('success'):
                execution.fail()
                return self._create_failure_response(execution, "Telegram notification step failed")
            
            # 워크플로우 완료
            final_result = {
                'success': True,
                'execution_id': execution_id,
                'keyword': keyword,
                'date_range': date_range,
                'total_results': search_result.get('total_results', 0),
                'new_results': processed_result.get('new_results', []),
                'duplicate_results': processed_result.get('duplicate_results', []),
                'saved_count': save_result.get('saved_count', 0),
                'notifications_sent': notification_result.get('notifications_sent', 0),
                'total_duration': execution.total_duration,
                'steps': [
                    {
                        'name': step.name,
                        'status': step.status.value,
                        'duration': step.duration,
                        'retry_count': step.retry_count,
                        'error_message': step.error_message
                    }
                    for step in steps
                ]
            }
            
            execution.complete(final_result)
            self._update_stats(execution)
            
            logger.info(f"Workflow execution completed: {execution_id}")
            return final_result
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {execution_id}, error: {e}")
            execution.fail()
            return self._create_failure_response(execution, str(e))
        
        finally:
            # 실행 완료 후 정리
            if execution_id in self.active_executions:
                del self.active_executions[execution_id]
    
    async def _execute_search_step(self, execution: WorkflowExecution, 
                                 step: WorkflowStep) -> Dict[str, Any]:
        """검색 단계 실행"""
        step.start()
        
        try:
            logger.info(f"Executing search step for keyword: {execution.keyword}")
            
            search_result = search_keyword(
                execution.keyword, 
                execution.date_range, 
                execution.max_results
            )
            
            if search_result.get('success'):
                step.complete()
                logger.info(f"Search step completed: {search_result.get('total_results', 0)} results")
                return search_result
            else:
                step.fail(f"Search failed: {search_result.get('error', 'Unknown error')}")
                return search_result
                
        except Exception as e:
            step.fail(str(e))
            logger.error(f"Search step failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _execute_data_processing_step(self, execution: WorkflowExecution, 
                                          step: WorkflowStep, 
                                          search_result: Dict[str, Any]) -> Dict[str, Any]:
        """데이터 처리 단계 실행"""
        step.start()
        
        try:
            logger.info("Executing data processing step")
            
            if not search_result.get('success') or not search_result.get('results'):
                step.fail("No search results to process")
                return {'success': False, 'error': 'No search results to process'}
            
            # 검색 결과 정리
            raw_results = search_result.get('results', [])
            cleaned_results = clean_search_results(raw_results)
            
            # 데이터 처리 및 중복 필터링
            processed_result = await process_search_results(
                cleaned_results,
                execution.keyword,
                execution.date_range,
                save_to_airtable=False  # 별도 단계에서 저장
            )
            
            if processed_result.get('success'):
                step.complete()
                logger.info(f"Data processing step completed: {len(processed_result.get('new_results', []))} new results")
                return processed_result
            else:
                step.fail(f"Data processing failed: {processed_result.get('error', 'Unknown error')}")
                return processed_result
                
        except Exception as e:
            step.fail(str(e))
            logger.error(f"Data processing step failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _execute_airtable_save_step(self, execution: WorkflowExecution, 
                                        step: WorkflowStep, 
                                        processed_result: Dict[str, Any]) -> Dict[str, Any]:
        """Airtable 저장 단계 실행"""
        step.start()
        
        try:
            logger.info("Executing Airtable save step")
            
            if not processed_result.get('success') or not processed_result.get('new_results'):
                step.fail("No new results to save")
                return {'success': False, 'error': 'No new results to save'}
            
            new_results = processed_result.get('new_results', [])
            
            # Airtable에 저장
            save_result = await self.airtable_service.save_bulk_search_results(
                new_results, "SearchResults"
            )
            
            if save_result.get('success'):
                step.complete()
                logger.info(f"Airtable save step completed: {save_result.get('saved_count', 0)} records saved")
                return save_result
            else:
                step.fail(f"Airtable save failed: {save_result.get('error', 'Unknown error')}")
                return save_result
                
        except Exception as e:
            step.fail(str(e))
            logger.error(f"Airtable save step failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _execute_telegram_notification_step(self, execution: WorkflowExecution, 
                                                step: WorkflowStep, 
                                                processed_result: Dict[str, Any], 
                                                chat_id: str) -> Dict[str, Any]:
        """Telegram 알림 단계 실행"""
        step.start()
        
        try:
            logger.info("Executing Telegram notification step")
            
            if not processed_result.get('success') or not processed_result.get('new_results'):
                step.fail("No new results to notify")
                return {'success': False, 'error': 'No new results to notify'}
            
            new_results = processed_result.get('new_results', [])
            
            if not chat_id:
                step.fail("No chat ID provided for notification")
                return {'success': False, 'error': 'No chat ID provided'}
            
            # Telegram 알림 전송
            notification_result = await self.notification_service.send_search_results(
                chat_id, new_results, execution.keyword
            )
            
            if notification_result.get('success'):
                step.complete()
                logger.info(f"Telegram notification step completed: {notification_result.get('notifications_sent', 0)} notifications sent")
                return notification_result
            else:
                step.fail(f"Telegram notification failed: {notification_result.get('error', 'Unknown error')}")
                return notification_result
                
        except Exception as e:
            step.fail(str(e))
            logger.error(f"Telegram notification step failed: {e}")
            return {'success': False, 'error': str(e)}
    
    def _create_failure_response(self, execution: WorkflowExecution, 
                               error_message: str) -> Dict[str, Any]:
        """실패 응답 생성"""
        return {
            'success': False,
            'execution_id': execution.execution_id,
            'keyword': execution.keyword,
            'error': error_message,
            'status': execution.status.value,
            'total_duration': execution.total_duration,
            'steps': [
                {
                    'name': step.name,
                    'status': step.status.value,
                    'duration': step.duration,
                    'retry_count': step.retry_count,
                    'error_message': step.error_message
                }
                for step in execution.steps
            ]
        }
    
    def _update_stats(self, execution: WorkflowExecution):
        """통계 업데이트"""
        self.stats['total_executions'] += 1
        
        if execution.status == WorkflowStatus.COMPLETED:
            self.stats['successful_executions'] += 1
        else:
            self.stats['failed_executions'] += 1
        
        if execution.total_duration:
            # 평균 실행 시간 계산
            total_time = self.stats['avg_execution_time'] * (self.stats['total_executions'] - 1)
            self.stats['avg_execution_time'] = (total_time + execution.total_duration) / self.stats['total_executions']
        
        self.stats['last_execution_time'] = datetime.now()
    
    def get_stats(self) -> Dict[str, Any]:
        """통계 조회"""
        return self.stats.copy()
    
    def get_active_executions(self) -> List[Dict[str, Any]]:
        """활성 실행 목록 조회"""
        return [
            {
                'execution_id': execution.execution_id,
                'keyword': execution.keyword,
                'status': execution.status.value,
                'start_time': execution.start_time.isoformat() if execution.start_time else None,
                'duration': execution.total_duration
            }
            for execution in self.active_executions.values()
        ]


# 전역 워크플로우 관리자 인스턴스
workflow_manager = MakeWorkflowManager()


def get_workflow_manager() -> MakeWorkflowManager:
    """
    전역 워크플로우 관리자 인스턴스 반환
    
    Returns:
        MakeWorkflowManager: 워크플로우 관리자 인스턴스
    """
    return workflow_manager


async def process_make_webhook(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Make 웹훅 처리
    
    Args:
        data: Make에서 전송된 데이터
        
    Returns:
        Dict[str, Any]: 처리 결과
    """
    try:
        # 필수 필드 검증
        required_fields = ['keyword']
        missing_fields = [field for field in required_fields if field not in data]
        
        if missing_fields:
            return {
                'success': False,
                'error': f'Missing required fields: {", ".join(missing_fields)}'
            }
        
        # 파라미터 추출
        keyword = data.get('keyword')
        date_range = data.get('date_range', '')
        max_results = data.get('max_results', 10)
        chat_id = data.get('chat_id', '')
        
        logger.info(f"Processing Make webhook for keyword: {keyword}")
        
        # 워크플로우 실행
        workflow_manager = get_workflow_manager()
        result = await workflow_manager.execute_full_workflow(
            keyword, date_range, max_results, chat_id
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error processing Make webhook: {e}")
        return {
            'success': False,
            'error': str(e)
        }


if __name__ == "__main__":
    # 테스트 실행
    async def test_workflow():
        print("Testing Make workflow...")
        
        manager = get_workflow_manager()
        
        # 테스트 워크플로우 실행
        result = await manager.execute_full_workflow(
            keyword="AI",
            date_range="",
            max_results=3,
            chat_id="test_chat_id"
        )
        
        print(f"Workflow result: {result}")
        
        # 통계 조회
        stats = manager.get_stats()
        print(f"Workflow stats: {stats}")
    
    # asyncio.run(test_workflow())
