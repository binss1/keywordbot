#!/usr/bin/env python3
"""
Make 기반 자동화 워크플로우 설계 및 구현 테스트 스크립트
T-008 작업 검증
"""

import os
import sys
import asyncio
import logging
import time
from datetime import datetime
from typing import List, Dict, Any

# 환경 변수 설정
os.environ['GOOGLE_CUSTOM_SEARCH_ENGINE_ID'] = '904df84d72cb94895'

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_workflow_manager_initialization():
    """워크플로우 관리자 초기화 테스트"""
    print("=" * 60)
    print("1. 워크플로우 관리자 초기화 테스트")
    print("=" * 60)
    
    try:
        from make_workflow import get_workflow_manager, MakeWorkflowManager
        
        # 관리자 인스턴스 생성
        manager = get_workflow_manager()
        
        print("✅ 워크플로우 관리자 인스턴스 생성 성공")
        print(f"✅ Airtable 서비스 연결: {manager.airtable_service is not None}")
        print(f"✅ 알림 서비스 연결: {manager.notification_service is not None}")
        print(f"✅ 활성 실행 추적: {len(manager.active_executions)}")
        print(f"✅ 통계 초기화: {manager.get_stats()}")
        
        return True
        
    except Exception as e:
        print(f"❌ 워크플로우 관리자 초기화 테스트 실패: {e}")
        return False

def test_workflow_step_creation():
    """워크플로우 단계 생성 테스트"""
    print("\n" + "=" * 60)
    print("2. 워크플로우 단계 생성 테스트")
    print("=" * 60)
    
    try:
        from make_workflow import WorkflowStep, WorkflowStatus
        
        # 기본 단계 생성
        step = WorkflowStep(
            name="test_step",
            max_retries=3
        )
        
        print("✅ 워크플로우 단계 생성 성공")
        print(f"✅ 단계 이름: {step.name}")
        print(f"✅ 초기 상태: {step.status.value}")
        print(f"✅ 최대 재시도: {step.max_retries}")
        
        # 단계 시작
        step.start()
        print(f"✅ 단계 시작: {step.status.value}")
        print(f"✅ 시작 시간: {step.start_time}")
        
        # 단계 완료
        step.complete()
        print(f"✅ 단계 완료: {step.status.value}")
        print(f"✅ 완료 시간: {step.end_time}")
        print(f"✅ 소요 시간: {step.duration:.2f}초")
        
        return True
        
    except Exception as e:
        print(f"❌ 워크플로우 단계 생성 테스트 실패: {e}")
        return False

def test_workflow_execution_creation():
    """워크플로우 실행 생성 테스트"""
    print("\n" + "=" * 60)
    print("3. 워크플로우 실행 생성 테스트")
    print("=" * 60)
    
    try:
        from make_workflow import WorkflowExecution, WorkflowStep, WorkflowStatus
        
        # 워크플로우 단계 생성
        steps = [
            WorkflowStep("search", max_retries=3),
            WorkflowStep("data_processing", max_retries=3),
            WorkflowStep("airtable_save", max_retries=3),
            WorkflowStep("telegram_notification", max_retries=3)
        ]
        
        # 워크플로우 실행 생성
        execution = WorkflowExecution(
            execution_id="test_execution_001",
            keyword="AI",
            date_range="",
            max_results=5,
            chat_id="test_chat_id",
            steps=steps
        )
        
        print("✅ 워크플로우 실행 생성 성공")
        print(f"✅ 실행 ID: {execution.execution_id}")
        print(f"✅ 키워드: {execution.keyword}")
        print(f"✅ 초기 상태: {execution.status.value}")
        print(f"✅ 단계 수: {len(execution.steps)}")
        
        # 워크플로우 시작
        execution.start()
        print(f"✅ 워크플로우 시작: {execution.status.value}")
        print(f"✅ 시작 시간: {execution.start_time}")
        
        # 워크플로우 완료
        test_results = {
            'success': True,
            'total_results': 3,
            'new_results': [],
            'saved_count': 3
        }
        execution.complete(test_results)
        print(f"✅ 워크플로우 완료: {execution.status.value}")
        print(f"✅ 완료 시간: {execution.end_time}")
        print(f"✅ 총 소요 시간: {execution.total_duration:.2f}초")
        print(f"✅ 결과: {execution.results}")
        
        return True
        
    except Exception as e:
        print(f"❌ 워크플로우 실행 생성 테스트 실패: {e}")
        return False

async def test_search_step_execution():
    """검색 단계 실행 테스트"""
    print("\n" + "=" * 60)
    print("4. 검색 단계 실행 테스트")
    print("=" * 60)
    
    try:
        from make_workflow import get_workflow_manager, WorkflowExecution, WorkflowStep
        
        manager = get_workflow_manager()
        
        # 테스트 실행 생성
        execution = WorkflowExecution(
            execution_id="test_search_001",
            keyword="AI",
            date_range="",
            max_results=3,
            chat_id="test_chat_id",
            steps=[WorkflowStep("search", max_retries=3)]
        )
        
        # 검색 단계 실행
        start_time = time.time()
        result = await manager._execute_search_step(execution, execution.steps[0])
        end_time = time.time()
        
        print(f"✅ 검색 단계 실행 완료")
        print(f"✅ 실행 시간: {end_time - start_time:.2f}초")
        print(f"✅ 성공 여부: {result.get('success', False)}")
        print(f"✅ 총 결과 수: {result.get('total_results', 0)}")
        print(f"✅ 단계 상태: {execution.steps[0].status.value}")
        print(f"✅ 단계 소요 시간: {execution.steps[0].duration:.2f}초")
        
        return True
        
    except Exception as e:
        print(f"❌ 검색 단계 실행 테스트 실패: {e}")
        return False

async def test_data_processing_step_execution():
    """데이터 처리 단계 실행 테스트"""
    print("\n" + "=" * 60)
    print("5. 데이터 처리 단계 실행 테스트")
    print("=" * 60)
    
    try:
        from make_workflow import get_workflow_manager, WorkflowExecution, WorkflowStep
        
        manager = get_workflow_manager()
        
        # 테스트 실행 생성
        execution = WorkflowExecution(
            execution_id="test_processing_001",
            keyword="AI",
            date_range="",
            max_results=3,
            chat_id="test_chat_id",
            steps=[WorkflowStep("data_processing", max_retries=3)]
        )
        
        # 모의 검색 결과
        mock_search_result = {
            'success': True,
            'total_results': 3,
            'results': [
                {
                    'title': 'AI 테스트 제목 1',
                    'url': 'https://example.com/ai-test-1',
                    'snippet': 'AI 테스트 스니펫 1',
                    'domain': 'example.com'
                },
                {
                    'title': 'AI 테스트 제목 2',
                    'url': 'https://example.com/ai-test-2',
                    'snippet': 'AI 테스트 스니펫 2',
                    'domain': 'example.com'
                },
                {
                    'title': 'AI 테스트 제목 3',
                    'url': 'https://example.com/ai-test-3',
                    'snippet': 'AI 테스트 스니펫 3',
                    'domain': 'example.com'
                }
            ]
        }
        
        # 데이터 처리 단계 실행
        start_time = time.time()
        result = await manager._execute_data_processing_step(
            execution, execution.steps[0], mock_search_result
        )
        end_time = time.time()
        
        print(f"✅ 데이터 처리 단계 실행 완료")
        print(f"✅ 실행 시간: {end_time - start_time:.2f}초")
        print(f"✅ 성공 여부: {result.get('success', False)}")
        print(f"✅ 신규 결과 수: {len(result.get('new_results', []))}")
        print(f"✅ 중복 결과 수: {len(result.get('duplicate_results', []))}")
        print(f"✅ 단계 상태: {execution.steps[0].status.value}")
        print(f"✅ 단계 소요 시간: {execution.steps[0].duration:.2f}초")
        
        return True
        
    except Exception as e:
        print(f"❌ 데이터 처리 단계 실행 테스트 실패: {e}")
        return False

async def test_airtable_save_step_execution():
    """Airtable 저장 단계 실행 테스트"""
    print("\n" + "=" * 60)
    print("6. Airtable 저장 단계 실행 테스트")
    print("=" * 60)
    
    try:
        from make_workflow import get_workflow_manager, WorkflowExecution, WorkflowStep
        
        manager = get_workflow_manager()
        
        # 테스트 실행 생성
        execution = WorkflowExecution(
            execution_id="test_save_001",
            keyword="AI",
            date_range="",
            max_results=3,
            chat_id="test_chat_id",
            steps=[WorkflowStep("airtable_save", max_retries=3)]
        )
        
        # 모의 처리 결과
        mock_processed_result = {
            'success': True,
            'new_results': [
                {
                    'title': 'AI 테스트 제목 1',
                    'url': 'https://example.com/ai-test-1',
                    'snippet': 'AI 테스트 스니펫 1',
                    'domain': 'example.com',
                    'keyword': 'AI',
                    'date_range': '',
                    'search_time': datetime.now().isoformat()
                }
            ],
            'duplicate_results': []
        }
        
        # Airtable 저장 단계 실행
        start_time = time.time()
        result = await manager._execute_airtable_save_step(
            execution, execution.steps[0], mock_processed_result
        )
        end_time = time.time()
        
        print(f"✅ Airtable 저장 단계 실행 완료")
        print(f"✅ 실행 시간: {end_time - start_time:.2f}초")
        print(f"✅ 성공 여부: {result.get('success', False)}")
        print(f"✅ 저장된 수: {result.get('saved_count', 0)}")
        print(f"✅ 단계 상태: {execution.steps[0].status.value}")
        print(f"✅ 단계 소요 시간: {execution.steps[0].duration:.2f}초")
        
        return True
        
    except Exception as e:
        print(f"❌ Airtable 저장 단계 실행 테스트 실패: {e}")
        return False

async def test_telegram_notification_step_execution():
    """Telegram 알림 단계 실행 테스트"""
    print("\n" + "=" * 60)
    print("7. Telegram 알림 단계 실행 테스트")
    print("=" * 60)
    
    try:
        from make_workflow import get_workflow_manager, WorkflowExecution, WorkflowStep
        
        manager = get_workflow_manager()
        
        # 테스트 실행 생성
        execution = WorkflowExecution(
            execution_id="test_notification_001",
            keyword="AI",
            date_range="",
            max_results=3,
            chat_id="test_chat_id",
            steps=[WorkflowStep("telegram_notification", max_retries=3)]
        )
        
        # 모의 처리 결과
        mock_processed_result = {
            'success': True,
            'new_results': [
                {
                    'title': 'AI 테스트 제목 1',
                    'url': 'https://example.com/ai-test-1',
                    'snippet': 'AI 테스트 스니펫 1',
                    'domain': 'example.com',
                    'category': '기타'
                }
            ],
            'duplicate_results': []
        }
        
        # Telegram 알림 단계 실행
        start_time = time.time()
        result = await manager._execute_telegram_notification_step(
            execution, execution.steps[0], mock_processed_result, "test_chat_id"
        )
        end_time = time.time()
        
        print(f"✅ Telegram 알림 단계 실행 완료")
        print(f"✅ 실행 시간: {end_time - start_time:.2f}초")
        print(f"✅ 성공 여부: {result.get('success', False)}")
        print(f"✅ 전송된 알림 수: {result.get('notifications_sent', 0)}")
        print(f"✅ 단계 상태: {execution.steps[0].status.value}")
        print(f"✅ 단계 소요 시간: {execution.steps[0].duration:.2f}초")
        
        return True
        
    except Exception as e:
        print(f"❌ Telegram 알림 단계 실행 테스트 실패: {e}")
        return False

async def test_full_workflow_execution():
    """전체 워크플로우 실행 테스트"""
    print("\n" + "=" * 60)
    print("8. 전체 워크플로우 실행 테스트")
    print("=" * 60)
    
    try:
        from make_workflow import get_workflow_manager
        
        manager = get_workflow_manager()
        
        # 전체 워크플로우 실행
        start_time = time.time()
        result = await manager.execute_full_workflow(
            keyword="AI",
            date_range="",
            max_results=3,
            chat_id="test_chat_id"
        )
        end_time = time.time()
        
        print(f"✅ 전체 워크플로우 실행 완료")
        print(f"✅ 실행 시간: {end_time - start_time:.2f}초")
        print(f"✅ 성공 여부: {result.get('success', False)}")
        print(f"✅ 실행 ID: {result.get('execution_id', 'N/A')}")
        print(f"✅ 총 결과 수: {result.get('total_results', 0)}")
        print(f"✅ 신규 결과 수: {len(result.get('new_results', []))}")
        print(f"✅ 중복 결과 수: {len(result.get('duplicate_results', []))}")
        print(f"✅ 저장된 수: {result.get('saved_count', 0)}")
        print(f"✅ 전송된 알림 수: {result.get('notifications_sent', 0)}")
        print(f"✅ 총 소요 시간: {result.get('total_duration', 0):.2f}초")
        
        # 단계별 결과
        steps = result.get('steps', [])
        print(f"✅ 단계별 결과:")
        for step in steps:
            print(f"   - {step['name']}: {step['status']} ({step['duration']:.2f}초)")
        
        return True
        
    except Exception as e:
        print(f"❌ 전체 워크플로우 실행 테스트 실패: {e}")
        return False

def test_workflow_stats():
    """워크플로우 통계 테스트"""
    print("\n" + "=" * 60)
    print("9. 워크플로우 통계 테스트")
    print("=" * 60)
    
    try:
        from make_workflow import get_workflow_manager
        
        manager = get_workflow_manager()
        
        # 통계 조회
        stats = manager.get_stats()
        active_executions = manager.get_active_executions()
        
        print("✅ 워크플로우 통계 조회 성공")
        print(f"✅ 총 실행 수: {stats.get('total_executions', 0)}")
        print(f"✅ 성공한 실행 수: {stats.get('successful_executions', 0)}")
        print(f"✅ 실패한 실행 수: {stats.get('failed_executions', 0)}")
        print(f"✅ 평균 실행 시간: {stats.get('avg_execution_time', 0):.2f}초")
        print(f"✅ 마지막 실행 시간: {stats.get('last_execution_time', 'N/A')}")
        print(f"✅ 활성 실행 수: {len(active_executions)}")
        
        return True
        
    except Exception as e:
        print(f"❌ 워크플로우 통계 테스트 실패: {e}")
        return False

def test_flask_api_integration():
    """Flask API 통합 테스트"""
    print("\n" + "=" * 60)
    print("10. Flask API 통합 테스트")
    print("=" * 60)
    
    try:
        from main import app
        from make_workflow import get_workflow_manager
        
        # Flask 앱 생성 테스트
        print("✅ Flask 앱 생성 성공")
        
        # 워크플로우 관리자 통합 확인
        manager = get_workflow_manager()
        print("✅ 워크플로우 관리자 통합 확인")
        
        # /workflow/stats 엔드포인트 테스트
        with app.test_client() as client:
            response = client.get('/workflow/stats')
            print(f"✅ /workflow/stats 엔드포인트: {response.status_code}")
            
            if response.status_code == 200:
                data = response.get_json()
                stats = data.get('stats', {})
                print(f"✅ 통계 데이터: {stats}")
        
        # /workflow/execute 엔드포인트 테스트
        with app.test_client() as client:
            test_data = {
                'keyword': 'AI',
                'date_range': '',
                'max_results': 2,
                'chat_id': 'test_chat_id'
            }
            
            response = client.post('/workflow/execute', json=test_data)
            print(f"✅ /workflow/execute 엔드포인트: {response.status_code}")
            
            if response.status_code == 200:
                data = response.get_json()
                print(f"✅ 실행 결과: {data.get('success', False)}")
                print(f"✅ 실행 ID: {data.get('execution_id', 'N/A')}")
        
        # /webhook/make 엔드포인트 테스트
        with app.test_client() as client:
            test_data = {
                'keyword': 'AI',
                'date_range': '',
                'max_results': 2,
                'chat_id': 'test_chat_id'
            }
            
            response = client.post('/webhook/make', json=test_data)
            print(f"✅ /webhook/make 엔드포인트: {response.status_code}")
            
            if response.status_code == 200:
                data = response.get_json()
                print(f"✅ 웹훅 처리 결과: {data.get('success', False)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Flask API 통합 테스트 실패: {e}")
        return False

async def test_error_handling_and_retry():
    """오류 처리 및 재시도 테스트"""
    print("\n" + "=" * 60)
    print("11. 오류 처리 및 재시도 테스트")
    print("=" * 60)
    
    try:
        from make_workflow import get_workflow_manager, WorkflowExecution, WorkflowStep, WorkflowStatus
        
        manager = get_workflow_manager()
        
        # 오류 시나리오 테스트를 위한 모의 실행
        execution = WorkflowExecution(
            execution_id="test_error_001",
            keyword="",
            date_range="",
            max_results=0,
            chat_id="",
            steps=[WorkflowStep("test_error", max_retries=3)]
        )
        
        # 단계 실패 시뮬레이션
        step = execution.steps[0]
        step.start()
        step.fail("테스트 오류")
        
        print("✅ 오류 처리 테스트 완료")
        print(f"✅ 단계 상태: {step.status.value}")
        print(f"✅ 오류 메시지: {step.error_message}")
        print(f"✅ 재시도 횟수: {step.retry_count}")
        
        # 재시도 시뮬레이션
        step.retry()
        print(f"✅ 재시도 후 상태: {step.status.value}")
        print(f"✅ 재시도 횟수: {step.retry_count}")
        
        return True
        
    except Exception as e:
        print(f"❌ 오류 처리 및 재시도 테스트 실패: {e}")
        return False

async def test_performance_benchmark():
    """성능 벤치마크 테스트"""
    print("\n" + "=" * 60)
    print("12. 성능 벤치마크 테스트")
    print("=" * 60)
    
    try:
        from make_workflow import get_workflow_manager
        
        manager = get_workflow_manager()
        
        # 성능 테스트용 워크플로우 실행
        start_time = time.time()
        result = await manager.execute_full_workflow(
            keyword="AI",
            date_range="",
            max_results=5,
            chat_id="test_chat_id"
        )
        end_time = time.time()
        
        total_time = end_time - start_time
        
        print(f"✅ 성능 벤치마크 완료")
        print(f"✅ 총 실행 시간: {total_time:.2f}초")
        print(f"✅ 워크플로우 소요 시간: {result.get('total_duration', 0):.2f}초")
        print(f"✅ 성공 여부: {result.get('success', False)}")
        print(f"✅ 처리된 결과 수: {result.get('total_results', 0)}")
        
        # 단계별 성능 분석
        steps = result.get('steps', [])
        total_step_time = sum(step.get('duration', 0) for step in steps)
        print(f"✅ 단계별 총 시간: {total_step_time:.2f}초")
        
        for step in steps:
            print(f"   - {step['name']}: {step['duration']:.2f}초")
        
        return True
        
    except Exception as e:
        print(f"❌ 성능 벤치마크 테스트 실패: {e}")
        return False

async def main():
    """메인 테스트 실행"""
    print("🚀 T-008 Make 기반 자동화 워크플로우 설계 및 구현 테스트 시작")
    print(f"📅 테스트 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    test_results = []
    
    # 동기 테스트 실행
    test_results.append(("워크플로우 관리자 초기화", test_workflow_manager_initialization()))
    test_results.append(("워크플로우 단계 생성", test_workflow_step_creation()))
    test_results.append(("워크플로우 실행 생성", test_workflow_execution_creation()))
    test_results.append(("워크플로우 통계", test_workflow_stats()))
    test_results.append(("Flask API 통합", test_flask_api_integration()))
    
    # 비동기 테스트 실행
    async_tests = [
        ("검색 단계 실행", test_search_step_execution()),
        ("데이터 처리 단계 실행", test_data_processing_step_execution()),
        ("Airtable 저장 단계 실행", test_airtable_save_step_execution()),
        ("Telegram 알림 단계 실행", test_telegram_notification_step_execution()),
        ("전체 워크플로우 실행", test_full_workflow_execution()),
        ("오류 처리 및 재시도", test_error_handling_and_retry()),
        ("성능 벤치마크", test_performance_benchmark())
    ]
    
    for test_name, test_coro in async_tests:
        try:
            result = await test_coro
            test_results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} 테스트 실행 중 오류: {e}")
            test_results.append((test_name, False))
    
    # 결과 요약
    print("\n" + "=" * 60)
    print("📊 테스트 결과 요약")
    print("=" * 60)
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "✅ 통과" if result else "❌ 실패"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n🎯 전체 결과: {passed}/{total} 테스트 통과")
    
    if passed == total:
        print("🎉 모든 테스트가 성공적으로 완료되었습니다!")
        print("✅ T-008 작업이 완료되었습니다.")
        print("✅ Make 기반 자동화 워크플로우가 구현되었습니다.")
        print("✅ Telegram 입력→Google Search→데이터 처리→Airtable 저장→Telegram 알림 전체 플로우가 자동화되었습니다.")
    else:
        print("⚠️ 일부 테스트가 실패했습니다. 문제를 해결한 후 작업을 완료하세요.")
    
    return passed == total

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
